"""
Pytest configuration and fixtures
"""

import os
from unittest.mock import Mock, patch

import boto3
import pytest
from fastapi.testclient import TestClient
from moto import mock_aws

# Set up test environment variables before importing app
os.environ.setdefault("AWS_ACCESS_KEY_ID", "test-access-key")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "test-secret-key")
os.environ.setdefault("AWS_S3_BUCKET_NAME", "test-bucket")
os.environ.setdefault("AWS_REGION", "us-east-1")
os.environ.setdefault("CLOUDFRONT_DOMAIN_NAME", "test-cdn.cloudfront.net")
os.environ.setdefault("DB_HOST", "localhost")
os.environ.setdefault("DB_PORT", "3306")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://test:test@localhost:3306/test")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-jwt")
os.environ.setdefault("ALGORITHM", "HS256")
os.environ.setdefault("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
os.environ.setdefault("DEFAULT_PASSWORD", "testpass")
os.environ.setdefault("SUPPORTED_VIDEO_EXTENSIONS", "mp4")
os.environ.setdefault("MAX_UPLOAD_FILE_SIZE_GB", "1")
os.environ.setdefault("MULTIPART_MIN_PART_SIZE_MB", "5")
os.environ.setdefault("MULTIPART_MAX_PARTS", "1000")
os.environ.setdefault("SUPPORTED_DOCUMENT_EXTENSIONS", "pdf")
os.environ.setdefault("S3_DOCUMENT_PREFIX", "documents")
os.environ.setdefault("MAX_DOCUMENT_FILE_SIZE_MB", "10")
os.environ.setdefault("LOCAL_UPLOAD_DIR", "uploads")
os.environ.setdefault("LOCAL_STREAM_TOKEN_EXPIRE_MINUTES", "120")
os.environ.setdefault("LOCAL_STREAM_CHUNK_SIZE_KB", "1024")

from auth.auth import get_current_user, oauth2_scheme
from main import app
from models.user import Role, User


def mock_get_current_user_func():
    """Mock function for get_current_user"""
    mock_user = Mock(spec=User)
    mock_user.id = 1
    mock_user.user_key = "00000000-0000-4000-a000-000000000001"
    mock_user.email = "admin@example.com"
    mock_user.role = Role.admin.value
    return mock_user


def mock_oauth2_scheme_func():
    """Mock function for oauth2_scheme - always returns a fake token"""
    return "fake-test-token"


# Set up the overrides at module level before creating any test clients
app.dependency_overrides[get_current_user] = mock_get_current_user_func
app.dependency_overrides[oauth2_scheme] = mock_oauth2_scheme_func


@pytest.fixture
def client():
    """FastAPI test client with auth override already set"""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def mock_s3_bucket():
    """Mock S3 bucket for testing"""
    with mock_aws():
        # Create a mock S3 bucket
        s3_client = boto3.client("s3", region_name="us-east-1")
        bucket_name = "test-education-platform-bucket"
        s3_client.create_bucket(Bucket=bucket_name)

        # Mock the settings
        with patch("services.s3_service.settings") as mock_settings:
            mock_settings.s3_bucket_name = bucket_name
            mock_settings.aws_region = "us-east-1"
            mock_settings.aws_access_key_id = "test-key"
            mock_settings.aws_secret_access_key = "test-secret"
            mock_settings.s3_video_prefix = "videos"

            yield s3_client, bucket_name


@pytest.fixture
def sample_video_content():
    """Sample video content for testing"""
    return b"fake video content for testing"


@pytest.fixture
def auth_headers():
    """Mock authentication headers"""
    return {"Authorization": "Bearer mock-token"}


@pytest.fixture
def mock_admin_user():
    """Mock admin user"""
    return {"id": 1, "email": "admin@example.com", "is_admin": True}
