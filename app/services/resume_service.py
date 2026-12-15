import io
import os
import re
import stat
import uuid
import zipfile
from pathlib import Path

import fitz
from fastapi import HTTPException, UploadFile, status

from app.core.config import settings


class ResumeService:
    MAX_FILES = 500
    MAX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024
    MAX_COMPRESSION_RATIO = 100

    @staticmethod
    def _safe_filename(filename: str) -> str:
        filename = Path(filename).name
        filename = re.sub(r"[^A-Za-z0-9._-]", "_", filename)
        return filename[:255] or "resume"

    @classmethod
    def _validate_pdf(cls, content: bytes) -> None:
        if not content.startswith(b"%PDF-"):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid PDF file")
        if re.search(rb"/(?:JavaScript|JS|Launch|EmbeddedFile)\b", content, re.I):
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                "PDF contains potentially executable or embedded content",
            )
        try:
            document = fitz.open(stream=content, filetype="pdf")
            if document.is_encrypted:
                raise HTTPException(status.HTTP_400_BAD_REQUEST, "Encrypted PDFs are not supported")
            if document.page_count > 100:
                raise HTTPException(status.HTTP_400_BAD_REQUEST, "PDF exceeds 100 pages")
        except fitz.FileDataError as exc:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or corrupted PDF") from exc

    @classmethod
    def _validate_docx(cls, content: bytes) -> None:
        if not content.startswith(b"PK"):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid DOCX file")
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                names = archive.namelist()
                if "[Content_Types].xml" not in names:
                    raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid DOCX file")
                if not any(name.startswith("word/") for name in names):
                    raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid DOCX file")
                if any(name.endswith("vbaProject.bin") for name in names):
                    raise HTTPException(
                        status.HTTP_400_BAD_REQUEST,
                        "DOCX macros are not allowed",
                    )
                if len(names) > cls.MAX_FILES:
                    raise HTTPException(status.HTTP_400_BAD_REQUEST, "DOCX contains too many entries")
                total_size = 0
                for entry in archive.infolist():
                    if entry.is_dir():
                        continue
                    if entry.file_size > cls.MAX_UNCOMPRESSED_BYTES:
                        raise HTTPException(status.HTTP_400_BAD_REQUEST, "DOCX entry is too large")
                    if entry.compress_size == 0:
                        continue
                    if entry.file_size / entry.compress_size > cls.MAX_COMPRESSION_RATIO:
                        raise HTTPException(
                            status.HTTP_400_BAD_REQUEST,
                            "DOCX has suspicious compression",
                        )
                    total_size += entry.file_size
                if total_size > cls.MAX_UNCOMPRESSED_BYTES:
                    raise HTTPException(status.HTTP_400_BAD_REQUEST, "DOCX expands too large")
        except zipfile.BadZipFile as exc:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or corrupted DOCX") from exc

    @classmethod
    async def validate_upload(cls, upload: UploadFile) -> tuple[bytes, str, str]:
        filename = cls._safe_filename(upload.filename or "resume")
        suffix = Path(filename).suffix.lower()
        if suffix not in {".pdf", ".docx"}:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                "Only PDF and DOCX resume files are allowed",
            )

        content = await upload.read(settings.MAX_RESUME_BYTES + 1)
        if not content:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Resume file is empty")
        if len(content) > settings.MAX_RESUME_BYTES:
            raise HTTPException(
                status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                "Resume file exceeds 10 MB",
            )

        if suffix == ".pdf":
            cls._validate_pdf(content)
            content_type = "application/pdf"
        else:
            cls._validate_docx(content)
            content_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        return content, filename, content_type

    @staticmethod
    def storage_directory() -> Path:
        directory = Path(settings.RESUME_STORAGE_DIR).resolve()
        directory.mkdir(parents=True, exist_ok=True)
        if directory.is_symlink():
            raise RuntimeError("Resume storage directory cannot be a symlink")
        return directory

    @classmethod
    def store(cls, content: bytes, extension: str) -> tuple[str, Path]:
        directory = cls.storage_directory()
        stored_filename = f"{uuid.uuid4().hex}{extension}"
        destination = (directory / stored_filename).resolve()
        if destination.parent != directory:
            raise RuntimeError("Invalid resume storage path")
        descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, stat.S_IRUSR | stat.S_IWUSR)
        try:
            with os.fdopen(descriptor, "wb") as resume_file:
                resume_file.write(content)
                resume_file.flush()
                os.fsync(resume_file.fileno())
        except Exception:
            destination.unlink(missing_ok=True)
            raise
        return stored_filename, destination