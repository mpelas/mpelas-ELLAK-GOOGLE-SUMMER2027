from __future__ import annotations

import json
import os
import re

import streamlit as st

from document_pipeline import (
    build_index_chunks,
    document_to_dict,
    process_pdf_bytes,
    process_text,
)
from ocr_fallback import OcrUnavailableError
from rag_store import RagStore

st.set_page_config(page_title="Greek public documents RAG")

st.session_state.setdefault("pages", [])
st.session_state.setdefault("document_name", "")


@st.cache_resource
def get_store() -> RagStore:
    db_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chroma_db")
    return RagStore(db_dir=db_dir)


st.title("Greek public documents RAG")
st.caption(
    "Local PDF ingestion, Greek text diagnostics, boilerplate review, and retrieval."
)
st.text(
    "Recommended source standard: PDF/A-2b for archival, PDF/A-2u for Unicode text mapping, and PDF/UA with tags for accessibility. Native extraction is used first; OCR is reserved for flagged pages."
)

st.header("1. Ingest a document")
uploaded_file = st.file_uploader(
    "Upload a PDF or text file",
    type=["pdf", "txt"],
    key="document_upload",
)
remove_boilerplate = st.checkbox(
    "Remove repeated boilerplate",
    value=True,
    key="remove_boilerplate",
)
semantic_boilerplate = st.checkbox(
    "Also flag semantically repeated lines (may download an embedding model)",
    value=False,
    key="semantic_boilerplate",
)
use_ocr = st.checkbox(
    "Use OCR for pages flagged for OCR",
    value=False,
    key="use_ocr",
)
ocr_backend = st.selectbox(
    "OCR engine",
    options=["tesseract", "onnx", "auto"],
    index=0,
    format_func=lambda value: {
        "tesseract": "Tesseract (CPU)",
        "onnx": "ONNX Greek (DirectML, then CPU/Tesseract)",
        "auto": "Auto (ONNX, then Tesseract)",
    }[value],
    key="ocr_backend",
    help="ONNX uses the local Greek RapidOCR model. DirectML requires an Intel GPU with DirectX 12; otherwise CPU ONNX or Tesseract is used.",
)

if st.button("Process document", type="primary", key="process_document"):
    if uploaded_file is None:
        st.error("Upload a PDF or text file first.")
    else:
        embedding_function = None
        if semantic_boilerplate:
            try:
                embedding_function = get_store().get_embedding_function()
            except Exception as exc:
                st.warning(
                    f"Semantic detection is unavailable: {exc}. Deterministic rules will still run."
                )

        data = uploaded_file.getvalue()
        document_name = uploaded_file.name
        ocr_error: str | None = None
        try:
            with st.spinner("Extracting and cleaning the document..."):
                if document_name.lower().endswith(".pdf"):
                    try:
                        pages = process_pdf_bytes(
                            data,
                            remove_boilerplate=remove_boilerplate,
                            ocr_enabled=use_ocr,
                            ocr_backend=ocr_backend,
                            semantic_embedding_function=embedding_function,
                        )
                    except OcrUnavailableError as exc:
                        ocr_error = str(exc)
                        pages = process_pdf_bytes(
                            data,
                            remove_boilerplate=remove_boilerplate,
                            ocr_enabled=False,
                            semantic_embedding_function=embedding_function,
                        )
                else:
                    text = data.decode("utf-8", errors="replace")
                    pages = process_text(
                        text,
                        remove_boilerplate=remove_boilerplate,
                        semantic_embedding_function=embedding_function,
                    )

            st.session_state["pages"] = pages
            st.session_state["document_name"] = document_name
            st.success(f"Processed {len(pages)} page(s) from {document_name}.")
            if ocr_error:
                st.warning(f"OCR was skipped: {ocr_error}")
        except Exception as exc:
            st.error(f"Could not process the document: {exc}")

pages = st.session_state.get("pages", [])
if pages:
    st.header("2. Review the extraction")
    page_number = st.number_input(
        "Page to review",
        min_value=1,
        max_value=len(pages),
        value=1,
        step=1,
        key="page_number",
    )
    page = pages[int(page_number) - 1]
    st.subheader(f"Page {page.page}")
    st.caption(
        f"Quality: {page.diagnostics.get('quality', 'unknown')} | "
        f"Greek letters: {page.diagnostics.get('greek_letters', 0)} | "
        f"OCR used: {page.ocr_used}"
    )
    st.text("Diagnostics")
    st.code(
        json.dumps(page.diagnostics, ensure_ascii=False, indent=2),
        language="json",
    )
    if page.boilerplate_removed:
        st.text("Removed boilerplate lines")
        st.code("\n".join(page.boilerplate_removed))
    if page.cleaning_warning:
        st.warning(page.cleaning_warning)
    st.text("Cleaned text")
    st.code(page.clean_text)
    st.text("Raw extracted text")
    st.code(page.raw_text)

    document_name = st.session_state.get("document_name", "document")
    payload = document_to_dict(document_name, pages)
    safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", document_name)
    st.download_button(
        "Download raw and cleaned JSON",
        data=json.dumps(payload, ensure_ascii=False, indent=2),
        file_name=f"{safe_name}.cleaned.json",
        mime="application/json",
        key="download_json",
    )

st.header("3. Index and search")
if st.button("Index cleaned text", key="index_document"):
    if not pages:
        st.error("Process a document first.")
    else:
        try:
            with st.spinner("Indexing cleaned text..."):
                store = get_store()
                chunks = build_index_chunks(pages)
                count = store.index_chunks(
                    chunks, source=st.session_state.get("document_name", "document")
                )
                stats = store.stats()
            st.success(
                f"Indexed {count} chunks. Embedding backend: {stats['embedding_backend']}."
            )
        except Exception as exc:
            st.error(f"Could not index the document: {exc}")

with st.form("search_form"):
    query = st.text_input(
        "Question in Greek or English",
        key="query",
        required=True,
    )
    result_count = st.number_input(
        "Number of results",
        min_value=1,
        max_value=10,
        value=5,
        step=1,
        key="result_count",
    )
    submitted = st.form_submit_button("Search", type="primary")

if submitted:
    if not query.strip():
        st.error("Enter a question first.")
    else:
        try:
            store = get_store()
            stats = store.stats()
            if stats["total_chunks"] == 0:
                st.warning("Index a document before searching.")
            else:
                with st.spinner("Searching the indexed documents..."):
                    results = store.query(query, k=int(result_count))
                if not results:
                    st.info("No relevant passages were found.")
                for result in results:
                    st.subheader(
                        f"{result['filename']} - page {result['page']}"
                    )
                    st.caption(
                        f"Similarity: {result['similarity_pct']}% | "
                        f"OCR used: {result['is_ocr']}"
                    )
                    st.text(result["text"])
        except Exception as exc:
            st.error(f"Search failed: {exc}")

st.caption(
    "Files are processed locally. For a port-free desktop version, use run_tkinter.bat; OCR backends and multilingual embeddings are optional."
)
