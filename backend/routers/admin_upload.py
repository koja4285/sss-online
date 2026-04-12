import logging
import mimetypes
import os
from typing import Optional

from auth.auth import require_admin
from config import settings
from crud.key_utils import resolve_key
from db import get_db
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
)
from fastapi.responses import JSONResponse
from models.course import Course
from models.lecture import Lecture
from models.upload import (
    AbortMultipartRequest,
    CompleteMultipartRequest,
    CompleteMultipartResponse,
    MultipartUploadInitRequest,
    MultipartUploadInitResponse,
    MultipartUploadListResponse,
    PartUrlRequest,
    PartUrlResponse,
)
from services.s3_multipart_service import s3_multipart_service
from services.s3_service import s3_service
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/upload", tags=["Admin Upload"])


@router.post("/")
async def upload_file(
    file: UploadFile = File(...), current_user: dict = Depends(require_admin)
):
    """Upload file to local storage.

    ローカルテスト専用エンドポイント。
    テスト・本番環境では POST /admin/upload/video (S3) を使用してください。
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    filename = file.filename
    filepath = os.path.join("uploads", filename)

    # 重複チェック
    if os.path.exists(filepath):
        return JSONResponse(
            content={
                "filename": filename,
                "url": f"/uploads/{filename}",
                "message": "Uploaded successfully",
            }
        )

    # 保存処理
    with open(filepath, "wb") as buffer:
        content = await file.read()
        buffer.write(content)

    return JSONResponse(
        content={
            "filename": filename,
            "url": f"/uploads/{filename}",
            "message": "Uploaded successfully",
        }
    )


@router.post("/video")
async def upload_video(
    file: UploadFile = File(...),
    course_key: str = Form(...),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_admin),
):
    """Upload video file to AWS S3"""
    try:
        # Resolve course key to internal ID
        db_course = resolve_key(db, Course, Course.course_key, course_key)

        # Validate filename
        if not file.filename:
            raise HTTPException(status_code=400, detail="Filename is required")

        # Validate file type
        if not file.content_type or not file.content_type.startswith("video/"):
            raise HTTPException(status_code=400, detail="File must be a video")

        # Check file size (limit to 500MB)
        file_content = await file.read()
        if len(file_content) > 500 * 1024 * 1024:  # 500MB
            raise HTTPException(
                status_code=400, detail="File too large. Maximum size is 500MB"
            )

        # Upload to S3
        result = await s3_service.upload_video(
            file_content=file_content,
            original_filename=file.filename,
            course_id=db_course.id,
        )

        if not result["success"]:
            raise HTTPException(status_code=500, detail=result["error"])

        return JSONResponse(
            content={
                "success": True,
                "filename": file.filename,
                "s3_key": result["s3_key"],
                "s3_url": result["s3_url"],
                "file_size": result["file_size"],
                "display_filename": result["display_filename"],
                "message": "Video uploaded to S3 successfully",
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error during video upload: {e}")
        raise HTTPException(
            status_code=500, detail="Internal server error during upload"
        )


@router.get("/video/{s3_key:path}/url")
async def get_video_url(
    s3_key: str, expiration: int = 3600, current_user: dict = Depends(require_admin)
):
    """Get presigned URL for video access"""
    try:
        presigned_url = s3_service.generate_presigned_url(s3_key, expiration)

        if not presigned_url:
            raise HTTPException(
                status_code=404, detail="Video not found or access denied"
            )

        return JSONResponse(
            content={
                "presigned_url": presigned_url,
                "expires_in": expiration,
                "message": "Presigned URL generated successfully",
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating presigned URL: {e}")
        raise HTTPException(status_code=500, detail="Error generating video URL")


@router.delete("/video/{s3_key:path}")
async def delete_video(s3_key: str, current_user: dict = Depends(require_admin)):
    """Delete video from S3"""
    try:
        success = s3_service.delete_video(s3_key)

        if not success:
            raise HTTPException(
                status_code=404, detail="Video not found or could not be deleted"
            )

        return JSONResponse(
            content={"success": True, "message": "Video deleted successfully"}
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting video: {e}")
        raise HTTPException(status_code=500, detail="Error deleting video")


@router.get("/videos")
async def list_videos(
    course_key: Optional[str] = None,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """List videos in S3 bucket with display names"""
    try:
        # List objects in the S3 bucket
        prefix = f"{s3_service.video_prefix}/"
        if course_key:
            db_course = resolve_key(db, Course, Course.course_key, course_key)
            prefix += f"course_{db_course.id}/"

        response = s3_service.s3_client.list_objects_v2(
            Bucket=s3_service.bucket_name, Prefix=prefix
        )

        videos = []
        if "Contents" in response:
            for obj in response["Contents"]:
                s3_key = obj["Key"]
                metadata = s3_service.get_video_metadata(s3_key)

                videos.append(
                    {
                        "s3_key": s3_key,
                        "display_filename": s3_service.get_display_filename(s3_key),
                        "file_size": obj["Size"],
                        "last_modified": obj["LastModified"].isoformat(),
                        "metadata": metadata.get("metadata", {}) if metadata else {},
                    }
                )

        return JSONResponse(
            content={"success": True, "videos": videos, "count": len(videos)}
        )

    except Exception as e:
        logger.error(f"Error listing videos: {e}")
        raise HTTPException(status_code=500, detail="Error listing videos")


# ============================================================
# マルチパートアップロードエンドポイント
# ============================================================


@router.post("/multipart/init", response_model=MultipartUploadInitResponse)
async def init_multipart_upload(
    request: MultipartUploadInitRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_admin),
):
    """
    マルチパートアップロードを開始し、アップロードIDとパーツ情報を返す

    大容量ファイルのアップロードを高速化・安定化するための初期化処理。
    ファイルサイズに基づいて最適なパーツサイズを自動計算。
    """
    try:
        # Resolve course key to internal ID
        db_course = resolve_key(db, Course, Course.course_key, request.course_key)

        # ファイルサイズの上限チェック
        max_file_size = settings.max_upload_file_size_gb * 1024**3
        if request.file_size > max_file_size:
            raise HTTPException(
                status_code=413,
                detail=f"ファイルサイズが大きすぎます。最大{settings.max_upload_file_size_gb}GBまでです",
            )

        # ファイル拡張子の検証（SUPPORTED_VIDEO_EXTENSIONSを参照）
        supported_extensions = [
            ext.strip().lower()
            for ext in settings.supported_video_extensions.split(",")
        ]
        if "." not in request.filename:
            raise HTTPException(status_code=400, detail="ファイル拡張子がありません")
        file_ext = request.filename.rsplit(".", 1)[-1].lower()
        if file_ext not in supported_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"サポートされていない動画形式です: .{file_ext}",
            )

        # Content-Typeをファイル名から推定
        content_type, _ = mimetypes.guess_type(request.filename)
        if not content_type:
            content_type = "application/octet-stream"

        # S3キーの生成 (講義ID不要—コース単位で保存)
        key = s3_service.generate_s3_key(request.filename, db_course.id)

        # 重複チェック: 同名ファイルが存在する場合はアップロードをスキップ
        if s3_service.check_video_exists(key):
            logger.info(f"File already exists in S3: {key}")
            return MultipartUploadInitResponse(
                upload_id="",
                s3_key=key,
                part_size=0,
                num_parts=0,
                last_part_size=0,
                already_exists=True,
            )

        # マルチパートアップロードの開始
        upload_info = s3_multipart_service.create_multipart_upload(
            key=key, content_type=content_type
        )

        # 最適なパーツサイズの計算
        part_info = s3_multipart_service.calculate_part_size(request.file_size)

        logger.info(
            f"Multipart upload initiated: {key}, "
            f"upload_id: {upload_info['upload_id']}, "
            f"parts: {part_info['num_parts']}"
        )

        return MultipartUploadInitResponse(
            upload_id=upload_info["upload_id"],
            s3_key=key,
            part_size=part_info["part_size"],
            num_parts=part_info["num_parts"],
            last_part_size=part_info["last_part_size"],
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error initializing multipart upload: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"マルチパートアップロードの初期化に失敗しました: {str(e)}",
        )


@router.post("/multipart/urls", response_model=PartUrlResponse)
async def get_multipart_upload_urls(
    request: PartUrlRequest, current_user: dict = Depends(require_admin)
):
    """
    各パーツ用の署名付きURLを生成

    クライアントがこれらのURLを使って直接S3にアップロードできる。
    各URLは1時間有効。
    """
    try:
        # パーツ数の検証
        if request.num_parts < 1 or request.num_parts > 10000:
            raise HTTPException(
                status_code=400,
                detail="パーツ数は1〜10,000の範囲内である必要があります",
            )

        urls = s3_multipart_service.generate_presigned_upload_part_urls(
            s3_object_key=request.s3_key,
            upload_id=request.upload_id,
            num_parts=request.num_parts,
            expires_in=3600,  # 1時間
        )

        logger.info(f"Generated {len(urls)} presigned URLs for key: {request.s3_key}")

        return PartUrlResponse(
            success=True,
            urls=urls,
            expires_in=3600,
            message=f"{len(urls)}個の署名付きURLを生成しました",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating presigned URLs: {e}")
        raise HTTPException(
            status_code=500, detail=f"署名付きURLの生成に失敗しました: {str(e)}"
        )


@router.post("/multipart/complete", response_model=CompleteMultipartResponse)
async def complete_multipart_upload(
    request: CompleteMultipartRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_admin),
):
    """
    マルチパートアップロードを完了し、全パーツを1つのファイルに結合

    クライアントが全パーツのアップロードを完了した後に呼び出す。
    S3が自動的にパーツを結合して1つのファイルを作成。
    lecture_idが指定されている場合、自動的にHLS変換を開始する。
    """
    try:
        # パーツ情報の検証
        if not request.parts or len(request.parts) == 0:
            raise HTTPException(status_code=400, detail="パーツ情報が空です")

        # パーツ番号の連続性チェック
        part_numbers = [part.PartNumber for part in request.parts]
        if sorted(part_numbers) != list(range(1, len(part_numbers) + 1)):
            raise HTTPException(status_code=400, detail="パーツ番号が不連続です")

        result = s3_multipart_service.complete_multipart_upload(
            s3_object_key=request.s3_key,
            upload_id=request.upload_id,
            parts=[p.model_dump() for p in request.parts],
        )

        # 動画のメタデータを取得
        metadata = s3_service.get_video_metadata(request.s3_key)
        file_size = metadata.get("content_length", 0) if metadata else 0

        logger.info(
            f"Multipart upload completed: {request.s3_key}, "
            f"etag: {result['etag']}, "
            f"file_size: {file_size}"
        )

        response = CompleteMultipartResponse(
            success=True,
            s3_key=result["key"],
            location=result["location"],
            etag=result["etag"],
            file_size=file_size,
            display_filename=s3_service.get_display_filename(request.s3_key),
            message="動画のアップロードが完了しました",
        )

        # lecture_keyが指定されている場合、HLS変換を自動開始
        if request.lecture_key:
            db_lecture = resolve_key(
                db, Lecture, Lecture.lecture_key, request.lecture_key
            )
            background_tasks.add_task(
                _start_video_processing_after_upload,
                lecture_id=db_lecture.id,
                s3_key=request.s3_key,
            )
            response.message += "。HLS変換を開始しました"
            response.video_processing_started = True
            logger.info(f"Auto-starting video processing for lecture {db_lecture.id}")

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error completing multipart upload: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"マルチパートアップロードの完了に失敗しました: {str(e)}",
        )


@router.post("/multipart/abort")
async def abort_multipart_upload(
    request: AbortMultipartRequest, current_user: dict = Depends(require_admin)
):
    """
    マルチパートアップロードを中断し、アップロード済みパーツを削除

    エラーが発生した場合やユーザーがキャンセルした場合に呼び出す。
    S3上の未完了のパーツを削除してストレージコストを削減。
    """
    try:
        result = s3_multipart_service.abort_multipart_upload(
            s3_object_key=request.s3_key, upload_id=request.upload_id
        )

        logger.info(f"Multipart upload aborted: {request.s3_key}")

        return JSONResponse(content={"success": True, "message": result["message"]})

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error aborting multipart upload: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"マルチパートアップロードの中断に失敗しました: {str(e)}",
        )


@router.get("/multipart/list", response_model=MultipartUploadListResponse)
async def list_multipart_uploads(current_user: dict = Depends(require_admin)):
    """
    進行中のマルチパートアップロード一覧を取得

    未完了のアップロードを確認・クリーンアップするための管理用エンドポイント。
    """
    try:
        uploads = s3_multipart_service.list_multipart_uploads()

        return MultipartUploadListResponse(
            success=True,
            uploads=uploads,
            count=len(uploads),
            message=f"{len(uploads)}件の進行中アップロードが見つかりました",
        )

    except Exception as e:
        logger.error(f"Error listing multipart uploads: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"マルチパートアップロード一覧の取得に失敗しました: {str(e)}",
        )


def _start_video_processing_after_upload(lecture_id: int, s3_key: str):
    """
    アップロード完了後にHLS変換を自動的に開始するバックグラウンドタスク

    Args:
        lecture_id: レクチャーID
        s3_key: S3のキー（動画ファイルパス）
    """
    from crud import video_processing_crud
    from db import SessionLocal
    from models.lecture import Lecture
    from models.video_processing import ProcessingStatus, VideoProcessingCreate
    from routers.admin_video_processing import _start_mediaconvert_job

    db = SessionLocal()
    try:
        # Get lecture object
        lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
        if not lecture:
            logger.error(f"Lecture {lecture_id} not found")
            return

        # 既存の処理中ジョブをチェック
        existing_processing = video_processing_crud.get_video_processing_by_lecture(
            db, lecture_id
        )
        if existing_processing and existing_processing.status in [
            ProcessingStatus.PENDING,
            ProcessingStatus.PROCESSING,
        ]:
            logger.warning(
                f"Lecture {lecture_id} already has a processing job in progress. Skipping auto-start."
            )
            return

        # VideoProcessingレコードを作成
        processing_create = VideoProcessingCreate(
            lecture_id=lecture_id, status=ProcessingStatus.PENDING
        )
        db_processing = video_processing_crud.create_video_processing(
            db, processing_create
        )

        logger.info(
            f"Created video processing record {db_processing.id} for lecture {lecture_id}"
        )

        # MediaConvertジョブを開始（既存のバックグラウンドタスクを再利用）
        _start_mediaconvert_job(db_processing.id, s3_key, lecture.id, lecture.course_id)

    except Exception as e:
        logger.error(
            f"Failed to auto-start video processing for lecture {lecture_id}: {e}"
        )
    finally:
        db.close()
