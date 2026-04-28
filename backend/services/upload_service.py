import os
import aiofiles
from backend.config import settings
from backend.utils.validators import validate_file_extension, sanitize_filename
from backend.utils.constants import MAX_FILE_SIZE_BYTES


class UploadService:
    @staticmethod
    def get_tenant_upload_dir(tenant_id: str) -> str:
        path = os.path.join(settings.UPLOAD_DIR, "tenants", tenant_id, "files")
        os.makedirs(path, exist_ok=True)
        return path

    @staticmethod
    def get_tenant_logo_dir(tenant_id: str) -> str:
        path = os.path.join(settings.UPLOAD_DIR, "tenants", tenant_id)
        os.makedirs(path, exist_ok=True)
        return path

    @staticmethod
    async def save_file(file, tenant_id: str) -> dict:
        if not validate_file_extension(file.filename):
            raise ValueError(f"Unsupported file type: {file.filename}")

        content = await file.read()
        if len(content) > MAX_FILE_SIZE_BYTES:
            raise ValueError(f"File too large. Max size: {settings.MAX_FILE_SIZE_MB}MB")

        safe_name = sanitize_filename(file.filename)
        upload_dir = UploadService.get_tenant_upload_dir(tenant_id)
        file_path = os.path.join(upload_dir, safe_name)

        # Prevent overwrite by adding suffix
        base, ext = os.path.splitext(file_path)
        counter = 1
        while os.path.exists(file_path):
            file_path = f"{base}_{counter}{ext}"
            counter += 1

        async with aiofiles.open(file_path, "wb") as f:
            await f.write(content)

        file_ext = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""

        return {
            "file_path": file_path,
            "file_name": os.path.basename(file_path),
            "file_type": file_ext,
            "file_size": len(content),
        }

    @staticmethod
    async def delete_file(file_path: str) -> bool:
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                return True
        except Exception:
            pass
        return False


upload_service = UploadService()
