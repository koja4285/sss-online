"""
ローカル動画ストリーミングサービス

uploads ディレクトリの動画を、期限付きセッショントークンで配信するための
トークン発行/検証、ファイルパス解決、Rangeヘッダー解析、チャンク読み出しを提供。
"""

import os
import uuid
from datetime import UTC, datetime, timedelta
from typing import Iterator

from fastapi import HTTPException, UploadFile
from jose import ExpiredSignatureError, JWTError, jwt
from sqlalchemy.orm import Session

from config import settings
from models.user import User


class LocalStreamService:
    # ログイン用JWTと区別するためのトークン種別
    TOKEN_PURPOSE = "local_stream"
    # lecture.url (String(200)) に収まるよう、元のファイル名部分を切り詰める長さ
    MAX_NAME_LENGTH = 100

    async def save_upload(self, file: UploadFile) -> tuple[str, int]:
        """アップロードされた動画を uploads ディレクトリへチャンク単位で保存する。

        同名ファイルの上書き・取り違えを避けるため、保存名にはUUIDを付与する。
        サイズ上限を超えた場合は保存途中のファイルを削除して 413 を返す。
        戻り値は (保存ファイル名, ファイルサイズ)。保存ファイル名を lecture.url に保存し、
        lecture.storage_type を LOCAL にする。
        """
        base_dir = os.path.realpath(settings.local_upload_dir)
        os.makedirs(base_dir, exist_ok=True)

        # ファイル名のみ採用しパストラバーサルを防ぐ
        original = os.path.basename((file.filename or "").replace("\\", "/"))
        root, ext = os.path.splitext(original)
        stored_name = f"{uuid.uuid4().hex}_{root[: self.MAX_NAME_LENGTH]}{ext}"
        path = os.path.join(base_dir, stored_name)

        max_size = settings.max_upload_file_size_gb * 1024**3
        chunk_size = settings.local_stream_chunk_size_kb * 1024
        size = 0
        try:
            with open(path, "wb") as buffer:
                while chunk := await file.read(chunk_size):
                    size += len(chunk)
                    if size > max_size:
                        raise HTTPException(
                            status_code=413,
                            detail=f"ファイルサイズが大きすぎます。最大{settings.max_upload_file_size_gb}GBまでです",
                        )
                    buffer.write(chunk)
        except BaseException:
            if os.path.exists(path):
                os.remove(path)
            raise

        return stored_name, size

    def create_token(self, user_key: str, lecture_key: str) -> str:
        """ユーザー・レクチャーに紐づく期限付きトークンを発行する"""
        expire = datetime.now(UTC) + timedelta(
            minutes=settings.local_stream_token_expire_minutes
        )
        return jwt.encode(
            {
                "purpose": self.TOKEN_PURPOSE,
                "user_key": str(user_key),
                "lecture_key": lecture_key,
                "exp": expire,
            },
            settings.secret_key,
            algorithm=settings.algorithm,
        )

    def authenticate(self, db: Session, token: str, lecture_key: str) -> User:
        """トークンを検証し、対応するユーザーを返す。

        署名・有効期限・種別・レクチャー一致・ユーザー実在を確認する。
        """
        try:
            payload = jwt.decode(
                token, settings.secret_key, algorithms=[settings.algorithm]
            )
        except ExpiredSignatureError:
            raise HTTPException(
                status_code=401,
                detail="ストリーミングセッションの有効期限が切れています",
            )
        except JWTError:
            raise HTTPException(
                status_code=401, detail="無効なストリーミングトークンです"
            )

        if (
            payload.get("purpose") != self.TOKEN_PURPOSE
            or payload.get("lecture_key") != lecture_key
        ):
            raise HTTPException(
                status_code=403, detail="このトークンでは再生できません"
            )

        user = (
            db.query(User).filter(User.user_key == str(payload.get("user_key"))).first()
        )
        if not user:
            raise HTTPException(
                status_code=401, detail="無効なストリーミングトークンです"
            )
        return user

    def resolve_path(self, url: str | None) -> str:
        """lecture.url からアップロードディレクトリ内の実ファイルパスを解決する"""
        if not url:
            raise HTTPException(status_code=404, detail="動画URLが設定されていません")

        # lecture.url は保存ファイル名。念のためファイル名部分のみ採用しパストラバーサルを防ぐ
        filename = os.path.basename(url.replace("\\", "/"))
        base_dir = os.path.realpath(settings.local_upload_dir)
        path = os.path.realpath(os.path.join(base_dir, filename))

        if (
            not filename
            or os.path.commonpath([base_dir, path]) != base_dir
            or not os.path.isfile(path)
        ):
            raise HTTPException(status_code=404, detail="動画ファイルが見つかりません")
        return path

    def parse_range(self, range_header: str, file_size: int) -> tuple[int, int]:
        """Range ヘッダーを (start, end) に変換する。不正な場合は 416"""
        unsatisfiable = HTTPException(
            status_code=416,
            detail="Range Not Satisfiable",
            headers={"Content-Range": f"bytes */{file_size}"},
        )
        try:
            unit, _, spec = range_header.partition("=")
            if unit.strip().lower() != "bytes" or "," in spec:
                raise unsatisfiable
            start_str, _, end_str = spec.strip().partition("-")
            if start_str == "":
                # suffix range: 末尾 N バイト
                suffix = int(end_str)
                if suffix <= 0:
                    raise unsatisfiable
                start, end = max(file_size - suffix, 0), file_size - 1
            else:
                start = int(start_str)
                end = min(int(end_str) if end_str else file_size - 1, file_size - 1)
        except ValueError:
            raise unsatisfiable

        if start < 0 or start > end or start >= file_size:
            raise unsatisfiable
        return start, end

    def iter_file(self, path: str, start: int, end: int) -> Iterator[bytes]:
        """指定範囲をチャンク単位で読み出す"""
        chunk_size = settings.local_stream_chunk_size_kb * 1024
        remaining = end - start + 1
        with open(path, "rb") as f:
            f.seek(start)
            while remaining > 0:
                chunk = f.read(min(chunk_size, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
                yield chunk


local_stream_service = LocalStreamService()
