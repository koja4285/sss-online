"""
Unit tests for video_processing_crud
"""

import json
from datetime import datetime
from unittest.mock import Mock, patch

import pytest
from crud import video_processing_crud
from models.video_processing import (
    ProcessingStatus,
    VideoProcessing,
    VideoProcessingCreate,
    VideoProcessingUpdate,
)


class TestVideoProcessingCrud:
    """Test cases for video processing CRUD operations"""

    @pytest.fixture
    def mock_db_session(self):
        """Mock database session"""
        mock_db = Mock()
        mock_query = Mock()
        mock_db.query.return_value = mock_query
        return mock_db

    @pytest.fixture
    def sample_video_processing(self):
        """Sample VideoProcessing instance"""
        processing = Mock(spec=VideoProcessing)
        processing.id = 1
        processing.lecture_id = 1
        processing.status = ProcessingStatus.PENDING
        processing.job_id = None
        processing.output_urls = None
        processing.thumbnail_url = None
        processing.error_message = None
        processing.created_date = datetime.now()
        processing.updated_date = None
        return processing

    @pytest.fixture
    def sample_create_data(self):
        """Sample VideoProcessingCreate data"""
        return VideoProcessingCreate(
            lecture_id=1,
            status=ProcessingStatus.PENDING,
        )

    def test_create_video_processing(self, mock_db_session, sample_create_data):
        """Test creating a new video processing record"""
        result = video_processing_crud.create_video_processing(
            mock_db_session, sample_create_data
        )

        assert result is not None
        mock_db_session.add.assert_called_once()
        mock_db_session.commit.assert_called_once()
        mock_db_session.refresh.assert_called_once()

    def test_get_video_processing_success(
        self, mock_db_session, sample_video_processing
    ):
        """Test getting a video processing record by ID"""
        mock_query = mock_db_session.query.return_value
        mock_filter = mock_query.filter.return_value
        mock_filter.first.return_value = sample_video_processing

        result = video_processing_crud.get_video_processing(mock_db_session, 1)

        assert result == sample_video_processing
        mock_db_session.query.assert_called_once_with(VideoProcessing)
        mock_query.filter.assert_called_once()

    def test_get_video_processing_not_found(self, mock_db_session):
        """Test getting non-existent video processing record"""
        mock_query = mock_db_session.query.return_value
        mock_filter = mock_query.filter.return_value
        mock_filter.first.return_value = None

        result = video_processing_crud.get_video_processing(mock_db_session, 999)

        assert result is None

    def test_get_video_processing_by_lecture_success(
        self, mock_db_session, sample_video_processing
    ):
        """Test getting video processing by lecture ID"""
        mock_query = mock_db_session.query.return_value
        mock_filter = mock_query.filter.return_value
        mock_order = mock_filter.order_by.return_value
        mock_order.first.return_value = sample_video_processing

        result = video_processing_crud.get_video_processing_by_lecture(
            mock_db_session, 1
        )

        assert result == sample_video_processing
        mock_query.filter.assert_called_once()
        mock_filter.order_by.assert_called_once()

    def test_get_video_processing_by_lecture_not_found(self, mock_db_session):
        """Test getting video processing by non-existent lecture"""
        mock_query = mock_db_session.query.return_value
        mock_filter = mock_query.filter.return_value
        mock_order = mock_filter.order_by.return_value
        mock_order.first.return_value = None

        result = video_processing_crud.get_video_processing_by_lecture(
            mock_db_session, 999
        )

        assert result is None

    def test_get_all_video_processing_by_lecture(self, mock_db_session):
        """Test getting all video processing records for a lecture"""
        processing1 = Mock(spec=VideoProcessing)
        processing1.id = 1
        processing1.lecture_id = 1
        processing1.status = ProcessingStatus.COMPLETED

        processing2 = Mock(spec=VideoProcessing)
        processing2.id = 2
        processing2.lecture_id = 1
        processing2.status = ProcessingStatus.FAILED

        mock_query = mock_db_session.query.return_value
        mock_filter = mock_query.filter.return_value
        mock_order = mock_filter.order_by.return_value
        mock_order.all.return_value = [processing1, processing2]

        result = video_processing_crud.get_all_video_processing_by_lecture(
            mock_db_session, 1
        )

        assert len(result) == 2
        assert result[0].id == 1
        assert result[1].id == 2

    def test_get_video_processing_by_status(self, mock_db_session):
        """Test getting video processing records by status"""
        processing1 = Mock(spec=VideoProcessing)
        processing1.id = 1
        processing1.status = ProcessingStatus.PENDING

        processing2 = Mock(spec=VideoProcessing)
        processing2.id = 2
        processing2.status = ProcessingStatus.PENDING

        mock_query = mock_db_session.query.return_value
        mock_filter = mock_query.filter.return_value
        mock_order = mock_filter.order_by.return_value
        mock_offset = mock_order.offset.return_value
        mock_limit = mock_offset.limit.return_value
        mock_limit.all.return_value = [processing1, processing2]

        result = video_processing_crud.get_video_processing_by_status(
            mock_db_session, ProcessingStatus.PENDING, skip=0, limit=100
        )

        assert len(result) == 2
        assert all(p.status == ProcessingStatus.PENDING for p in result)

    def test_get_video_processing_list(self, mock_db_session):
        """Test getting list of video processing records"""
        processing_list = [Mock(spec=VideoProcessing) for _ in range(3)]

        mock_query = mock_db_session.query.return_value
        mock_order = mock_query.order_by.return_value
        mock_offset = mock_order.offset.return_value
        mock_limit = mock_offset.limit.return_value
        mock_limit.all.return_value = processing_list

        result = video_processing_crud.get_video_processing_list(
            mock_db_session, skip=0, limit=100
        )

        assert len(result) == 3

    def test_update_video_processing_success(
        self, mock_db_session, sample_video_processing
    ):
        """Test updating video processing record"""
        mock_query = mock_db_session.query.return_value
        mock_filter = mock_query.filter.return_value
        mock_filter.first.return_value = sample_video_processing

        update_data = VideoProcessingUpdate(
            status=ProcessingStatus.PROCESSING, job_id="job123"
        )

        result = video_processing_crud.update_video_processing(
            mock_db_session, 1, update_data
        )

        assert result == sample_video_processing
        mock_db_session.commit.assert_called_once()
        mock_db_session.refresh.assert_called_once()

    def test_update_video_processing_not_found(self, mock_db_session):
        """Test updating non-existent video processing record"""
        mock_query = mock_db_session.query.return_value
        mock_filter = mock_query.filter.return_value
        mock_filter.first.return_value = None

        update_data = VideoProcessingUpdate(status=ProcessingStatus.PROCESSING)

        result = video_processing_crud.update_video_processing(
            mock_db_session, 999, update_data
        )

        assert result is None

    def test_update_video_processing_status_success(
        self, mock_db_session, sample_video_processing
    ):
        """Test updating video processing status"""
        mock_query = mock_db_session.query.return_value
        mock_filter = mock_query.filter.return_value
        mock_filter.first.return_value = sample_video_processing

        result = video_processing_crud.update_video_processing_status(
            mock_db_session,
            1,
            ProcessingStatus.PROCESSING,
            job_id="job123",
            error_message=None,
        )

        assert result == sample_video_processing
        assert result.status == ProcessingStatus.PROCESSING
        assert result.job_id == "job123"
        mock_db_session.commit.assert_called_once()

    def test_update_video_processing_status_with_error(
        self, mock_db_session, sample_video_processing
    ):
        """Test updating video processing status with error message"""
        mock_query = mock_db_session.query.return_value
        mock_filter = mock_query.filter.return_value
        mock_filter.first.return_value = sample_video_processing

        result = video_processing_crud.update_video_processing_status(
            mock_db_session,
            1,
            ProcessingStatus.FAILED,
            error_message="Processing failed",
        )

        assert result.status == ProcessingStatus.FAILED
        assert result.error_message == "Processing failed"

    def test_update_video_processing_outputs_success(
        self, mock_db_session, sample_video_processing
    ):
        """Test updating video processing outputs"""
        mock_query = mock_db_session.query.return_value
        mock_filter = mock_query.filter.return_value
        mock_filter.first.return_value = sample_video_processing

        output_urls = {
            "hls_master_url": "s3://bucket/processed/video.m3u8",
            "thumbnail_url": "s3://bucket/processed/thumb.jpg",
        }

        result = video_processing_crud.update_video_processing_outputs(
            mock_db_session,
            1,
            output_urls,
            thumbnail_url="s3://bucket/thumb.jpg",
        )

        assert result == sample_video_processing
        assert result.status == ProcessingStatus.COMPLETED
        assert result.output_urls == json.dumps(output_urls)
        assert result.thumbnail_url == "s3://bucket/thumb.jpg"
        mock_db_session.commit.assert_called_once()

    def test_update_video_processing_outputs_not_found(self, mock_db_session):
        """Test updating outputs for non-existent record"""
        mock_query = mock_db_session.query.return_value
        mock_filter = mock_query.filter.return_value
        mock_filter.first.return_value = None

        output_urls = {"hls_master_url": "s3://bucket/video.m3u8"}

        result = video_processing_crud.update_video_processing_outputs(
            mock_db_session, 999, output_urls
        )

        assert result is None

    def test_delete_video_processing_success(
        self, mock_db_session, sample_video_processing
    ):
        """Test deleting video processing record"""
        mock_query = mock_db_session.query.return_value
        mock_filter = mock_query.filter.return_value
        mock_filter.first.return_value = sample_video_processing

        result = video_processing_crud.delete_video_processing(mock_db_session, 1)

        assert result is True
        mock_db_session.delete.assert_called_once_with(sample_video_processing)
        mock_db_session.commit.assert_called_once()

    def test_delete_video_processing_not_found(self, mock_db_session):
        """Test deleting non-existent video processing record"""
        mock_query = mock_db_session.query.return_value
        mock_filter = mock_query.filter.return_value
        mock_filter.first.return_value = None

        result = video_processing_crud.delete_video_processing(mock_db_session, 999)

        assert result is False
        mock_db_session.delete.assert_not_called()

    def test_get_pending_processing_count(self, mock_db_session):
        """Test getting count of pending processing jobs"""
        mock_query = mock_db_session.query.return_value
        mock_filter = mock_query.filter.return_value
        mock_filter.count.return_value = 5

        result = video_processing_crud.get_pending_processing_count(mock_db_session)

        assert result == 5
        mock_query.filter.assert_called_once()
        mock_filter.count.assert_called_once()

    def test_get_processing_stats(self, mock_db_session):
        """Test getting processing statistics"""
        # Create separate mock queries for each status
        mock_pending = Mock()
        mock_pending.count.return_value = 2

        mock_processing = Mock()
        mock_processing.count.return_value = 3

        mock_completed = Mock()
        mock_completed.count.return_value = 10

        mock_failed = Mock()
        mock_failed.count.return_value = 1

        mock_query = mock_db_session.query.return_value
        # Return different mock objects for each filter call
        mock_query.filter.side_effect = [
            mock_pending,
            mock_processing,
            mock_completed,
            mock_failed,
        ]

        result = video_processing_crud.get_processing_stats(mock_db_session)

        assert result["pending"] == 2
        assert result["processing"] == 3
        assert result["completed"] == 10
        assert result["failed"] == 1
        assert mock_query.filter.call_count == 4
