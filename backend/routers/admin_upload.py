import logging
import mimetypes
from typing import Optional

from auth.auth import require_admin
from config import settings
from crud.key_utils import resolve_key
from db import get_db
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
)
from fastapi.responses import JSONResponse
from models.course import Course
from models.upload import (
    AbortMultipartRequest,
    CompleteMultipartRequest,
    CompleteMultipartResponse,
    DocumentUploadResponse,
    LocalUploadResponse,
    MultipartUploadInitRequest,
    MultipartUploadInitResponse,
    MultipartUploadListResponse,
    PartUrlRequest,
    PartUrlResponse,
)
from services.local_stream_service import local_stream_service
from services.s3_multipart_service import s3_multipart_service
from services.s3_service import s3_service
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/upload", tags=["Admin Upload"])


def validate_extension(filename: str, allowed_extensions_csv: str) -> str:
    """ファイル拡張子を検証し、拡張子を返す。未対応の場合はHTTPExceptionを発生させる"""
    supported = [ext.strip().lower() for ext in allowed_extensions_csv.split(",")]
    if "." not in filename:
        raise HTTPException(status_code=400, detail="ファイル拡張子がありません")
    file_ext = filename.rsplit(".", 1)[-1].lower()
    if file_ext not in supported:
        raise HTTPException(
            status_code=400,
            detail=f"サポートされていないファイル形式です: .{file_ext}",
        )
    return file_ext


@router.post("/", response_model=LocalUploadResponse)
async def upload_file(
    file: UploadFile = File(...), current_user: dict = Depends(require_admin)
):
    """動画をローカルストレージ(uploadsディレクトリ)に保存する

    返却される url を lecture.url に保存すると、ローカル配信
    (POST /courses/{course_key}/lectures/{lecture_key}/local-stream-session) で再生できる。
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="ファイル名は必須です")

    if not file.content_type or not file.content_type.startswith("video/"):
        raise HTTPException(status_code=400, detail="動画ファイルを選択してください")

    validate_extension(file.filename, settings.supported_video_extensions)

    url, file_size = await local_stream_service.save_upload(file)

    logger.info(f"Local video uploaded: {url} by user {current_user.user_key}")

    return LocalUploadResponse(
        filename=file.filename,
        url=url,
        file_size=file_size,
        message="動画のアップロードが完了しました",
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

        # Validate file extension
        validate_extension(file.filename, settings.supported_video_extensions)

        # Check file size (limit to 500MB)
        file_content = await file.read()
        if len(file_content) > 500 * 1024 * 1024:  # 500MB
            raise HTTPException(
                status_code=400, detail="File too large. Maximum size is 500MB"
            )

        # Upload to S3
        result = await s3_service.upload_file(
            file_content=file_content,
            original_filename=file.filename,
            course_id=db_course.id,
            prefix=settings.s3_video_prefix,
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
        success = s3_service.delete_file(s3_key)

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
                metadata = s3_service.get_file_metadata(s3_key)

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
        validate_extension(request.filename, settings.supported_video_extensions)

        # Content-Typeをファイル名から推定
        content_type, _ = mimetypes.guess_type(request.filename)
        if not content_type:
            content_type = "application/octet-stream"

        # S3キーの生成 (講義ID不要—コース単位で保存)
        key = s3_service.generate_s3_key(
            request.filename, db_course.id, settings.s3_video_prefix
        )

        # 重複チェック: 同名ファイルが存在する場合はアップロードをスキップ
        if s3_service.check_file_exists(key):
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
    current_user: dict = Depends(require_admin),
):
    """
    マルチパートアップロードを完了し、全パーツを1つのファイルに結合

    クライアントが全パーツのアップロードを完了した後に呼び出す。
    S3が自動的にパーツを結合して1つのファイルを作成。
    HLS変換はレクチャー作成時に自動開始される。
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

        # ファイルのメタデータを取得
        metadata = s3_service.get_file_metadata(request.s3_key)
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


# ============================================================
# ドキュメントアップロードエンドポイント
# ============================================================


@router.post("/document", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    course_key: str = Form(...),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_admin),
):
    """ドキュメントファイルをS3にアップロードする"""
    try:
        # Resolve course key to internal ID
        db_course = resolve_key(db, Course, Course.course_key, course_key)

        # Validate filename
        if not file.filename:
            raise HTTPException(status_code=400, detail="ファイル名は必須です")

        # Validate file extension
        validate_extension(file.filename, settings.supported_document_extensions)

        # Check file size
        file_content = await file.read()
        max_size = settings.max_document_file_size_mb * 1024 * 1024
        if len(file_content) > max_size:
            raise HTTPException(
                status_code=400,
                detail=f"ファイルサイズが大きすぎます。最大{settings.max_document_file_size_mb}MBまでです",
            )

        # Upload to S3
        result = await s3_service.upload_file(
            file_content=file_content,
            original_filename=file.filename,
            course_id=db_course.id,
            prefix=settings.s3_document_prefix,
        )

        if not result["success"]:
            raise HTTPException(status_code=500, detail=result["error"])

        return DocumentUploadResponse(
            success=True,
            filename=file.filename,
            s3_key=result["s3_key"],
            s3_url=result["s3_url"],
            file_size=result["file_size"],
            display_filename=result["display_filename"],
            message="ドキュメントのアップロードが完了しました",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error during document upload: {e}")
        raise HTTPException(
            status_code=500, detail="ドキュメントアップロード中にエラーが発生しました"
        )
