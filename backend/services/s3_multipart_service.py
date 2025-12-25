"""
S3マルチパートアップロードサービス

大容量動画ファイルのアップロードを高速化・安定化するためのサービス。
ファイルを小さなパーツに分割し、並列アップロードを実現。
"""

import os
from datetime import datetime
from typing import Any, Dict, List, Optional

import boto3
from botocore.exceptions import ClientError


class S3MultipartService:
    def __init__(self):
        """S3クライアントの初期化"""
        self.s3_client = boto3.client(
            "s3",
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
            region_name=os.getenv("AWS_REGION", "ap-northeast-1"),
        )
        self.bucket_name = os.getenv("AWS_S3_BUCKET_NAME")

    def create_multipart_upload(
        self, key: str, content_type: str = "video/mp4"
    ) -> Dict[str, str]:
        """
        マルチパートアップロードを開始

        Args:
            key: S3オブジェクトキー (例: "videos/lecture-123.mp4")
            content_type: ファイルのMIMEタイプ

        Returns:
            {
                "upload_id": "ABC123...",
                "key": "videos/lecture-123.mp4"
            }

        Raises:
            ClientError: S3操作に失敗した場合
        """
        try:
            response = self.s3_client.create_multipart_upload(
                Bucket=self.bucket_name, Key=key, ContentType=content_type
            )

            return {"upload_id": response["UploadId"], "key": key}

        except ClientError as e:
            raise Exception(f"マルチパートアップロードの開始に失敗: {str(e)}")

    def generate_presigned_upload_part_urls(
        self,
        key: str,
        upload_id: str,
        num_parts: int,
        expires_in: int = 3600,
    ) -> List[Dict[str, Any]]:
        """
        各パート用の署名付きURLを生成

        Args:
            key: S3オブジェクトキー
            upload_id: マルチパートアップロードID
            num_parts: パーツの総数
            expires_in: URLの有効期限(秒) デフォルト1時間

        Returns:
            [
                {"part_number": 1, "url": "https://..."},
                {"part_number": 2, "url": "https://..."},
                ...
            ]
        """
        urls = []

        try:
            for part_number in range(1, num_parts + 1):
                url = self.s3_client.generate_presigned_url(
                    "upload_part",
                    Params={
                        "Bucket": self.bucket_name,
                        "Key": key,
                        "PartNumber": part_number,
                        "UploadId": upload_id,
                    },
                    ExpiresIn=expires_in,
                )

                urls.append({"part_number": part_number, "url": url})

            return urls

        except ClientError as e:
            raise Exception(f"署名付きURLの生成に失敗: {str(e)}")

    def complete_multipart_upload(
        self, key: str, upload_id: str, parts: List[Dict[str, Any]]
    ) -> Dict[str, str]:
        """
        マルチパートアップロードを完了し、全パーツを結合

        Args:
            key: S3オブジェクトキー
            upload_id: マルチパートアップロードID
            parts: アップロードされたパーツ情報
                [
                    {"PartNumber": 1, "ETag": "\"abc123...\""},
                    {"PartNumber": 2, "ETag": "\"def456...\""},
                    ...
                ]

        Returns:
            {
                "key": "videos/lecture-123.mp4",
                "location": "https://bucket.s3.amazonaws.com/videos/lecture-123.mp4",
                "etag": "\"xyz789...\""
            }

        Raises:
            ClientError: S3操作に失敗した場合
        """
        try:
            # ETagのフォーマットを確認・修正
            formatted_parts = []
            for part in parts:
                etag = part.get("ETag", "")
                # ETagが引用符で囲まれていない場合は追加
                if not etag.startswith('"'):
                    etag = f'"{etag}"'
                if not etag.endswith('"'):
                    etag = f'{etag}"'

                formatted_parts.append({"PartNumber": part["PartNumber"], "ETag": etag})

            response = self.s3_client.complete_multipart_upload(
                Bucket=self.bucket_name,
                Key=key,
                UploadId=upload_id,
                MultipartUpload={"Parts": formatted_parts},
            )

            return {
                "key": key,
                "location": response["Location"],
                "etag": response["ETag"],
            }

        except ClientError as e:
            raise Exception(f"マルチパートアップロードの完了に失敗: {str(e)}")

    def abort_multipart_upload(self, key: str, upload_id: str) -> Dict[str, str]:
        """
        マルチパートアップロードを中断し、アップロード済みパーツを削除

        Args:
            key: S3オブジェクトキー
            upload_id: マルチパートアップロードID

        Returns:
            {"message": "マルチパートアップロードを中断しました"}

        Raises:
            ClientError: S3操作に失敗した場合
        """
        try:
            self.s3_client.abort_multipart_upload(
                Bucket=self.bucket_name, Key=key, UploadId=upload_id
            )

            return {"message": "マルチパートアップロードを中断しました"}

        except ClientError as e:
            raise Exception(f"マルチパートアップロードの中断に失敗: {str(e)}")

    def list_multipart_uploads(self, prefix: str = "videos/") -> List[Dict[str, Any]]:
        """
        進行中のマルチパートアップロード一覧を取得

        Args:
            prefix: S3キーのプレフィックス

        Returns:
            [
                {
                    "key": "videos/lecture-123.mp4",
                    "upload_id": "ABC123...",
                    "initiated": "2025-12-02T10:00:00Z"
                },
                ...
            ]
        """
        try:
            response = self.s3_client.list_multipart_uploads(
                Bucket=self.bucket_name, Prefix=prefix
            )

            uploads = []
            if "Uploads" in response:
                for upload in response["Uploads"]:
                    uploads.append(
                        {
                            "key": upload["Key"],
                            "upload_id": upload["UploadId"],
                            "initiated": upload["Initiated"].isoformat(),
                        }
                    )

            return uploads

        except ClientError as e:
            raise Exception(f"マルチパートアップロード一覧の取得に失敗: {str(e)}")

    def calculate_part_size(self, file_size: int) -> Dict[str, int]:
        """
        ファイルサイズに基づいて最適なパーツサイズを計算

        Args:
            file_size: ファイルサイズ(バイト)

        Returns:
            {
                "part_size": 104857600,  # バイト
                "num_parts": 15,
                "last_part_size": 52428800
            }
        """
        # 最小パーツサイズ: 5MB
        MIN_PART_SIZE = 5 * 1024 * 1024
        # 最大パーツ数: 10,000 (S3の制限)
        MAX_PARTS = 10000

        # ファイルサイズに応じたパーツサイズの決定
        if file_size <= 500 * 1024 * 1024:  # 500MB以下
            part_size = 10 * 1024 * 1024  # 10MB
        elif file_size <= 2 * 1024 * 1024 * 1024:  # 2GB以下
            part_size = 50 * 1024 * 1024  # 50MB
        elif file_size <= 5 * 1024 * 1024 * 1024:  # 5GB以下
            part_size = 100 * 1024 * 1024  # 100MB
        else:  # 5GB以上
            part_size = 200 * 1024 * 1024  # 200MB

        # パーツ数の計算
        num_parts = (file_size + part_size - 1) // part_size

        # パーツ数が最大を超える場合は調整
        if num_parts > MAX_PARTS:
            part_size = (file_size + MAX_PARTS - 1) // MAX_PARTS
            num_parts = MAX_PARTS

        # 最小パーツサイズを保証
        if part_size < MIN_PART_SIZE:
            part_size = MIN_PART_SIZE
            num_parts = (file_size + part_size - 1) // part_size

        # 最後のパーツのサイズ
        last_part_size = file_size - (part_size * (num_parts - 1))

        return {
            "part_size": part_size,
            "num_parts": num_parts,
            "last_part_size": last_part_size,
        }


# シングルトンインスタンス
s3_multipart_service = S3MultipartService()
