# Greek Public Documents RAG - Portable Edition v2

## What's New in v2

### 1. CMAP Table Repair (Microsoft Printing Driver Fix)
Automatically detects and fixes known cmap defects from Microsoft print-to-PDF and Office PDF export:
- **U+2206 (∆ INCREMENT) → U+0394 (Δ GREEK CAPITAL DELTA)** when in Greek context
- Prevents false positives in math formulas
- Tracks all repairs for audit/export

**Example**: ΕΦΗΜΕΡΙ∆Α (with U+2206) → ΕΦΗΜΕΡΙΔΑ (with U+0394)

### 2. Conservative Boilerplate Removal
Much safer than v1 - no collateral damage:
- **Page numbers/contacts**: Removed from first 2 or last 2 lines
- **General repeated lines**: Must be at strict edges (first/last ONLY) AND appear on 3+ pages
- **Semantic removal**: Requires 0.95+ similarity (was 0.92) AND strict edges AND 3+ pages

### 3. Better Space Normalization
Handles Unicode spaces correctly:
- U+00A0 (non-breaking space) → regular space
- U+2007 (figure space) → regular space  
- U+2009 (thin space) → regular space
- U+200A (hair space) → regular space

### 4. Optimized OCR for Older Laptops
- Default DPI reduced from 200 to **150** (faster, still accurate)
- Tesseract config: `--psm 6 --oem 1` for faster uniform block detection
- Portable tesseract lookup in app directory

### 5. Portable Architecture
- No pip install required at runtime
- Uses embedded Python runtime
- All paths relative (USB stick friendly)
- No registry changes, no admin rights needed

## Files

| File | Description |
|------|-------------|
| `document_pipeline_v2.py` | Enhanced pipeline with cmap repair |
| `ocr_fallback_v2.py` | Optimized OCR (150 DPI default) |
| `onnx_ocr_v2.py` | ONNX OCR with configurable DPI |
| `tkinter_app_v2.py` | GUI with CMAP repairs tab |
| `Portable_RAG.bat` | Portable launcher |

## Usage

### Option 1: Using existing python-embed (from PORTABLEeRAG parent)
```bat
REM Copy python-embed folder to this directory, then:
Portable_RAG.bat
```

### Option 2: Manual launch
```bat
set PYTHONPATH=portable_lib;.
python-embed\python.exe tkinter_app_v2.py
```

## Testing

Run the test suite:
```bash
python-embed\python.exe test_v2_units.py
python-embed\python.exe test_compat.py
```

## CMAP Repair Reference

| Wrong Code | Correct Code | Character | Context |
|------------|--------------|-----------|---------|
| U+2206 | U+0394 | ∆ → Δ | Greek text only |

More repairs can be added to `CMAP_REPAIRS` dict in `document_pipeline_v2.py`.

## Comparison: ΕΚΚΖΣ 2019 vs 2025

| Metric | 2019 (broken) | 2025 (clean) |
|--------|---------------|--------------|
| Producer | Acrobat Distiller 7.0 | PDFium |
| CMAP issues | 100 repairs needed | 0 repairs needed |
| U+2206 occurrences | Yes | No |
| Greek ratio (after repair) | 97-99% | 97-99% |

## For ΕΛΛΑΚ / Google Summer of Code

This portable edition demonstrates:
1. **Standards compliance**: PDF/A-2u recommendation for source documents
2. **Robustness**: Handles real-world Greek government PDF defects
3. **Portability**: Works on locked-down enterprise laptops (no admin)
4. **Privacy**: 100% local processing, no cloud dependencies
5. **Research basis**: Implements Antoniou et al. (arXiv:2512.05647) boilerplate detection
