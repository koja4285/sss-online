"""
Pytest configuration and fixtures
"""

import pytest
import os
from unittest.mock import Mock, patch
from moto import mock_aws
import boto3
from fastapi.testclient import TestClient
from main import app
from config import settings


@pytest.fixture
def client():
    """FastAPI test client"""
    return TestClient(app)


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
