import pytest
from fastapi import HTTPException, UploadFile

from app.services.resume_service import ResumeService


@pytest.mark.asyncio
async def test_resume_rejects_disallowed_extension():
    upload = UploadFile(filename="resume.exe", file=__import__("io").BytesIO(b"MZ"))
    with pytest.raises(HTTPException) as exc:
        await ResumeService.validate_upload(upload)
    assert exc.value.status_code == 400


@pytest.mark.asyncio
async def test_resume_rejects_invalid_pdf():
    upload = UploadFile(filename="resume.pdf", file=__import__("io").BytesIO(b"not a pdf"))
    with pytest.raises(HTTPException) as exc:
        await ResumeService.validate_upload(upload)
    assert exc.value.status_code == 400
