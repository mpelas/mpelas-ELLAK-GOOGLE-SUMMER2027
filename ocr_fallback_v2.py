from __future__ import annotations

import os
import shutil
from pathlib import Path


class OcrUnavailableError(RuntimeError):
    pass


def _tesseract_command() -> str:
    configured = os.getenv("TESSERACT_CMD")
    if configured:
        return configured

    executable = shutil.which("tesseract")
    if executable:
        return executable

    # Look for portable tesseract in the app directory first
    app_dir = Path(__file__).resolve().parent
    portable_candidates = [
        app_dir / ".ocr" / "tesseract" / "tesseract.exe",
        app_dir.parent.parent.parent / "python-embed" / "tesseract.exe",
    ]
    for candidate in portable_candidates:
        if candidate.is_file():
            return str(candidate)
    
    candidates = [
        Path.home() / "AppData/Local/Tesseract-OCR/tesseract.exe",
        Path("C:/Program Files/Tesseract-OCR/tesseract.exe"),
        Path("C:/Program Files/PDF24/tesseract/tesseract.exe"),
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return "tesseract"


def _tesseract_pdf_bytes(data: bytes, dpi: int = 150) -> list[str]:
    """
    Tesseract OCR with configurable DPI.
    Lower DPI (150 vs 200) = faster on older laptops, still good quality.
    """
    try:
        import pymupdf  # type: ignore[import-not-found]
        import pytesseract  # type: ignore[import-not-found]
        from PIL import Image
    except ImportError as exc:
        raise OcrUnavailableError(
            "OCR requires pymupdf, pytesseract, and Pillow."
        ) from exc

    tessdata_dir = Path(__file__).resolve().parent / ".ocr" / "tessdata"
    if tessdata_dir.is_dir():
        os.environ["TESSDATA_PREFIX"] = str(tessdata_dir)
    pytesseract.pytesseract.tesseract_cmd = _tesseract_command()

    try:
        document = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise OcrUnavailableError(f"Could not open PDF for OCR: {exc}") from exc

    texts: list[str] = []
    try:
        for page in document:
            # Lower DPI for speed on older laptops
            pixmap = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csRGB)
            image = Image.frombytes(
                "RGB", (pixmap.width, pixmap.height), pixmap.samples
            )
            # Use --psm 6 for uniform block of text (faster than default)
            texts.append(
                pytesseract.image_to_string(
                    image, 
                    lang="ell+eng",
                    config="--psm 6 --oem 1"
                )
            )
    except pytesseract.TesseractNotFoundError as exc:
        raise OcrUnavailableError(
            "Tesseract executable was not found. Install Tesseract OCR or set TESSERACT_CMD."
        ) from exc
    except Exception as exc:
        raise OcrUnavailableError(f"Tesseract OCR failed: {exc}") from exc
    finally:
        document.close()

    return texts


def ocr_pdf_bytes(data: bytes, backend: str = "tesseract", dpi: int = 150) -> list[str]:
    """
    OCR with configurable backend and DPI.
    dpi=150 is a good balance for older laptops (was 200).
    """
    if backend not in {"auto", "onnx", "tesseract"}:
        raise ValueError(f"Unknown OCR backend: {backend}")

    errors: list[str] = []
    if backend in {"auto", "onnx"}:
        try:
            from onnx_ocr import onnx_ocr_pdf_bytes

            return onnx_ocr_pdf_bytes(data, prefer_gpu=True, dpi=dpi)
        except Exception as exc:
            errors.append(f"ONNX OCR unavailable or failed: {exc}")

    try:
        return _tesseract_pdf_bytes(data, dpi=dpi)
    except Exception as exc:
        errors.append(str(exc))
        raise OcrUnavailableError("; ".join(errors)) from exc
