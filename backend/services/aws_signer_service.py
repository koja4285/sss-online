"""
AWS署名付きURL生成サービス (S3 Presigned URL方式)

S3のpresigned URLを生成し、CloudFrontドメインに置き換える方式。
cloudfront_service.pyのCloudFront署名方式と異なるアプローチ。
"""

import logging
import re
from typing import Optional

import boto3

from config import settings

logger = logging.getLogger(__name__)


class AwsSignerService:
    """S3 Presigned URL生成 + CloudFrontドメイン置換サービス"""

    def __init__(self):
        self.cloudfront_domain = settings.cloudfront_domain_name
        self.region = settings.aws_region
        self.bucket_name = settings.aws_s3_bucket_name
        self.output_prefix = settings.s3_output_prefix
        self.thumbnail_prefix = settings.s3_thumbnail_prefix
        self.session = boto3.Session(
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
            region_name=self.region,
        )

    def generate_presigned_url(
        self,
        s3_key: str,
        expires_in_seconds: int = 3600,
    ) -> Optional[str]:
        """
        S3 Presigned URLを生成

        Args:
            s3_key: S3オブジェクトキー
            expires_in_seconds: URL有効期限（秒単位、デフォルト1時間）

        Returns:
            Presigned URL（CloudFrontドメイン設定時は置換済み）、失敗時はNone
        """
        try:
            s3_client = self.session.client("s3", region_name=self.region)
            presigned_url = s3_client.generate_presigned_url(
                ClientMethod="get_object",
                Params={
                    "Bucket": self.bucket_name,
                    "Key": s3_key,
                },
                ExpiresIn=expires_in_seconds,
            )

            # CloudFrontドメインが設定されている場合、S3ドメインを置換
            if self.cloudfront_domain:
                presigned_url = self._replace_domain(presigned_url)

            return presigned_url

        except Exception as e:
            logger.error(f"Presigned URL生成エラー: {e}")
            return None

    def _replace_domain(self, url: str) -> str:
        """
        S3のURLドメインをCloudFrontドメインに置換

        対応フォーマット:
        - https://{bucket}.s3.{region}.amazonaws.com/...
        - https://{bucket}.s3.amazonaws.com/...
        """
        pattern = r"https://[^/]+\.s3[^/]*\.amazonaws\.com/"
        replacement = f"https://{self.cloudfront_domain}/"
        return re.sub(pattern, replacement, url)

    def generate_master_playlist_url(
        self,
        course_id: int,
        lecture_id: int,
        master_playlist_filename: str,
        expires_in_seconds: int = 3600,
    ) -> Optional[str]:
        """
        HLSマスタープレイリストの署名付きURLを生成

        Args:
            course_id: コースID
            lecture_id: レクチャーID
            master_playlist_filename: マスタープレイリストのファイル名
            expires_in_seconds: URL有効期限（秒単位）

        Returns:
            署名付きURL
        """
        s3_key = f"{self.output_prefix}/course_{course_id}/lecture_{lecture_id}/hls/{master_playlist_filename}"
        return self.generate_presigned_url(s3_key, expires_in_seconds)

    def generate_thumbnail_url(
        self,
        course_id: int,
        lecture_id: int,
        expires_in_seconds: int = 86400,  # 24時間
    ) -> Optional[str]:
        """
        サムネイルの署名付きURLを生成

        Args:
            course_id: コースID
            lecture_id: レクチャーID
            expires_in_seconds: URL有効期限（秒単位、デフォルト24時間）

        Returns:
            署名付きサムネイルURL
        """
        s3_key = f"{self.output_prefix}/course_{course_id}/lecture_{lecture_id}/{self.thumbnail_prefix}/thumbnail.jpg"
        return self.generate_presigned_url(s3_key, expires_in_seconds)


# シングルトンインスタンス
aws_signer_service = AwsSignerService()
