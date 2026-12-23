# Documentation

This directory contains research, standards drafts, and technical papers for the Greek Public Documents RAG project.

## Documents

| Document | Description |
|----------|-------------|
| [EUROPEAN_STANDARDS_COMPARISON.md](EUROPEAN_STANDARDS_COMPARISON.md) | Comparison of machine-readable standards (XML/JSON) in Germany, France, Netherlands, Italy, EU |
| [GREEK_STANDARD_DRAFT.md](GREEK_STANDARD_DRAFT.md) | Proposed Greek national standard for machine-readable public documents |
| [TECHNICAL_PAPER_CMAP_REPAIR.md](TECHNICAL_PAPER_CMAP_REPAIR.md) | Technical paper on CMAP repair and document processing for GSoC 2027 |
| [GSOC_SUBMISSION.md](GSOC_SUBMISSION.md) | GSoC 2027 submission summary |

## For ΕΛΛΑΚ / Google Summer of Code 2027

These documents form the submission package for the Greek FOSS community (ΕΛΛΑΚ) Google Summer of Code project:

1. **Research**: European machine-readable standards comparison (XÖV, StUF, AgID, Akoma Ntoso)
2. **Standard**: Draft Greek standard (Akoma Ntoso + JSON Schema + DCAT-AP)
3. **Paper**: Technical implementation of CMAP repair and structured output
4. **Submission**: GSoC project proposal

## Key Findings

### European Machine-Readable Standards

| Country | Standard | Format |
|---------|----------|--------|
| Germany | XÖV/XDOMEA | XML Schemas |
| France | schema.data.gouv.fr | JSON Schema, XSD |
| Netherlands | StUF | XML Schemas |
| Italy | AgID ModI | XML, JSON |
| EU | Akoma Ntoso | XML (legal documents) |
| EU | DCAT-AP | RDF, JSON-LD (metadata) |

### Greek Gap

- Diavgeia API returns metadata only (JSON/XML)
- Full content trapped in PDFs with broken CMaps
- No unified schema for document content
- No validation of submissions

### Greek Proposal

**Layered standard:**
- Layer 1: PDF/A-2u + PDF/UA-1 (presentation)
- Layer 2: DCAT-AP metadata
- Layer 3: Akoma Ntoso XML / JSON Schema (content)
- Layer 4: Clean text for RAG

**Greece would be first in EU to mandate Akoma Ntoso for legal documents.**
