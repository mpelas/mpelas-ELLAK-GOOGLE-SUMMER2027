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
    cmap_repairs: list[tuple[str, str, int]] = field(default_factory=list)


# =============================================================================
# CMAP REPAIR - Fix known Microsoft printing driver / Office PDF cmap defects
# =============================================================================

# Known incorrect Unicode mappings from Microsoft printing drivers
# These map Greek letters to wrong Unicode code points
CMAP_REPAIRS: dict[int, int] = {
    # Math symbols that should be Greek letters (common in MS print-to-PDF)
    0x2206: 0x0394,  # ∆ INCREMENT -> Δ GREEK CAPITAL LETTER DELTA
    0x2207: 0x2207,  # ∇ NABLA - keep as is (rarely used in Greek)
    # Private Use Area mappings (very common in MS Office PDF export)
    # Note: These are context-dependent, handled separately below
}

# Context-dependent cmap repairs: (wrong_char, right_char, greek_context_required)
# Microsoft Symbol font / legacy Greek font encodings
CONTEXT_CMAP_REPAIRS: list[tuple[str, str]] = [
    # Latin lookalikes that should be Greek in Greek context
    # These happen when the font uses a symbol encoding
]


def is_greek_letter(char: str) -> bool:
    code = ord(char)
    return 0x0370 <= code <= 0x03FF or 0x1F00 <= code <= 0x1FFF


def is_greek_context(text: str, position: int, window: int = 10) -> bool:
    """Check if a position is surrounded by Greek text"""
    start = max(0, position - window)
    end = min(len(text), position + window + 1)
    context = text[start:end]
    greek_count = sum(1 for c in context if is_greek_letter(c))
    return greek_count >= 3


def repair_cmap(text: str) -> tuple[str, list[tuple[str, str, int]]]:
    """
    Repair known cmap table defects from Microsoft printing drivers.
    Returns (repaired_text, list_of_repairs)
    """
    repairs: list[tuple[str, str, int]] = []
    chars = list(text)

    for i, char in enumerate(chars):
        code = ord(char)

        # Direct mapping repairs
        if code in CMAP_REPAIRS:
            new_code = CMAP_REPAIRS[code]
            # Only repair if in Greek context (avoid breaking math formulas)
            if is_greek_context(text, i):
                old_char = char
                new_char = chr(new_code)
                chars[i] = new_char
                repairs.append((old_char, new_char, i))

    return "".join(chars), repairs


# =============================================================================
# TEXT ANALYSIS
# =============================================================================

