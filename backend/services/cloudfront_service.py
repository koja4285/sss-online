"""
CloudFront署名付きURL生成サービス

HLS動画の安全な配信と、時間制限付きアクセス制御を提供。
botocore.signers.CloudFrontSigner を使用してRSA-SHA1署名を行う。
"""

import json
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.parse import quote

from botocore.signers import CloudFrontSigner
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

from config import settings

logger = logging.getLogger(__name__)


def _rsa_signer(message: bytes, private_key_pem: bytes) -> bytes:
    """CloudFrontSigner用のRSA署名コールバック"""
    private_key = serialization.load_pem_private_key(
        private_key_pem,
        password=None,
        backend=default_backend(),
    )
    return private_key.sign(message, padding.PKCS1v15(), hashes.SHA1())


class CloudFrontService:
    """CloudFront署名付きURL生成サービス"""

    def __init__(self):
        """CloudFront署名付きURL生成サービスの初期化"""
        self.cloudfront_domain = settings.cloudfront_domain_name
        self.key_pair_id = settings.cloudfront_key_pair_id
        self.private_key_path = settings.cloudfront_private_key_path
        self._private_key_pem: Optional[bytes] = self._load_private_key()
        self._signer: Optional[CloudFrontSigner] = self._build_signer()

    def _load_private_key(self) -> Optional[bytes]:
        # ECS: key injected as PEM string from Secrets Manager
        if settings.cloudfront_private_key:
            return settings.cloudfront_private_key.encode("utf-8")

        # Local dev: key loaded from file path
        if not self.private_key_path:
            logger.warning("CloudFront private key not configured")
            return None

        if not os.path.exists(self.private_key_path):
            logger.warning(
                f"CloudFront private key not found at {self.private_key_path}"
            )
            return None

        try:
            with open(self.private_key_path, "rb") as key_file:
                return key_file.read()
        except Exception as e:
            logger.error(f"Failed to load CloudFront private key: {e}")
            return None

    def _build_signer(self) -> Optional[CloudFrontSigner]:
        """botocore CloudFrontSigner インスタンスを生成"""
        if not self._private_key_pem or not self.key_pair_id:
            return None

        # CloudFrontSigner requires a callable: (message: bytes) -> bytes
        pem = self._private_key_pem

        def rsa_signer(message: bytes) -> bytes:
            return _rsa_signer(message, pem)

        return CloudFrontSigner(self.key_pair_id, rsa_signer)

    def generate_signed_url(
        self,
        s3_key: str,
        expires_in_minutes: int = 60,
    ) -> Optional[str]:
        """
        CloudFront署名付きURLを生成 (canned policy)

        Args:
            s3_key: S3オブジェクトキー (e.g., "processed/course_1/lecture_1/hls/master.m3u8")
            expires_in_minutes: URL有効期限（分単位、デフォルト60分）

        Returns:
            署名付きURL、または失敗時はNone
        """
        if not self._signer:
            logger.error(
                "CloudFrontSigner not initialized — check key pair ID and private key path"
            )
            return None

        if not self.cloudfront_domain:
            logger.error("CloudFront domain not configured")
            return None

        try:
            url = f"https://{self.cloudfront_domain}/{quote(s3_key, safe='/')}"
            expire_date = datetime.now(timezone.utc) + timedelta(
                minutes=expires_in_minutes
            )

            # generate_presigned_url uses a canned policy internally
            signed_url = self._signer.generate_presigned_url(
                url,
                date_less_than=expire_date,
            )

            logger.info(
                f"Signed URL generated for {s3_key}, expires in {expires_in_minutes}min"
            )
            return signed_url

        except Exception as e:
            logger.error(f"Failed to generate signed URL: {e}")
            return None

    def generate_master_playlist_url(
        self,
        course_id: int,
        lecture_id: int,
        master_playlist_filename: str,
        expires_in_minutes: int = 60,
    ) -> Optional[str]:
        """
        HLSマスタープレイリストの署名付きURLを生成

        Args:
            course_id: コースID
            lecture_id: レクチャーID
            master_playlist_filename: マスタープレイリストのファイル名 (e.g., uploadTestFile_177114.m3u8)
            expires_in_minutes: URL有効期限（分単位）

        Returns:
            署名付きmasterプレイリストURL
        """
        s3_key = f"{settings.s3_output_prefix}/course_{course_id}/lecture_{lecture_id}/hls/{master_playlist_filename}"
        return self.generate_signed_url(s3_key, expires_in_minutes)

    def generate_hls_signing_params(
        self,
        course_id: int,
        lecture_id: int,
        master_playlist_filename: str,
        expires_in_minutes: int = 120,
    ) -> Optional[dict]:
        """
        HLSストリーミング用のCloudFront署名パラメータを生成

        ワイルドカードカスタムポリシーを使用し、HLS関連の全ファイル
        （バリアントプレイリスト・セグメント）に同じ署名パラメータでアクセス可能にする。
        """
        if not self._signer or not self.cloudfront_domain:
            logger.error(
                "CloudFrontSigner not initialized — check key pair ID and private key path"
            )
            return None

        try:
            wildcard_resource = (
                f"https://{self.cloudfront_domain}/"
                f"{settings.s3_output_prefix}/course_{course_id}/lecture_{lecture_id}/*"
            )

            expire_date = datetime.now(timezone.utc) + timedelta(
                minutes=expires_in_minutes
            )
            epoch_time = int(expire_date.timestamp())

            custom_policy = json.dumps(
                {
                    "Statement": [
                        {
                            "Resource": wildcard_resource,
                            "Condition": {
                                "DateLessThan": {"AWS:EpochTime": epoch_time}
                            },
                        }
                    ]
                },
                separators=(",", ":"),
            )

            master_url = (
                f"https://{self.cloudfront_domain}/"
                f"{settings.s3_output_prefix}/course_{course_id}/lecture_{lecture_id}/"
                f"hls/{master_playlist_filename}"
            )

            signed_url = self._signer.generate_presigned_url(
                master_url,
                policy=custom_policy,
            )

            signing_query_string = signed_url.split("?", 1)[1]

            logger.info(
                f"HLS signing params generated for course_{course_id}/lecture_{lecture_id}, "
                f"expires in {expires_in_minutes}min"
            )

            return {
                "url": master_url,
                "signing_query_string": signing_query_string,
            }

        except Exception as e:
            logger.error(f"Failed to generate HLS signing params: {e}")
            return None

    def generate_thumbnail_url(
        self,
        course_id: int,
        lecture_id: int,
        thumbnail_filename: str,
        expires_in_minutes: int = 1440,  # 24時間
    ) -> Optional[str]:
        """
        サムネイルの署名付きURLを生成

        Args:
            course_id: コースID
            lecture_id: レクチャーID
            thumbnail_filename: サムネイルのファイル名
            expires_in_minutes: URL有効期限（分単位）

        Returns:
            署名付きサムネイルURL
        """
        s3_key = f"{settings.s3_output_prefix}/course_{course_id}/lecture_{lecture_id}/thumbnails/{thumbnail_filename}"
        return self.generate_signed_url(s3_key, expires_in_minutes)


# シングルトンインスタンス
cloudfront_service = CloudFrontService()
