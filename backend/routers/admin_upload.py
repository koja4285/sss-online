import os
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from fastapi.responses import JSONResponse
from auth.auth import get_current_user, require_admin

UPLOAD_DIR = "uploads"

router = APIRouter(prefix="/admin/upload", tags=["Admin Upload"])


@router.post("/")
async def upload_file(
    file: UploadFile = File(...), current_user: dict = Depends(require_admin)
):
    filename = file.filename
    filepath = os.path.join(UPLOAD_DIR, filename)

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
            "url": f"/{UPLOAD_DIR}/{filename}",
            "message": "Uploaded successfully",
        }
    )
