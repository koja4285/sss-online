"""
CloudFront署名付きURL生成サービス

HLS動画の安全な配信と、時間制限付きアクセス制御を提供。
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional
import os
import base64
import json
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import serialization

from config import settings

logger = logging.getLogger(__name__)


class CloudFrontService:
    """CloudFront署名付きURL生成サービス"""

    def __init__(self):
        """CloudFront署名付きURL生成サービスの初期化"""
        self.cloudfront_domain = settings.cloudfront_domain_name
        self.key_pair_id = settings.cloudfront_key_pair_id
        self.private_key_path = settings.cloudfront_private_key_path
        self.private_key = self._load_private_key()

    def _load_private_key(self) -> Optional[bytes]:
        """CloudFront秘密鍵を読み込む"""
        try:
            if not self.private_key_path:
                logger.warning("CloudFront private key path not configured")
                return None

            if not os.path.exists(self.private_key_path):
                logger.warning(
                    f"CloudFront private key not found at {self.private_key_path}"
                )
                return None

            with open(self.private_key_path, "rb") as key_file:
                return key_file.read()
        except Exception as e:
            logger.error(f"Failed to load CloudFront private key: {e}")
            return None

    def generate_signed_url(
        self,
        s3_key: str,
        expires_in_minutes: int = 60,
        ip_address: Optional[str] = None,
    ) -> Optional[str]:
        """
        CloudFront署名付きURLを生成

        Args:
            s3_key: S3オブジェクトキー (e.g., "lecture_123/hls/master.m3u8")
            expires_in_minutes: URL有効期限（分単位、デフォルト60分）
            ip_address: アクセス制限用IPアドレス（オプション）

        Returns:
            署名付きURL、または失敗時はNone
        """
        if not self.private_key:
            logger.error("Private key not available for signing")
            return None

        if not self.cloudfront_domain or not self.key_pair_id:
            logger.error("CloudFront domain or key pair ID not configured")
            return None

        try:
            # CloudFront URLを構築
            cf_url = f"https://{self.cloudfront_domain}/{s3_key}"

            # ポリシーを生成
            expiration = datetime.now(timezone.utc) + timedelta(
                minutes=expires_in_minutes
            )

            policy = self._create_policy(cf_url, expiration, ip_address)

            # 署名を生成
            signature = self._sign_policy(policy)

            # 署名付きURLを構築
            signed_url = self._build_signed_url(cf_url, policy, signature)

            logger.info(f"Signed URL generated for {s3_key}")
            return signed_url

        except Exception as e:
            logger.error(f"Failed to generate signed URL: {e}")
            return None

    def _create_policy(
        self,
        resource: str,
        expiration: datetime,
        ip_address: Optional[str] = None,
    ) -> str:
        """CloudFront署名ポリシーを生成"""
        policy_dict = {
            "Statement": [
                {
                    "Resource": resource,
                    "Condition": {
                        "DateLessThan": {"AWS:EpochTime": int(expiration.timestamp())}
                    },
                }
            ]
        }

        # IP制限を追加（オプション）
        if ip_address:
            policy_dict["Statement"][0]["Condition"]["IpAddress"] = {
                "AWS:SourceIp": [ip_address]
            }

        policy_json = json.dumps(policy_dict, separators=(",", ":"))
        return base64.b64encode(policy_json.encode("utf-8")).decode("utf-8")

    def _sign_policy(self, policy: str) -> str:
        """ポリシーに署名"""
        private_key = serialization.load_pem_private_key(
            self.private_key, password=None, backend=default_backend()
        )

        # 署名を生成
        signature = private_key.sign(
            policy.encode("utf-8"),
            padding.PKCS1v15(),
            hashes.SHA1(),
        )

        # Base64エンコード（CloudFront URL safe）
        signature_b64 = base64.b64encode(signature).decode("utf-8")
        # URL safe encoding
        signature_b64 = (
            signature_b64.replace("+", "-").replace("=", "_").replace("/", "~")
        )

        return signature_b64

    def _build_signed_url(self, url: str, policy: str, signature: str) -> str:
        """署名付きURLを構築"""
        return f"{url}?Policy={policy}&Signature={signature}&Key-Pair-Id={self.key_pair_id}"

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

    def generate_thumbnail_url(
        self,
        course_id: int,
        lecture_id: int,
        expires_in_minutes: int = 1440,  # 24時間
    ) -> Optional[str]:
        """
        サムネイルの署名付きURLを生成

        Args:
            course_id: コースID
            lecture_id: レクチャーID
            expires_in_minutes: URL有効期限（分単位）

        Returns:
            署名付きサムネイルURL
        """
        s3_key = f"{settings.s3_output_prefix}/course_{course_id}/lecture_{lecture_id}/thumbnails"
        # The actual thumbnail filename varies, so we use a wildcard pattern
        # CloudFront will serve the file at this path if it exists
        return self.generate_signed_url(s3_key, expires_in_minutes)


# シングルトンインスタンス
cloudfront_service = CloudFrontService()
