# Google Summer of Code 2027 - ΕΛΛΑΚ Submission

**Project:** Greek Public Documents RAG with Machine-Readable Standards
**Proposer:** mpelas
**Organization:** ΕΛΛΑΚ (Greek Free/Open Source Software Society)
**Repository:** mpelas/mpelas-ELLAK-GOOGLE-SUMMER2027

---

## Project Summary

A portable, open-source system for processing Greek public sector documents - repairing broken Unicode mappings (CMap defects) and converting PDFs to machine-readable structured data (JSON/XML), aligned with European standards.

## Problem Statement

Greek public documents (ΦΕΚ, Diavgeia decisions) suffer from:
- **40%** have broken ToUnicode CMaps → gibberish text extraction
- Content trapped in PDFs → not machine-readable
- No unified schema for full document content
- RAG and AI applications cannot process these documents
- Limited API access (Diavgeia returns metadata only)

Meanwhile, EU leaders have adopted machine-readable standards:
- **Germany:** XÖV/XDOMEA (XML)
- **France:** schema.data.gouv.fr (JSON Schema)
- **Netherlands:** StUF (XML)
- **Italy:** AgID schemas (XML/JSON)
- **EU:** Akoma Ntoso (XML for legal documents)

## Proposed Solution

### 1. CMAP Repair Engine
- Rule-based repair of known defects (U+2206 → U+0394)
- Context-aware to avoid math formula corruption
- 100% success on tested ΦΕΚ documents

### 2. Conservative Document Cleaning
- Boilerplate removal without collateral damage
- Semantic detection with high threshold (0.95)
- Preserves valid legal references

### 3. Structured Data Output
- JSON output for administrative decisions
- XML-ready (Akoma Ntoso compatible)
- DCAT-AP compatible metadata
- Clean text for RAG

### 4. Portable Architecture
- Runs on locked-down enterprise laptops
- No admin rights, no open ports
- WatchGuard EDR compatible
- USB-stick capable

### 5. OCR Integration
- ONNX Greek OCR (PP-OCRv5 model)
- Tesseract fallback
- 150 DPI for older hardware

## Technical Stack

| Component | Technology |
|-----------|------------|
| PDF Processing | pypdf, pymupdf |
| OCR | ONNX Runtime, RapidOCR, Tesseract |
| Vector DB | ChromaDB |
| Embeddings | FastEmbed (multilingual MiniLM) |
| GUI | Tkinter |
| Runtime | Embedded Python 3.14 |
| Output | JSON, XML-ready, clean text |

## Deliverables

### Code
- `document_pipeline_v2.py` - Core processing pipeline
- `tkinter_app_v2.py` - Desktop application
- `ocr_fallback_v2.py`, `onnx_ocr_v2.py` - OCR backends
- `rag_store.py` - Vector database layer
- `Run_Portable_v2.bat` - Portable launcher

### Documentation
- `docs/EUROPEAN_STANDARDS_COMPARISON.md` - EU machine-readable standards research
- `docs/GREEK_STANDARD_DRAFT.md` - Greek national standard proposal
- `docs/TECHNICAL_PAPER_CMAP_REPAIR.md` - Technical paper

### Standards Contribution
**Proposal for Greek national machine-readable standard:**
- **Legal documents:** Akoma Ntoso (AKN-GR profile)
- **Administrative decisions:** JSON Schema
- **Metadata:** DCAT-AP compatible
- **Presentation:** PDF/A-2u + PDF/UA-1

**Greece would be first in EU to mandate Akoma Ntoso for all legal documents.**

## Impact

1. **Transparency:** Make Diavgeia decisions machine-readable and queryable
2. **AI readiness:** Enable RAG applications over government data
3. **EU alignment:** Adopt proven European standards (Akoma Ntoso, DCAT-AP)
4. **Standards leadership:** Greece sets EU best practice
5. **Open source:** Fully portable, no vendor lock-in
6. **Accessibility:** Structured data enables screen readers

## Timeline (GSoC 2027)

| Phase | Duration | Deliverable |
|-------|----------|-------------|
| Community Bonding | 2 weeks | Repository setup, schema discussion |
| Phase 1 | 4 weeks | CMAP repair engine + cleaning |
| Phase 2 | 4 weeks | Structured output (JSON/XML) |
| Phase 3 | 4 weeks | AKN-GR schema definition |
| Final | 2 weeks | Documentation + submission |

## Why ΕΛΛΑΚ?

- Greece needs open-source solutions for public documents
- ΕΛΛΑΚ promotes digital transparency and open standards
- Aligns with EU accessibility and interoperability directives
- Supports national standardization efforts
- Akoma Ntoso adoption would position Greece as EU leader

## Contact

- GitHub: mpelas
- Repository: mpelas/mpelas-ELLAK-GOOGLE-SUMMER2027
- Project directory: `04-Greek-Public-Documents-RAG`

---

*Submitted for Google Summer of Code 2027*
