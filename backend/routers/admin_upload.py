import os
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Form
from fastapi.responses import JSONResponse
from auth.auth import get_current_user, require_admin
from services.s3_service import s3_service
from typing import Optional
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/upload", tags=["Admin Upload"])


@router.post("/")
async def upload_file(
    file: UploadFile = File(...), current_user: dict = Depends(require_admin)
):
    """Upload file to local storage (legacy endpoint)"""
    filename = file.filename
    filepath = os.path.join("uploads", filename)

    # 重複チェック
    if os.path.exists(filepath):
        raise HTTPException(status_code=400, detail="File already exists")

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
    course_id: int = Form(...),
    lecture_id: int = Form(...),
    current_user: dict = Depends(require_admin),
):
    """Upload video file to AWS S3"""
    try:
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
            course_id=course_id,
            lecture_id=lecture_id,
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
    course_id: Optional[int] = None, current_user: dict = Depends(require_admin)
):
    """List videos in S3 bucket with display names"""
    try:
        # List objects in the S3 bucket
        prefix = f"{s3_service.video_prefix}/"
        if course_id:
            prefix += f"course_{course_id}/"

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
