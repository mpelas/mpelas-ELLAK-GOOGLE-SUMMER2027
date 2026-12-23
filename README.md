# Greek public documents RAG

A local prototype built from the existing eRAG and Packt Chapter 2 pipeline. It processes Greek public-sector PDFs without sending files to a cloud service by default. Streamlit is intended for deployment; the Tkinter version is intended for locked-down local laptops.

## v2 - Portable Edition (December 2026)

**New in v2:**
- CMAP repair for Microsoft printing driver defects (U+2206 → U+0394)
- Conservative boilerplate removal (no collateral damage)
- Portable launcher for locked-down laptops
- ONNX OCR with 150 DPI for older hardware
- Full documentation in `docs/`

**Quick start:**
```bat
Run_Portable_v2.bat
```

**Documentation:**
- [European Standards Comparison](docs/EUROPEAN_STANDARDS_COMPARISON.md)
- [Greek Standard Draft](docs/GREEK_STANDARD_DRAFT.md)
- [Technical Paper](docs/TECHNICAL_PAPER_CMAP_REPAIR.md)
- [GSoC Submission](docs/GSOC_SUBMISSION.md)

---

## Original README

## What it does

- Extracts PDF text with `pypdf` and records page-level diagnostics.
- Detects empty pages, image-only pages, replacement characters, private-use glyphs, and other encoding warning signs.
- Normalizes Unicode without attempting unsafe font-specific CMap repairs.
- Removes repeated headers, footers, page numbers, and contact lines conservatively.
- Optionally flags semantically repeated lines using Chroma embeddings, following the embedding-based part of Antoniou et al. (arXiv:2512.05647).
- Supports Tesseract OCR and a local Greek ONNX OCR backend with DirectML, CPU ONNX, and Tesseract fallback.
- Chunks cleaned text with an 800-character target and 200-character overlap.
- Indexes and queries chunks with ChromaDB.
- Exports raw text, cleaned text, removed boilerplate, and diagnostics as JSON.

## Recommended document standard

The source-side target should be:

- PDF/A-2b for archival preservation.
- PDF/A-2u when valid Unicode mapping is required for reliable text extraction.
- PDF/UA with proper tags for accessibility.

PDF/A-B alone does not guarantee correct text extraction. Fonts must be embedded and `/ToUnicode` mappings must be correct; tagged structure is needed for reliable reading order. Validate source files with veraPDF and PAC rather than relying only on downstream cleanup.

The EU accessibility framework (Directive (EU) 2016/2102 and EN 301 549) makes PDF/UA (ISO 14289) relevant for public-sector documents. Greece should adopt the same source-side standard instead of depending only on OCR or downstream repair.

## Run Streamlit

Use the Python 3.13 environment that already contains Streamlit, `pypdf`, and ChromaDB:

```bash
cd "C:/DATA/MIKE/AUTOMATION/APIFY/mpelas-ELLAK-GOOGLE-SUMMER2027/04-Greek-Public-Documents-RAG"
python -m streamlit run streamlit_app.py
```

The OCR engine selector offers Tesseract, ONNX Greek, and automatic fallback. Do not use the Streamlit server on a restricted work laptop; use the Tkinter launcher below instead.

## Local Tkinter app for a work laptop

The Tkinter app opens local files, reviews extraction, exports JSON, indexes text, and searches without opening a listening port. It does not require administrator rights.

Run the setup once:

```bat
setup_local.bat
```

Then start the app:

```bat
run_tkinter.bat
```

The setup creates `.venv-gpu`, installs the local dependencies, and downloads the Greek OCR model and Tesseract language data into the ignored `.ocr` directory. Equivalent manual commands are:

```bat
py -3 -m venv .venv-gpu
.venv-gpu\Scripts\python.exe -m pip install -r requirements-local.txt
.venv-gpu\Scripts\python.exe -m pip install --no-deps -r requirements-ocr.txt
.venv-gpu\Scripts\python.exe download_ocr_models.py
.venv-gpu\Scripts\python.exe tkinter_app.py
```

`onnxruntime-directml` replaces the CPU `onnxruntime` package, so the OCR requirements must be installed with `--no-deps`. DirectML needs a DirectX 12 capable GPU; otherwise the backend uses CPU ONNX and then Tesseract. Tesseract itself is not needed when ONNX works. If Tesseract fallback is required on a restricted laptop, point `TESSERACT_CMD` to a per-user executable such as the one bundled with PDF24.

## OCR

OCR is optional and is only attempted for pages flagged by diagnostics. Tesseract uses PyMuPDF for page rendering and `pytesseract` for recognition; `pdf2image` and Poppler are not required. The app looks for `tesseract` on `PATH` and then checks common installation folders, including the per-user Tesseract-OCR folder and PDF24's bundled executable. You can override detection with `TESSERACT_CMD`. Greek and English traineddata files are loaded from `.ocr/tessdata` when present.

The ONNX backend uses RapidOCR's bundled mobile text detector with the Greek PP-OCRv5 recognition model and dictionary from `monkt/paddleocr-onnx`. This combination was smoke-tested on a garbled Greek public-document sample with DirectML. Model files are not committed; run `download_ocr_models.py` to fetch them. Review the model source and license before redistributing them.

## Embeddings

The default backend tries multilingual FastEmbed embeddings and falls back to Chroma's ONNX MiniLM model. Set `ERAG_EMBEDDING_BACKEND=multilingual` to require the multilingual model, or `ERAG_EMBEDDING_BACKEND=onnx` to force the fallback. The first use of a new model may require a download.

## Tests

```bash
python -m pytest
```

The tests cover Greek diagnostics, broken encoding, boilerplate removal, chunking, metadata preservation, OCR backend selection, and the initial Streamlit screen.

## Next research step

The Antoniou paper uses document embeddings, k-means clustering, and LLM classification/segmentation for boilerplate extraction. This prototype implements deterministic cleaning and semantic line candidates. The next phase should add corpus-level clustering, optional Ollama segmentation, and the paper's cross-content reconstruction and boilerplate-extraction-rate evaluation.