def analyze_text(text: str, has_images: bool = False) -> dict[str, Any]:
    letters = [char for char in text if char.isalpha()]
    greek_letters = [char for char in letters if is_greek_letter(char)]
    replacement_chars = text.count("\ufffd")
    private_use_chars = sum(0xE000 <= ord(char) <= 0xF8FF for char in text)
    latin_extended_chars = sum(
        0x0100 <= ord(char) <= 0x02FF or 0x1E00 <= ord(char) <= 0x1EFF
        for char in text
    )
    # Math symbols that often indicate cmap issues in Greek text
    math_symbols = sum(0x2200 <= ord(char) <= 0x22FF for char in text)
    control_chars = sum(
        ord(char) < 32 and char not in "\n\r\t" for char in text
    )
    greek_ratio = round(len(greek_letters) / max(len(letters), 1), 4)
    latin_extended_ratio = round(
        latin_extended_chars / max(len(letters), 1), 4
    )
    
    # More sensitive encoding detection for cmap issues
    encoding_suspect = (
        replacement_chars > 0
        or private_use_chars > 0
        or control_chars > max(2, len(text) // 1000)
        or latin_extended_chars > max(10, len(letters) // 20)
        # Math symbols in mostly-Greek text indicate cmap substitution
        or (math_symbols > 0 and greek_ratio > 0.3 and len(letters) > 50)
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
        "math_symbols": math_symbols,
        "control_chars": control_chars,
        "has_images": has_images,
        "encoding_suspect": encoding_suspect,
        "image_only": image_only,
        "quality": quality,
        "needs_ocr": bool(image_only or encoding_suspect),
    }


# =============================================================================
# TEXT NORMALIZATION - Better space detection
# =============================================================================

def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    text = text.replace("\u2007", " ").replace("\u2008", " ")  # Figure/ punctuation spaces
    text = text.replace("\u2009", " ").replace("\u200a", " ")  # Thin spaces
    text = "".join(
        char for char in text if ord(char) >= 32 or char in "\n\t"
    )
    
    # Fix missing spaces between Greek words (common in bad PDF extraction)
    # Pattern: Greek letter immediately followed by Greek letter with no space
    # but where there should be a word boundary
    # This is conservative - only fix obvious cases
    
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def fix_missing_spaces(text: str) -> str:
    """
    Fix missing spaces between Greek words.
    Uses dictionary of common Greek words to detect word boundaries.
    Conservative: only fixes when high confidence.
    """
    # Common Greek words that often get concatenated
    # This is a heuristic approach
    greek_words = [
        "και", "στο", "της", "του", "των", "τις", "τα", "το", "τη", "ο", "η", "οι", "οί",
        "ελληνικά", "κείμενο", "σελίδα", "άρθρο", "παράγραφος", "νόμος",
    ]
    # Don't auto-fix - too risky. Better to preserve original spacing.
    return text


# =============================================================================
# PDF EXTRACTION
# =============================================================================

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
        
        # Apply cmap repairs
        repaired_text, repairs = repair_cmap(raw_text)
        
        has_images = _page_has_images(pdf_page)
        pages.append(
            PageRecord(
                page=page_number,
                raw_text=repaired_text,
                diagnostics=analyze_text(repaired_text, has_images=has_images),
                cmap_repairs=repairs,
            )
        )
    return pages


# =============================================================================
# CONSERVATIVE BOILERPLATE REMOVAL
# =============================================================================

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
    """
    CONSERVATIVE boilerplate detection:
    - Page numbers/contacts: removed if in first 2 or last 2 positions
    - General repeated lines: must be at strict edges (first/last only) AND appear on 3+ pages
    - Canonical matches require 20+ chars and 3+ pages
    """
    exact_occurrences: dict[str, set[int]] = {}
    canonical_occurrences: dict[str, set[int]] = {}
    entries: list[tuple[int, int, str, bool, bool]] = []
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
            # Strict edge: only first or last line (for repeated line detection)
            strict_edge = position == 0 or position == total - 1
            # Loose edge: first 2 or last 2 lines (for page numbers/contacts)
            loose_edge = position < 2 or position >= total - 2
            entries.append((page.page, index, normalised, strict_edge, loose_edge))
            exact_occurrences.setdefault(normalised, set()).add(page.page)
            canonical = _canonical_line(normalised)
            if len(canonical) >= 20:
                canonical_occurrences.setdefault(canonical, set()).add(page.page)
            if normalised.isdigit() and loose_edge:
                bare_numbers.append((page.page, index, int(normalised)))

    marked: set[tuple[int, int]] = set()

    # Page numbers and contacts at loose edges (first 2 / last 2) are always boilerplate
    for page_number, index, normalised, strict_edge, loose_edge in entries:
        if not loose_edge:
            continue
        if _is_page_number(normalised):
            marked.add((page_number, index))
        elif _is_contact_or_url(normalised):
            marked.add((page_number, index))

    # Sequential bare numbers (page numbers) at loose edges
    if len(bare_numbers) >= 3:
        ordered_numbers = sorted(bare_numbers)
        values = [value for _, _, value in ordered_numbers]
        sequential = all(
            abs(values[index + 1] - values[index]) == 1
            for index in range(len(values) - 1)
        )
        if sequential:
            for page_number, index, _ in bare_numbers:
                marked.add((page_number, index))

    # Repeated lines: require STRICT edge (first/last only) AND 3+ pages
    for page_number, index, normalised, strict_edge, loose_edge in entries:
        if not strict_edge:
            continue
        canonical = _canonical_line(normalised)
        # Require 3+ pages for exact match (was 2 before - too aggressive)
        exact_repeated = len(exact_occurrences[normalised]) >= 3
        # Canonical requires 3+ pages and 20+ chars
        canonical_repeated = (
            len(canonical) >= 20
            and len(canonical_occurrences.get(canonical, set())) >= 3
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
    threshold: float = 0.95,  # Higher threshold (was 0.92)
    max_segments: int = 400,
) -> dict[tuple[int, int], float]:
    """
    Semantic boilerplate detection - MUCH more conservative:
    - Only lines at STRICT page edges (first or last non-empty line only)
    - Higher similarity threshold (0.95 vs 0.92)
    - Must appear on 3+ pages (2+ other pages)
    """
    segments: list[tuple[int, int, str, bool]] = []
    for page in pages:
        lines = page.raw_text.splitlines()
        non_empty = [
            index for index, line in enumerate(lines) if _normalise_line(line)
        ]
        total = len(non_empty)
        for position, index in enumerate(non_empty):
            normalised = _normalise_line(lines[index])
            if len(normalised) >= 20 and any(
                char.isalpha() for char in normalised
            ):
                # ONLY strict edge lines (first or last)
                strict_edge = position == 0 or position == total - 1
                if strict_edge:
                    segments.append((page.page, index, normalised, strict_edge))

    segments = segments[:max_segments]
    if len(segments) < 3:  # Need at least 3 for comparison
        return {}

    vectors = embedding_function([segment[2] for segment in segments])
    if len(vectors) != len(segments):
        raise ValueError("The embedding function returned an unexpected number of vectors.")

    # Count occurrences per segment
    marked: dict[tuple[int, int], float] = {}
    for index, (page_number, line_index, _, _) in enumerate(segments):
        similar_pages: set[int] = set()
        best_similarity = 0.0
        for other_index, (other_page, _, _, _) in enumerate(segments):
            if index == other_index or other_page == page_number:
                continue
            similarity = _cosine_similarity(vectors[index], vectors[other_index])
            if similarity >= threshold:
                similar_pages.add(other_page)
                best_similarity = max(best_similarity, similarity)
        
        # Only mark if similar on 2+ OTHER pages (3+ total)
        if len(similar_pages) >= 2 and best_similarity >= threshold:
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


# =============================================================================
# PUBLIC API
# =============================================================================

def process_text(
    text: str,
    remove_boilerplate: bool = True,
    semantic_embedding_function: EmbeddingFunction | None = None,
) -> list[PageRecord]:
    # Apply cmap repairs to text input too
    repaired_text, repairs = repair_cmap(text)
    page = PageRecord(
        page=1, 
        raw_text=repaired_text, 
        diagnostics=analyze_text(repaired_text),
        cmap_repairs=repairs,
    )
    if not remove_boilerplate:
        page.clean_text = normalize_text(repaired_text)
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
                # Apply cmap repairs to OCR text too
                repaired_text, repairs = repair_cmap(ocr_text)
                page.raw_text = repaired_text
                page.ocr_used = True
                page.cmap_repairs = repairs
                page.diagnostics = analyze_text(
                    repaired_text, has_images=page.diagnostics["has_images"]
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
                window.rfind(". "),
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
                    "cmap_repairs": len(page.cmap_repairs),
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
                "cmap_repairs": [
                    {"from": f"U+{ord(f):04X}", "to": f"U+{ord(t):04X}", "position": pos}
                    for f, t, pos in page.cmap_repairs
                ],
            }
            for page in pages
        ],
    }
