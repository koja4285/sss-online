"""
AWS MediaConvert Service for video processing and transcoding.
Handles HLS conversion, multiple quality outputs, and thumbnail generation.
"""

import logging
from typing import Any, Dict, List, Optional

import boto3
from botocore.exceptions import ClientError
from crud import video_processing_crud
from fastapi import BackgroundTasks, HTTPException
from models.lecture import Lecture
from models.video_processing import (
    ProcessingStatus,
    VideoProcessing,
    VideoProcessingCreate,
)
from sqlalchemy.orm import Session
from config import settings

logger = logging.getLogger(__name__)


class MediaConvertService:
    def __init__(self):
        """Initialize MediaConvert client with credentials from settings."""
        # Only initialize if MediaConvert role is configured
        self.client = None
        self.s3_client = None

        if settings.mediaconvert_role_arn:
            try:
                self.client = boto3.client(
                    "mediaconvert",
                    region_name=settings.aws_region,
                    aws_access_key_id=settings.aws_access_key_id,
                    aws_secret_access_key=settings.aws_secret_access_key,
                )
                self.s3_client = boto3.client(
                    "s3",
                    region_name=settings.aws_region,
                    aws_access_key_id=settings.aws_access_key_id,
                    aws_secret_access_key=settings.aws_secret_access_key,
                )
                logger.info("MediaConvert service initialized successfully")
            except Exception as e:
                logger.warning(f"MediaConvert initialization failed: {e}")
        else:
            logger.warning(
                "MediaConvert role ARN not configured. Video processing features will be unavailable."
            )

    def check_hls_output_exists(
        self, course_id: int, lecture_id: int, video_s3_key: str
    ) -> bool:
        """
        現在の動画ファイルに対応するHLSマスタープレイリストがS3に存在するかチェック

        Args:
            course_id: コースID
            lecture_id: レクチャーID
            video_s3_key: 動画ファイルのS3キー（例: uploads/my_video.mp4）

        Returns:
            True if HLS master playlist for this specific video exists
        """
        if not self.s3_client:
            return False

        bucket = settings.s3_output_bucket or settings.aws_s3_bucket_name
        # Derive expected master playlist name from input filename
        # MediaConvert: uploads/my_video.mp4 → my_video.m3u8
        import os

        base_name = os.path.splitext(os.path.basename(video_s3_key))[0]
        master_key = f"{settings.s3_output_prefix}/course_{course_id}/lecture_{lecture_id}/hls/{base_name}.m3u8"

        try:
            self.s3_client.head_object(Bucket=bucket, Key=master_key)
            return True
        except ClientError as e:
            if e.response["Error"]["Code"] == "404":
                return False
            logger.warning(f"Error checking HLS output for lecture {lecture_id}: {e}")
            return False

    @staticmethod
    def _start_mediaconvert_job(
        processing_id: int, video_url: str, lecture_id: int, course_id: int
    ):
        """Background task to start MediaConvert job."""
        from db import SessionLocal

        db = SessionLocal()
        try:
            # Construct S3 URIs
            input_s3_uri = f"s3://{settings.aws_s3_bucket_name}/{video_url}"
            output_s3_path = f"s3://{settings.s3_output_bucket or settings.aws_s3_bucket_name}/{settings.s3_output_prefix}/course_{course_id}/lecture_{lecture_id}"

            # Create MediaConvert job
            job_info = mediaconvert_service.create_hls_job(
                input_s3_uri=input_s3_uri,
                output_s3_path=output_s3_path,
                lecture_id=lecture_id,
            )

            # Update with job ID
            video_processing_crud.update_video_processing_status(
                db,
                processing_id,
                ProcessingStatus.PROCESSING,
                job_id=job_info["job_id"],
            )

            logger.info(
                f"MediaConvert job started for lecture {lecture_id}: {job_info['job_id']}"
            )

        except Exception as e:
            logger.error(f"Failed to start MediaConvert job: {e}")
            # Sanitize error message
            error_msg = "動画処理の開始に失敗しました"
            if "MediaConvert" in str(e) or "S3" in str(e):
                error_msg = "動画ファイルの処理中にエラーが発生しました"
            video_processing_crud.update_video_processing_status(
                db,
                processing_id,
                ProcessingStatus.FAILED,
                error_message=error_msg,
            )
        finally:
            db.close()

    def create_hls_job(
        self,
        input_s3_uri: str,
        output_s3_path: str,
        lecture_id: int,
    ) -> Dict[str, Any]:
        """
        Create a MediaConvert job for HLS transcoding with multiple qualities.

        Args:
            input_s3_uri: S3 URI of the input video (e.g., s3://bucket/videos/file.mp4)
            output_s3_path: S3 path for outputs (e.g., s3://bucket/processed/course_1/lecture_123/)
            lecture_id: Lecture ID for naming outputs

        Returns:
            Dict containing job information including job_id

        Raises:
            ClientError: If MediaConvert API call fails
            RuntimeError: If MediaConvert is not configured
        """
        if not self.client:
            raise RuntimeError(
                "MediaConvert is not configured. Please set MEDIACONVERT_ENDPOINT in your environment."
            )

        try:
            # Ensure output path ends with /
            if not output_s3_path.endswith("/"):
                output_s3_path += "/"

            job_settings = self._build_job_settings(
                input_s3_uri, output_s3_path, lecture_id
            )

            # Create the job
            response = self.client.create_job(**job_settings)

            logger.info(f"MediaConvert job created: {response['Job']['Id']}")

            return {
                "job_id": response["Job"]["Id"],
                "status": response["Job"]["Status"],
                "output_path": output_s3_path,
            }

        except ClientError as e:
            logger.error(f"Failed to create MediaConvert job: {e}")
            raise

    def _build_job_settings(
        self, input_s3_uri: str, output_s3_path: str, lecture_id: int
    ) -> Dict[str, Any]:
        """
        Build job settings for MediaConvert with multiple quality outputs.

        Creates HLS outputs for: 1080p, 720p, 480p, 360p
        Also generates thumbnails.
        """
        job_settings = {
            "Role": settings.mediaconvert_role_arn,
            "Settings": {
                "Inputs": [
                    {
                        "FileInput": input_s3_uri,
                        "AudioSelectors": {
                            "Audio Selector 1": {
                                "DefaultSelection": "DEFAULT",
                            }
                        },
                        "VideoSelector": {},
                        "TimecodeSource": "ZEROBASED",
                    }
                ],
                "OutputGroups": [
                    # HLS Output Group
                    self._create_hls_output_group(output_s3_path, lecture_id),
                    # Thumbnail Output Group
                    self._create_thumbnail_output_group(output_s3_path, lecture_id),
                ],
            },
        }

        # Add queue if specified
        if settings.mediaconvert_queue_arn:
            job_settings["Queue"] = settings.mediaconvert_queue_arn

        return job_settings

    def _create_hls_output_group(
        self, output_s3_path: str, lecture_id: int
    ) -> Dict[str, Any]:
        """Create HLS output group with multiple quality levels."""
        return {
            "Name": "HLS",
            "OutputGroupSettings": {
                "Type": "HLS_GROUP_SETTINGS",
                "HlsGroupSettings": {
                    "SegmentLength": 10,
                    "MinSegmentLength": 0,
                    "Destination": f"{output_s3_path}hls/",
                    "SegmentControl": "SEGMENTED_FILES",
                },
            },
            "Outputs": [
                self._create_hls_output("1080p", 1920, 1080, 5000000, 128000),
                self._create_hls_output("720p", 1280, 720, 3000000, 128000),
                self._create_hls_output("480p", 854, 480, 1500000, 96000),
                self._create_hls_output("360p", 640, 360, 800000, 96000),
            ],
        }

    def _create_hls_output(
        self,
        name_modifier: str,
        width: int,
        height: int,
        video_bitrate: int,
        audio_bitrate: int,
    ) -> Dict[str, Any]:
        """Create a single HLS output configuration."""
        return {
            "NameModifier": f"_{name_modifier}",
            "ContainerSettings": {
                "Container": "M3U8",
                "M3u8Settings": {
                    "AudioFramesPerPes": 4,
                    "PcrControl": "PCR_EVERY_PES_PACKET",
                    "PmtPid": 480,
                    "PrivateMetadataPid": 503,
                    "ProgramNumber": 1,
                    "PatInterval": 0,
                    "PmtInterval": 0,
                    "Scte35Source": "NONE",
                    "TimedMetadata": "NONE",
                    "VideoPid": 481,
                    "AudioPids": [482, 483, 484, 485],
                },
            },
            "VideoDescription": {
                "Width": width,
                "Height": height,
                "CodecSettings": {
                    "Codec": "H_264",
                    "H264Settings": {
                        "RateControlMode": "CBR",
                        "Bitrate": video_bitrate,
                        "CodecProfile": "MAIN",
                        "CodecLevel": "AUTO",
                        "GopSize": 90,
                        "GopSizeUnits": "FRAMES",
                        "NumberBFramesBetweenReferenceFrames": 2,
                        "FramerateControl": "INITIALIZE_FROM_SOURCE",
                        "SceneChangeDetect": "ENABLED",
                    },
                },
            },
            "AudioDescriptions": [
                {
                    "CodecSettings": {
                        "Codec": "AAC",
                        "AacSettings": {
                            "Bitrate": audio_bitrate,
                            "CodingMode": "CODING_MODE_2_0",
                            "SampleRate": 48000,
                        },
                    },
                    "AudioSourceName": "Audio Selector 1",
                }
            ],
        }

    def _create_thumbnail_output_group(
        self, output_s3_path: str, lecture_id: int
    ) -> Dict[str, Any]:
        """Create thumbnail output group to extract a frame at 5 seconds."""
        return {
            "Name": "Thumbnails",
            "OutputGroupSettings": {
                "Type": "FILE_GROUP_SETTINGS",
                "FileGroupSettings": {
                    "Destination": f"{output_s3_path}thumbnails/",
                },
            },
            "Outputs": [
                {
                    "ContainerSettings": {"Container": "RAW"},
                    "VideoDescription": {
                        "Width": 1280,
                        "Height": 720,
                        "CodecSettings": {
                            "Codec": "FRAME_CAPTURE",
                            "FrameCaptureSettings": {
                                "FramerateNumerator": 1,
                                "FramerateDenominator": 5,  # Capture 1 frame every 5 seconds
                                "MaxCaptures": 1,  # Only capture 1 frame
                                "Quality": 80,
                            },
                        },
                    },
                    "NameModifier": "_thumbnail",
                }
            ],
        }

    def get_job_status(self, job_id: str) -> Dict[str, Any]:
        """
        Get the current status of a MediaConvert job.

        Args:
            job_id: MediaConvert job ID

        Returns:
            Dict containing job status information

        Raises:
            RuntimeError: If MediaConvert is not configured
        """
        if not self.client:
            raise RuntimeError(
                "MediaConvert is not configured. Please set MEDIACONVERT_ROLE_ARN in your environment."
            )

        try:
            response = self.client.get_job(Id=job_id)
            job = response["Job"]

            return {
                "job_id": job["Id"],
                "status": job["Status"],
                "progress": job.get("JobPercentComplete", 0),
                "error_message": job.get("ErrorMessage"),
                "created_at": job.get("CreatedAt"),
                "outputs": self._extract_output_urls(job)
                if job["Status"] == "COMPLETE"
                else None,
            }

        except ClientError as e:
            logger.error(f"Failed to get job status for {job_id}: {e}")
            raise

    def _extract_output_urls(self, job: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract output URLs by listing S3 files in the output directories.

        Returns:
            Dict with HLS master URL and thumbnail URL
        """
        outputs = {}

        logger.info(f"Extracting outputs from job: {job.get('Id')}")

        if not self.s3_client:
            logger.error("S3 client not initialized")
            return outputs

        try:
            # Extract output paths from job settings instead of OutputDetails
            settings = job.get("Settings", {})
            output_groups = settings.get("OutputGroups", [])

            for output_group in output_groups:
                group_name = output_group.get("Name", "")
                output_group_settings = output_group.get("OutputGroupSettings", {})

                # HLS output group
                if output_group_settings.get("Type") == "HLS_GROUP_SETTINGS":
                    hls_settings = output_group_settings.get("HlsGroupSettings", {})
                    destination = hls_settings.get("Destination", "")
                    if destination:
                        # Parse s3://bucket/path format
                        s3_path = destination.replace("s3://", "")
                        bucket = s3_path.split("/")[0]
                        prefix = "/".join(s3_path.split("/")[1:])

                        # List files in HLS directory
                        response = self.s3_client.list_objects_v2(
                            Bucket=bucket, Prefix=prefix
                        )

                        # Find master playlist (without quality suffix)
                        for obj in response.get("Contents", []):
                            key = obj["Key"]
                            if key.endswith(".m3u8"):
                                filename = key.split("/")[-1]
                                # Master playlist doesn't have quality indicators
                                if not any(
                                    q in filename
                                    for q in ["1080p", "720p", "480p", "360p"]
                                ):
                                    outputs["hls_master_url"] = f"s3://{bucket}/{key}"
                                    logger.info(
                                        f"Found HLS master URL: {outputs['hls_master_url']}"
                                    )
                                    break

                # Thumbnail/File output group
                elif output_group_settings.get("Type") == "FILE_GROUP_SETTINGS":
                    file_settings = output_group_settings.get("FileGroupSettings", {})
                    destination = file_settings.get("Destination", "")
                    if destination and "thumbnail" in group_name.lower():
                        # Parse s3://bucket/path format
                        s3_path = destination.replace("s3://", "")
                        bucket = s3_path.split("/")[0]
                        prefix = "/".join(s3_path.split("/")[1:])

                        # List files in thumbnail directory
                        response = self.s3_client.list_objects_v2(
                            Bucket=bucket, Prefix=prefix
                        )

                        # Find thumbnail image
                        for obj in response.get("Contents", []):
                            key = obj["Key"]
                            if key.endswith((".jpg", ".png")):
                                outputs["thumbnail_url"] = f"s3://{bucket}/{key}"
                                logger.info(
                                    f"Found thumbnail URL: {outputs['thumbnail_url']}"
                                )
                                break

            if not outputs:
                logger.warning(f"No outputs found in S3 for job {job.get('Id')}")

        except Exception as e:
            logger.error(f"Error extracting output URLs: {e}")

        return outputs

    def start_processing(
        self,
        db: Session,
        lecture: Lecture,
        background_tasks: BackgroundTasks,
    ) -> VideoProcessing:
        """
        ビデオ処理ジョブを開始する（APIエンドポイント用）

        - 重複ジョブチェックを行い、既にジョブが実行中の場合はHTTPExceptionを発生
        - VideoProcessingレコードを作成
        - バックグラウンドでMediaConvertジョブをスケジュール
        """
        existing = video_processing_crud.get_video_processing_by_lecture(db, lecture.id)
        if existing and existing.status in [
            ProcessingStatus.PENDING,
            ProcessingStatus.PROCESSING,
        ]:
            raise HTTPException(
                status_code=400,
                detail=f"この講義は既に処理中です（ステータス: {existing.status}）",
            )

        db_processing = video_processing_crud.create_video_processing(
            db,
            VideoProcessingCreate(
                lecture_id=lecture.id, status=ProcessingStatus.PENDING
            ),
        )

        background_tasks.add_task(
            self._start_mediaconvert_job,
            db_processing.id,
            lecture.url,
            lecture.id,
            lecture.course_id,
        )

        return db_processing

    def retry_processing(
        self,
        db: Session,
        processing: VideoProcessing,
        lecture: Lecture,
        background_tasks: BackgroundTasks,
    ) -> VideoProcessing:
        """失敗したビデオ処理ジョブをリトライする"""
        if str(processing.status.value) != ProcessingStatus.FAILED.value:
            raise HTTPException(
                status_code=400, detail="失敗した処理のみリトライできます"
            )

        if not lecture or not lecture.url:
            raise HTTPException(
                status_code=400, detail="講義または動画ファイルが見つかりません"
            )

        video_processing_crud.update_video_processing_status(
            db, processing.id, ProcessingStatus.PENDING, error_message=None
        )

        background_tasks.add_task(
            self._start_mediaconvert_job,
            processing.id,
            lecture.url,
            lecture.id,
            lecture.course_id,
        )

        db.refresh(processing)
        return processing

    def start_processing_background(self, lecture_id: int, s3_key: str) -> None:
        """
        レクチャー作成・更新時に自動的にHLS変換を開始するバックグラウンドタスク

        - 重複ジョブチェック（処理中のジョブがあればスキップ）
        - HLS変換済みチェック（変換済みならスキップ）
        """
        from db import SessionLocal

        db = SessionLocal()
        processing_id: Optional[int] = None
        course_id: Optional[int] = None
        try:
            lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
            if not lecture:
                logger.error(f"Lecture {lecture_id} not found")
                return

            existing = video_processing_crud.get_video_processing_by_lecture(
                db, lecture_id
            )
            if existing and existing.status in [
                ProcessingStatus.PENDING,
                ProcessingStatus.PROCESSING,
            ]:
                logger.warning(
                    f"Lecture {lecture_id} already has a processing job in progress. Skipping."
                )
                return

            if self.check_hls_output_exists(lecture.course_id, lecture_id, s3_key):
                logger.info(
                    f"HLS output already exists for lecture {lecture_id}. Skipping conversion."
                )
                return

            db_processing = video_processing_crud.create_video_processing(
                db,
                VideoProcessingCreate(
                    lecture_id=lecture_id, status=ProcessingStatus.PENDING
                ),
            )
            processing_id = db_processing.id
            course_id = lecture.course_id
            logger.info(
                f"Created video processing record {processing_id} for lecture {lecture_id}"
            )
        except Exception as e:
            logger.error(
                f"Failed to prepare video processing for lecture {lecture_id}: {e}"
            )
            return
        finally:
            db.close()

        if processing_id is not None:
            self._start_mediaconvert_job(
                processing_id,
                s3_key,
                lecture_id,
                course_id,  # type: ignore[arg-type]
            )

    def sync_job_status(
        self,
        db: Session,
        processing: VideoProcessing,
    ) -> Dict[str, Any]:
        """
        MediaConvertのジョブステータスをポーリングし、DBを更新する

        Returns dict with keys: progress, status (if changed), outputs (if complete), error_message (if failed)
        """
        if processing.job_id is None or processing.status not in [
            ProcessingStatus.PROCESSING,
            ProcessingStatus.PENDING,
            ProcessingStatus.COMPLETED,
        ]:
            return {}

        try:
            job_status = self.get_job_status(processing.job_id)
            result: Dict[str, Any] = {"progress": job_status.get("progress", 0)}

            if job_status["status"] == "COMPLETE":
                outputs = job_status.get("outputs") or {}
                video_processing_crud.update_video_processing_outputs(
                    db, processing.id, outputs, outputs.get("thumbnail_url")
                )
                result["status"] = ProcessingStatus.COMPLETED
                result["progress"] = 100
                result["outputs"] = outputs

            elif job_status["status"] == "ERROR":
                error_msg = job_status.get("error_message")
                video_processing_crud.update_video_processing_status(
                    db,
                    processing.id,
                    ProcessingStatus.FAILED,
                    error_message=error_msg,
                )
                result["status"] = ProcessingStatus.FAILED
                result["error_message"] = error_msg

            return result

        except Exception as e:
            logger.error(f"Failed to get MediaConvert job status: {e}")
            return {}

    def cancel_job(self, job_id: str) -> bool:
        """
        Cancel a running MediaConvert job.

        Args:
            job_id: MediaConvert job ID

        Returns:
            True if successfully cancelled

        Raises:
            RuntimeError: If MediaConvert is not configured
        """
        if not self.client:
            raise RuntimeError(
                "MediaConvert is not configured. Please set MEDIACONVERT_ROLE_ARN in your environment."
            )

        try:
            self.client.cancel_job(Id=job_id)
            logger.info(f"MediaConvert job cancelled: {job_id}")
            return True
        except ClientError as e:
            logger.error(f"Failed to cancel job {job_id}: {e}")
            return False

    def list_jobs(
        self, status: Optional[str] = None, max_results: int = 20
    ) -> List[Dict[str, Any]]:
        """
        List MediaConvert jobs.

        Args:
            status: Filter by status (SUBMITTED, PROGRESSING, COMPLETE, CANCELED, ERROR)
            max_results: Maximum number of jobs to return

        Returns:
            List of job summaries

        Raises:
            RuntimeError: If MediaConvert is not configured
        """
        if not self.client:
            logger.warning("MediaConvert is not configured")
            return []

        try:
            params = {"MaxResults": max_results, "Order": "DESCENDING"}
            if status:
                params["Status"] = status

            response = self.client.list_jobs(**params)

            return [
                {
                    "job_id": job["Id"],
                    "status": job["Status"],
                    "created_at": job.get("CreatedAt"),
                    "progress": job.get("JobPercentComplete", 0),
                }
                for job in response.get("Jobs", [])
            ]

        except ClientError as e:
            logger.error(f"Failed to list jobs: {e}")
            return []


# Singleton instance
mediaconvert_service = MediaConvertService()
