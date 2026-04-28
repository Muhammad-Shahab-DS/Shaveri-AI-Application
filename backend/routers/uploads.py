from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from backend.services.upload_service import upload_service
from backend.dependencies import get_current_tenant
from backend.utils.helpers import success_response

router = APIRouter(prefix="/api/uploads", tags=["Uploads"])


@router.post("/logo")
async def upload_logo(file: UploadFile = File(...),
                      current_user: dict = Depends(get_current_tenant)):
    if file.content_type not in ("image/png", "image/jpeg", "image/webp"):
        raise HTTPException(status_code=400, detail="Only PNG, JPEG, or WebP images allowed")

    content = await file.read()
    if len(content) > 2 * 1024 * 1024:  # 2MB
        raise HTTPException(status_code=400, detail="Logo must be under 2MB")

    import os
    import aiofiles
    logo_dir = upload_service.get_tenant_logo_dir(current_user["sub"])
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else "png"
    logo_path = os.path.join(logo_dir, f"logo.{ext}")

    async with aiofiles.open(logo_path, "wb") as f:
        await f.write(content)

    from backend.database import get_database
    from bson import ObjectId
    db = get_database()
    logo_url = f"/uploads/tenants/{current_user['sub']}/logo.{ext}"
    await db.tenants.update_one(
        {"_id": ObjectId(current_user["sub"])},
        {"$set": {"logo_url": logo_url}},
    )

    return success_response(data={"logo_url": logo_url}, message="Logo uploaded")
