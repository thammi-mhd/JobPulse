from pathlib import Path

import fitz
from docx import Document


class ResumeParser:
    def parse(self, path: Path) -> str:
        if path.suffix.lower() == ".pdf":
            text_parts = []
            with fitz.open(path) as document:
                for page in document:
                    text_parts.append(page.get_text())
            return "\n".join(text_parts)
        if path.suffix.lower() == ".docx":
            document = Document(path)
            parts = [paragraph.text for paragraph in document.paragraphs]
            for table in document.tables:
                for row in table.rows:
                    parts.append(" ".join(cell.text for cell in row.cells))
            return "\n".join(parts)
        raise ValueError("Unsupported resume format")