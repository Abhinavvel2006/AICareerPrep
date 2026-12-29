import pymupdf

from docx import Document
from pathlib import Path

class JobParser:

    @staticmethod
    def extract_pdf(file_path: str) -> str:
        extracted_pages = []

        with pymupdf.open(file_path) as pdf:
            for page in pdf:
                text = page.get_text(
                    "text",
                    sort=True
                ).strip()

                # OCR fallback for scanned job descriptions
                if len(text) < 50:
                    text_page = page.get_textpage_ocr(
                        language="eng",
                        dpi=300,
                        full=True
                    )

                    ocr_text = page.get_text(
                        "text",
                        textpage=text_page,
                        sort=True
                    ).strip()

                    if len(ocr_text) > len(text):
                        text = ocr_text

                extracted_pages.append(text)

        return "\n\n".join(extracted_pages).strip()

    @staticmethod
    def extract_docx(file_path: str) -> str:
        document = Document(file_path)

        paragraphs = [
            paragraph.text
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        ]

        return "\n".join(paragraphs).strip()

    @staticmethod
    def parse_job(file_path: str) -> str:
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError("Job description file not found")

        extension = path.suffix.lower()

        if extension == ".pdf":
            return JobParser.extract_pdf(file_path)

        elif extension == ".docx":
            return JobParser.extract_docx(file_path)

        else:
            raise ValueError(
                "Only PDF and DOCX files are supported"
            )


job_parser = JobParser()
