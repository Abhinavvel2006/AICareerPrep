import logging
from pathlib import Path

import pymupdf
from docx import Document

logger = logging.getLogger(__name__)


class ResumeParser:

    @staticmethod
    def extract_pdf(file_path: str) -> str:
        extracted_pages = []

        try:
            with pymupdf.open(file_path) as pdf:
                if len(pdf) == 0:
                    raise ValueError("The PDF contains no pages.")

                for page_number, page in enumerate(pdf, start=1):
                    text = page.get_text("text", sort=True).strip()

                    # OCR fallback for pages with little selectable text.
                    if len(text) < 50:
                        try:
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

                        except Exception:
                            logger.exception(
                                "OCR failed on PDF page %s: %s",
                                page_number,
                                file_path
                            )
                            if not text:
                                raise RuntimeError(
                                    f"OCR failed on page {page_number}. "
                                    "Check Tesseract installation and tessdata."
                                )

                    extracted_pages.append(text)

        except (ValueError, RuntimeError):
            raise
        except Exception as error:
            logger.exception("PDF extraction failed: %s", file_path)
            raise RuntimeError(
                f"Could not extract PDF text: {type(error).__name__}: {error}"
            ) from error

        result = "\n\n".join(extracted_pages).strip()

        if not result:
            raise ValueError("No readable text found in the PDF.")

        return result

    @staticmethod
    def extract_docx(file_path: str) -> str:
        try:
            document = Document(file_path)

            content = [
                paragraph.text.strip()
                for paragraph in document.paragraphs
                if paragraph.text.strip()
            ]

            # Include text inside tables.
            for table in document.tables:
                for row in table.rows:
                    cells = [
                        cell.text.strip()
                        for cell in row.cells
                        if cell.text.strip()
                    ]
                    if cells:
                        content.append(" | ".join(cells))

            result = "\n".join(content).strip()

            if not result:
                raise ValueError("No readable text found in the DOCX file.")

            return result

        except ValueError:
            raise
        except Exception as error:
            logger.exception("DOCX extraction failed: %s", file_path)
            raise RuntimeError(
                f"Could not extract DOCX text: {type(error).__name__}: {error}"
            ) from error

    @staticmethod
    def parse_resume(file_path: str) -> str:
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError("Resume file not found.")

        extension = path.suffix.lower()

        if extension == ".pdf":
            return ResumeParser.extract_pdf(str(path))

        if extension == ".docx":
            return ResumeParser.extract_docx(str(path))

        raise ValueError("Only PDF and DOCX files are supported.")


resume_parser = ResumeParser()
