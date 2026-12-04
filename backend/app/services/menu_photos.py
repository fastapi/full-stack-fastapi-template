"""Store a menu image on the uploads volume."""

from pathlib import Path
from uuid import UUID, uuid4

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings

MAX_BYTES = 5 * 1024 * 1024
_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}
_GALLERY_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}
_PNG = b"\x89PNG\r\n\x1a\n"
_JPEG = b"\xff\xd8\xff"
_IMAGE_ERROR = "La imagen debe ser PNG, JPG o WEBP."
_GALLERY_ERROR = "La imagen debe ser JPG o PNG."


def _matches_signature(extension: str, payload: bytes) -> bool:
    if extension == ".png":
        return payload.startswith(_PNG)
    if extension == ".webp":
        return (
            len(payload) >= 12
            and payload.startswith(b"RIFF")
            and payload[8:12] == b"WEBP"
        )
    return payload.startswith(_JPEG)


def uploads_root() -> Path:
    path = Path(settings.UPLOADS_DIR)
    path.mkdir(parents=True, exist_ok=True)
    return path


async def _read_typed(
    upload: UploadFile, types: dict[str, str], error: str
) -> tuple[str, bytes]:
    extension = Path(upload.filename or "").suffix.lower()
    content_type = (upload.content_type or "").split(";", 1)[0].strip().lower()
    expected = types.get(extension)
    if expected is None or content_type != expected:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=error,
        )
    payload = await upload.read(MAX_BYTES + 1)
    if len(payload) > MAX_BYTES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="La imagen no puede pesar más de 5 MB.",
        )
    if not _matches_signature(extension, payload):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=error,
        )
    return extension, payload


async def read_image(upload: UploadFile) -> tuple[str, bytes]:
    return await _read_typed(upload, _TYPES, _IMAGE_ERROR)


async def read_gallery_image(upload: UploadFile) -> tuple[str, bytes]:
    return await _read_typed(upload, _GALLERY_TYPES, _GALLERY_ERROR)


async def save_menu_photo(tenant_id: UUID, upload: UploadFile) -> str:
    extension, payload = await read_image(upload)
    folder = uploads_root() / "menu" / str(tenant_id)
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid4()}{extension}"
    (folder / name).write_bytes(payload)
    return f"/uploads/menu/{tenant_id}/{name}"


async def save_gallery_photo(
    tenant_id: UUID, upload: UploadFile, *, folder_name: str = "gallery"
) -> str:
    extension, payload = await read_gallery_image(upload)
    parts = [part for part in folder_name.replace("\\", "/").split("/") if part]
    folder = uploads_root()
    for part in parts:
        folder = folder / part
    folder = folder / str(tenant_id)
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid4()}{extension}"
    (folder / name).write_bytes(payload)
    relative = "/".join([*parts, str(tenant_id), name])
    return f"/uploads/{relative}"


def delete_upload(url: str | None) -> None:
    if not url or not url.startswith("/uploads/"):
        return
    path = uploads_root() / url.removeprefix("/uploads/")
    if path.is_file():
        path.unlink()


async def save_tenant_logo(tenant_id: UUID, upload: UploadFile) -> str:
    extension, payload = await read_image(upload)
    folder = uploads_root() / "logos"
    folder.mkdir(parents=True, exist_ok=True)
    for previous in folder.glob(f"{tenant_id}.*"):
        previous.unlink()
    (folder / f"{tenant_id}{extension}").write_bytes(payload)
    return f"/uploads/logos/{tenant_id}{extension}"
