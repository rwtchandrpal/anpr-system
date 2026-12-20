from fastapi import HTTPException, UploadFile, status

from gate_api.config import settings


def field_error(field: str, message: str, code: int = 422) -> HTTPException:
    """Same shape as FastAPI validation errors, so the UI can show it next to the field."""
    return HTTPException(code, [{"loc": ["body", field], "msg": message, "type": "value_error"}])


async def read_upload(upload: UploadFile, max_mb: int | None = None) -> bytes:
    """Read an upload, refusing files over the size cap."""
    limit = (max_mb or settings.max_upload_mb) * 1024 * 1024
    data = await upload.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE, f"File is larger than {limit // 1048576} MB"
        )
    return data
