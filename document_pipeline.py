from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from io import BytesIO
from typing import Any, Callable

EmbeddingFunction = Callable[[list[str]], list[list[float]]]


@dataclass
class PageRecord:
    page: int
    raw_text: str
    diagnostics: dict[str, Any]
    clean_text: str = ""
    boilerplate_removed: list[str] = field(default_factory=list)
    cleaning_warning: str | None = None
    ocr_used: bool = False


def is_greek_letter(char: str) -> bool:
    code = ord(char)
    return 0x0370 <= code <= 0x03FF or 0x1F00 <= code <= 0x1FFF


def analyze_text(text: str, has_images: bool = False) -> dict[str, Any]:
    letters = [char for char in text if char.isalpha()]
    greek_letters = [char for char in letters if is_greek_letter(char)]
    replacement_chars = text.count("\ufffd")
    private_use_chars = sum(0xE000 <= ord(char) <= 0xF8FF for char in text)
    latin_extended_chars = sum(
        0x0100 <= ord(char) <= 0x02FF or 0x1E00 <= ord(char) <= 0x1EFF
        for char in text
    )
    control_chars = sum(
        ord(char) < 32 and char not in "\n\r\t" for char in text
    )
    greek_ratio = round(len(greek_letters) / max(len(letters), 1), 4)
    latin_extended_ratio = round(
        latin_extended_chars / max(len(letters), 1), 4
    )
    encoding_suspect = (
        replacement_chars > 0
        or private_use_chars > 0
        or control_chars > max(2, len(text) // 1000)
        or latin_extended_chars > max(10, len(letters) // 20)
    )
    image_only = has_images and len(letters) < 5
    empty = not text.strip() or not letters

    if image_only:
        quality = "image_only"
    elif empty:
        quality = "empty"
    elif encoding_suspect:
        quality = "suspect"
    else:
        quality = "ok"

    return {
        "characters": len(text),
        "letters": len(letters),
        "greek_letters": len(greek_letters),
        "greek_ratio": greek_ratio,
        "latin_extended_chars": latin_extended_chars,
        "latin_extended_ratio": latin_extended_ratio,
        "replacement_chars": replacement_chars,
        "private_use_chars": private_use_chars,
        "control_chars": control_chars,
        "has_images": has_images,
        "encoding_suspect": encoding_suspect,
        "image_only": image_only,
        "quality": quality,
        "needs_ocr": bool(image_only or encoding_suspect),
    }


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    text = "".join(
        char for char in text if ord(char) >= 32 or char in "\n\t"
    )
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _page_has_images(page: Any) -> bool:
    try:
        resources = page.get("/Resources") or {}
        xobjects = resources.get("/XObject") or {}
        for reference in xobjects.values():
            obj = reference.get_object()
            if obj.get("/Subtype") == "/Image":
                return True
    except Exception:
        return False
    return False


def extract_pdf_bytes(data: bytes) -> list[PageRecord]:
    from pypdf import PdfReader

    reader = PdfReader(BytesIO(data))
    pages: list[PageRecord] = []
    for page_number, pdf_page in enumerate(reader.pages, start=1):
        raw_text = pdf_page.extract_text() or ""
        has_images = _page_has_images(pdf_page)
        pages.append(
            PageRecord(
                page=page_number,
                raw_text=raw_text,
                diagnostics=analyze_text(raw_text, has_images=has_images),
            )
        )
    return pages


def _normalise_line(line: str) -> str:
    return re.sub(r"\s+", " ", line).strip()


def _is_page_number(line: str) -> bool:
    folded = line.casefold()
    patterns = [
        r"^(?:σελίδα|σελιδα|page)\s*\d+(?:\s+(?:από|απο|of)\s*\d+)?$",
        r"^\d{1,4}\s+(?:από|απο|of)\s+\d{1,4}$",
        r"^\d{1,4}$",
    ]
    return any(re.fullmatch(pattern, folded) for pattern in patterns)


def _is_contact_or_url(line: str) -> bool:
    return bool(
        re.search(r"https?://|www\.|[\w.+-]+@[\w.-]+\.\w+", line, re.IGNORECASE)
    )


def _canonical_line(line: str) -> str:
    return re.sub(r"[\d\W_]+", "", line.casefold())


def find_boilerplate_lines(pages: list[PageRecord]) -> set[tuple[int, int]]:
    exact_occurrences: dict[str, set[int]] = {}
    canonical_occurrences: dict[str, set[int]] = {}
    entries: list[tuple[int, int, str, bool]] = []
    bare_numbers: list[tuple[int, int, int]] = []

    for page in pages:
        lines = page.raw_text.splitlines()
        non_empty = [
            index for index, line in enumerate(lines) if _normalise_line(line)
        ]
        total = len(non_empty)
        for position, index in enumerate(non_empty):
            normalised = _normalise_line(lines[index])
            if len(normalised) < 4:
                continue
            if not any(char.isalpha() for char in normalised) and not normalised.isdigit():
                continue
            edge = position < 2 or position >= total - 2
            entries.append((page.page, index, normalised, edge))
            exact_occurrences.setdefault(normalised, set()).add(page.page)
            canonical = _canonical_line(normalised)
            if len(canonical) >= 20:
                canonical_occurrences.setdefault(canonical, set()).add(page.page)
            if normalised.isdigit() and edge:
                bare_numbers.append((page.page, index, int(normalised)))

    marked: set[tuple[int, int]] = set()

    for page_number, index, normalised, edge in entries:
        if not edge:
            continue
        if _is_page_number(normalised) and not normalised.isdigit():
            marked.add((page_number, index))
        elif _is_contact_or_url(normalised):
            marked.add((page_number, index))

    if len(bare_numbers) >= 2:
        ordered_numbers = sorted(bare_numbers)
        values = [value for _, _, value in ordered_numbers]
        sequential = all(
            abs(values[index + 1] - values[index]) == 1
            for index in range(len(values) - 1)
        )
        if sequential:
            for page_number, index, _ in bare_numbers:
                marked.add((page_number, index))

    for page_number, index, normalised, edge in entries:
        if not edge:
            continue
        canonical = _canonical_line(normalised)
        exact_repeated = len(exact_occurrences[normalised]) >= 2
        canonical_repeated = (
            len(canonical) >= 20
            and len(canonical_occurrences.get(canonical, set())) >= 2
        )
        if exact_repeated or canonical_repeated:
            marked.add((page_number, index))

    return marked


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = sum(value * value for value in left) ** 0.5
    right_norm = sum(value * value for value in right) ** 0.5
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


def semantic_boilerplate_lines(
    pages: list[PageRecord],
    embedding_function: EmbeddingFunction,
    threshold: float = 0.92,
    max_segments: int = 400,
) -> dict[tuple[int, int], float]:
    segments: list[tuple[int, int, str]] = []
    for page in pages:
        for index, line in enumerate(page.raw_text.splitlines()):
            normalised = _normalise_line(line)
            if len(normalised) >= 20 and any(
                char.isalpha() for char in normalised
            ):
                segments.append((page.page, index, normalised))

    segments = segments[:max_segments]
    if len(segments) < 2:
        return {}

    vectors = embedding_function([segment[2] for segment in segments])
    if len(vectors) != len(segments):
        raise ValueError("The embedding function returned an unexpected number of vectors.")

    marked: dict[tuple[int, int], float] = {}
    for index, (page_number, line_index, _) in enumerate(segments):
        best_similarity = 0.0
        for other_index, (other_page, _, _) in enumerate(segments):
            if index == other_index or other_page == page_number:
                continue
            similarity = _cosine_similarity(vectors[index], vectors[other_index])
            best_similarity = max(best_similarity, similarity)
        if best_similarity >= threshold:
            marked[(page_number, line_index)] = round(best_similarity, 4)

    return marked


def clean_pages(
    pages: list[PageRecord],
    semantic_embedding_function: EmbeddingFunction | None = None,
) -> list[PageRecord]:
    eligible_pages = [
        page for page in pages if not page.diagnostics.get("needs_ocr", False)
    ]
    marked = find_boilerplate_lines(eligible_pages)
    if semantic_embedding_function is not None:
        marked.update(
            semantic_boilerplate_lines(eligible_pages, semantic_embedding_function)
        )

    for page in pages:
        if page.diagnostics.get("needs_ocr", False):
            page.clean_text = normalize_text(page.raw_text)
            page.boilerplate_removed = []
            page.cleaning_warning = (
                "Encoding or image-only content was flagged; deterministic boilerplate removal was skipped pending OCR or review."
            )
            continue

        lines = page.raw_text.splitlines()
        kept_lines: list[str] = []
        removed_lines: list[str] = []
        for index, line in enumerate(lines):
            if (page.page, index) in marked:
                removed_lines.append(line)
            else:
                kept_lines.append(line)

        cleaned = normalize_text("\n".join(kept_lines))
        if not cleaned and normalize_text(page.raw_text):
            cleaned = normalize_text(page.raw_text)
            page.cleaning_warning = (
                "Boilerplate removal would empty the page; raw text was retained."
            )
        page.clean_text = cleaned
        page.boilerplate_removed = removed_lines

    return pages


def process_text(
    text: str,
    remove_boilerplate: bool = True,
    semantic_embedding_function: EmbeddingFunction | None = None,
) -> list[PageRecord]:
    page = PageRecord(page=1, raw_text=text, diagnostics=analyze_text(text))
    if not remove_boilerplate:
        page.clean_text = normalize_text(text)
        return [page]
    return clean_pages([page], semantic_embedding_function)


def process_pdf_bytes(
    data: bytes,
    remove_boilerplate: bool = True,
    ocr_enabled: bool = False,
    semantic_embedding_function: EmbeddingFunction | None = None,
    ocr_backend: str = "tesseract",
) -> list[PageRecord]:
    pages = extract_pdf_bytes(data)

    if ocr_enabled and any(page.diagnostics["needs_ocr"] for page in pages):
        from ocr_fallback import ocr_pdf_bytes

        ocr_texts = ocr_pdf_bytes(data, backend=ocr_backend)
        if len(ocr_texts) != len(pages):
            raise RuntimeError("OCR returned a different number of pages than the PDF.")
        for page, ocr_text in zip(pages, ocr_texts):
            if page.diagnostics["needs_ocr"]:
                page.raw_text = ocr_text
                page.ocr_used = True
                page.diagnostics = analyze_text(
                    ocr_text, has_images=page.diagnostics["has_images"]
                )
                page.diagnostics["ocr_used"] = True
                page.diagnostics["ocr_backend"] = ocr_backend

    if not remove_boilerplate:
        for page in pages:
            page.clean_text = normalize_text(page.raw_text)
        return pages
    return clean_pages(pages, semantic_embedding_function)


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 200) -> list[str]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be non-negative and smaller than chunk_size.")

    text = normalize_text(text)
    if not text:
        return []

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            window = text[start:end]
            break_points = [
                window.rfind("\n\n"),
                window.rfind(". "),
                window.rfind("! "),
                window.rfind("? "),
            ]
            break_point = max(break_points)
            if break_point > chunk_size // 2:
                end = start + break_point + 2

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(start + 1, end - overlap)

    return chunks


def build_index_chunks(
    pages: list[PageRecord], chunk_size: int = 800, overlap: int = 200
) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    for page in pages:
        text = page.clean_text or page.raw_text
        for chunk_number, chunk in enumerate(
            chunk_text(text, chunk_size=chunk_size, overlap=overlap), start=1
        ):
            chunks.append(
                {
                    "text": chunk,
                    "page": page.page,
                    "chunk": chunk_number,
                    "is_ocr": page.ocr_used,
                    "quality": page.diagnostics.get("quality", "unknown"),
                }
            )
    return chunks


def document_to_dict(document_name: str, pages: list[PageRecord]) -> dict[str, Any]:
    return {
        "document": document_name,
        "pages": [
            {
                "page": page.page,
                "raw_text": page.raw_text,
                "clean_text": page.clean_text,
                "boilerplate_removed": page.boilerplate_removed,
                "diagnostics": page.diagnostics,
                "ocr_used": page.ocr_used,
                "cleaning_warning": page.cleaning_warning,
            }
            for page in pages
        ],
    }
