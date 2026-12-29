import pymupdf
from pathlib import Path

# Update this path if your PDF is stored elsewhere
PDF_PATH = Path(
    r"D:\Abhinav\AI\AIML\AICareerPrep\backend\app\pdf\MyResume.pdf"
)


def test_ocr():
    print("=" * 60)
    print("AI CAREERPREP - PDF OCR TEST")
    print("=" * 60)

    if not PDF_PATH.exists():
        print(f"ERROR: PDF not found: {PDF_PATH}")
        return

    try:
        with pymupdf.open(PDF_PATH) as pdf:
            print(f"\nTotal pages: {len(pdf)}")

            all_text = []

            for page_number, page in enumerate(pdf, start=1):
                print(f"\nProcessing page {page_number}...")

                # Step 1: Normal text extraction
                text = page.get_text(
                    "text",
                    sort=True
                ).strip()

                print(f"Normal extraction: {len(text)} characters")

                # Step 2: OCR fallback for scanned or poorly extracted pages
                if len(text) < 50:
                    print("Running OCR...")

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

                    # Use OCR if it provides more readable content
                    if len(ocr_text) > len(text):
                        text = ocr_text

                print(f"Final extraction: {len(text)} characters")

                if text:
                    print(f"\n--- PAGE {page_number} CONTENT ---")
                    print(text)
                else:
                    print("WARNING: No readable text found.")

                all_text.append(text)

            final_text = "\n\n".join(all_text).strip()

            print("\n" + "=" * 60)
            print("OCR TEST SUMMARY")
            print("=" * 60)
            print(f"Pages processed: {len(pdf)}")
            print(f"Total characters: {len(final_text)}")

            if final_text:
                print("STATUS: SUCCESS")
            else:
                print("STATUS: FAILED - No text extracted")

    except Exception as error:
        print("\nOCR ERROR:", str(error))


if __name__ == "__main__":
    test_ocr()
