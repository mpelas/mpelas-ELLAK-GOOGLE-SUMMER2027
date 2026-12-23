# Greek Machine-Readable Public Document Standard (DRAFT)

**Πρότυπο Μηχαναγνώσιμων Δημοσίων Εγγράφων Ελλάδας (ΠΜΔΕ)**

**Version:** 0.1 (Draft for ΕΛΛΑΚ / Google Summer of Code 2027)
**Date:** December 2026
**Status:** Proposal - Open for community review

---

## 1. Purpose

This standard defines the requirements for **machine-readable** public documents in Greece, complementing existing human-readable formats (PDF). It ensures that Greek public documents can be:
- Processed by computers (NLP, RAG, AI)
- Exchanged between government systems
- Validated automatically
- Integrated with EU standards

---

## 2. Background

### 2.1 The Problem

Greek public documents are primarily distributed as PDFs, which:
- Are human-readable but **not machine-readable**
- Often have broken text extraction (CMap defects)
- Cannot be easily queried or analyzed
- Create "bloatware" for AI systems

### 2.2 The Solution

Adopt **structured data standards** (XML/JSON) for document content, similar to:
- Germany's XÖV/XDOMEA
- France's schema.data.gouv.fr
- Netherlands' StUF
- Italy's AgID schemas
- EU's Akoma Ntoso

---

## 3. normative References

| Standard | Title | Usage |
|----------|-------|-------|
| **Akoma Ntoso** | Legal document XML | Legal documents (ΦΕΚ, laws) |
| **DCAT-AP** | Data catalog vocabulary | Metadata for open data |
| **JSON Schema** | JSON validation | API responses |
| **XML Schema (XSD)** | XML validation | Structured documents |
| **PDF/A-2u** | Archival PDF with Unicode | Human-readable format |
| **PDF/UA-1** | Accessible PDF | Accessibility |

---

## 4. Document Layers

Every public document SHOULD be provided in **multiple layers**:

```
┌─────────────────────────────────────────┐
│ Layer 4: AI-Ready                       │
│ - Clean text (cmap repaired)            │
│ - Chunked for RAG                       │
│ - Embeddings for search                 │
├─────────────────────────────────────────┤
│ Layer 3: Structured Content             │
│ - XML (Akoma Ntoso for legal docs)      │
│ - JSON (for APIs)                       │
│ - Full text, no boilerplate             │
├─────────────────────────────────────────┤
│ Layer 2: Metadata                       │
│ - DCAT-AP compatible                    │
│ - JSON-LD serialization                 │
│ - Organization, date, type, tags        │
├─────────────────────────────────────────┤
│ Layer 1: Presentation                   │
│ - PDF/A-2u + PDF/UA-1                   │
│ - Human-readable, printable             │
└─────────────────────────────────────────┘
```

---

## 5. Layer Specifications

### 5.1 Layer 1: Presentation (PDF)

**Required:** PDF/A-2u + PDF/UA-1

| Requirement | Specification |
|-------------|---------------|
| Archival | PDF/A-2b compliant |
| Unicode | PDF/A-2u compliant (ToUnicode CMap) |
| Accessibility | PDF/UA-1 compliant |
| Validation | veraPDF + PAC passed |

**Purpose:** Human reading, printing, legal validity

### 5.2 Layer 2: Metadata

**Required:** DCAT-AP compatible JSON-LD

```json
{
  "@context": "https://semiceu.github.io/DCAT-AP/releases/3.0.1/context.jsonld",
  "@type": "dcat:Dataset",
  "dct:title": "Απόφαση Υπουργείου...",
  "dct:identifier": "ADA: ...",
  "dct:issued": "2025-01-15",
  "dcat:distribution": {
    "@type": "dcat:Distribution",
    "dcat:format": "application/pdf",
    "dcat:downloadURL": "https://diavgeia.gov.gr/..."
  }
}
```

**Required fields:**
- Title (Greek)
- Identifier (ADA - Αριθμός Διαδικτυακής Ανάρτησης)
- Issuing organization
- Date
- Decision type
- Thematic categories
- Signing authority

### 5.3 Layer 3: Structured Content

#### 5.3.1 For Legal Documents (ΦΕΚ, Laws, Decrees)

**Required:** Akoma Ntoso XML (AKN-GR profile)

```xml
<?xml version="1.0" encoding="UTF-8"?>
<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0">
  <act name="ΦΕΚ">
    <meta>
      <identification source="#studio">
        <FRBRWork>
          <FRBRthis value="ΦΕΚ_751_2019"/>
          <FRBRalias value="Government Gazette 751/2019"/>
          <FRBRdate date="2019-03-05" name="Generation"/>
        </FRBRWork>
      </identification>
    </meta>
    <body>
      <article>
        <num>Άρθρο 1</num>
        <content>
          <p>Κείμενο του άρθρου...</p>
        </content>
      </article>
    </body>
  </act>
</akomaNtoso>
```

**Greek extensions needed:**
- Greek legal document types (ΦΕΚ, ΠΔ, ΥΑ, etc.)
- Greek citation formats
- Greek organization identifiers

#### 5.3.2 For Administrative Decisions (Diavgeia)

**Required:** JSON Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "ada": {"type": "string", "description": "Αριθμός Διαδικτυακής Ανάρτησης"},
    "protocolNumber": {"type": "string"},
    "subject": {"type": "string", "description": "Θέμα απόφασης"},
    "issueDate": {"type": "string", "format": "date"},
    "organizationId": {"type": "string"},
    "decisionTypeId": {"type": "string"},
    "fullText": {
      "type": "object",
      "properties": {
        "format": {"const": "greek-legaldocml"},
        "content": {"type": "string", "description": "XML content"}
      }
    }
  },
  "required": ["ada", "subject", "issueDate", "organizationId"]
}
```

### 5.4 Layer 4: AI-Ready

**Format:** Clean text with metadata

```json
{
  "document_id": "ADA:...",
  "pages": [
    {
      "page": 1,
      "text": "Cleaned Greek text...",
      "char_count": 1234,
      "greek_ratio": 0.98
    }
  ],
  "chunks": [
    {
      "chunk_id": "...",
      "page": 1,
      "text": "Chunk text...",
      "embedding": [0.1, 0.2, ...]
    }
  ]
}
```

**Processing requirements:**
- CMAP repair applied (U+2206 → U+0394)
- Boilerplate removed (conservative)
- Unicode NFC normalized
- Chunked (800 chars, 200 overlap)
- Embedded (multilingual MiniLM)

---

## 6. API Requirements

### 6.1 Diavgeia API Extension

Current Diavgeia API returns metadata. The standard requires:

**Endpoint:** `GET /decisions/{ada}/content`

**Response:**
```json
{
  "ada": "...",
  "formats": {
    "pdf": "https://...",
    "xml": "https://.../content.xml",
    "json": "https://.../content.json",
    "text": "https://.../content.txt"
  }
}
```

### 6.2 New Standard Endpoints

| Endpoint | Purpose | Format |
|----------|---------|--------|
| `/api/v2/decisions` | List decisions | JSON (DCAT-AP) |
| `/api/v2/decisions/{ada}` | Decision metadata | JSON |
| `/api/v2/decisions/{ada}/content` | Full content | XML/JSON |
| `/api/v2/decisions/{ada}/text` | Clean text | Plain text |
| `/api/v2/schemas` | Available schemas | JSON Schema list |
| `/api/v2/validate` | Validate submission | JSON result |

---

## 7. Validation Requirements

### 7.1 Submission Validation

All documents submitted to Greek repositories MUST pass:

| Check | Tool | Requirement |
|-------|------|-------------|
| PDF/A-2u | veraPDF | Pass |
| PDF/UA-1 | PAC | Pass |
| XML Schema | XSD validator | Pass (if XML provided) |
| JSON Schema | JSON Schema validator | Pass (if JSON provided) |
| Greek Unicode | Custom check | No U+2206 for U+0394 |
| Metadata | DCAT-AP validator | All required fields |

### 7.2 Validation Response

```json
{
  "valid": true,
  "checks": {
    "pdfa": {"passed": true, "tool": "veraPDF 1.26.0"},
    "pdfua": {"passed": true, "tool": "PAC 2024"},
    "xml_schema": {"passed": true, "schema": "akn-gr-1.0.xsd"},
    "json_schema": {"passed": true, "schema": "diavgeia-decision-1.0.json"},
    "greek_unicode": {"passed": true, "repairs": 0},
    "metadata": {"passed": true, "missing": []}
  }
}
```

---

## 8. Greek-Specific Extensions

### 8.1 Document Types

| Greek Type | English | Akoma Ntoso Mapping |
|------------|---------|---------------------|
| ΦΕΚ | Government Gazette | `akn:act` with `FRBRalias` |
| ΠΔ | Presidential Decree | `akn:act` |
| Νόμος | Law | `akn:act` |
| ΥΑ | Ministerial Decision | `akn:act` |
| Απόφαση | Decision | `akn:act` |

### 8.2 Organization Identifiers

Use existing Greek codes:
- **Φορέας:** Organisation code (from Diavgeia)
- **Μονάδα:** Unit code
- **Υπογράφων:** Signing authority code

### 8.3 Thematic Categories

Use Diavgeia thematic categories (θεματικές κατηγορίες):
- Extend with DCAT-AP themes
- Map to EU vocabularies where possible

---

## 9. Implementation Roadmap

| Phase | Timeline | Deliverable |
|-------|----------|-------------|
| **Phase 1** | Q1 2027 | Extend Diavgeia API with content endpoints |
| **Phase 2** | Q2 2027 | Define AKN-GR schema for legal documents |
| **Phase 3** | Q3 2027 | JSON Schema for decisions |
| **Phase 4** | Q4 2027 | Validation tools and portal |
| **Phase 5** | 2028 | Migrate existing repository |

---

## 10. Open Source Tools

Greece should provide:

1. **AKN-GR schema** (Akoma Ntoso Greek profile)
2. **JSON Schemas** for all document types
3. **Validation tools** (command-line and web)
4. **Conversion tools** (PDF → XML/JSON)
5. **RAG pipeline** (reference implementation)

Reference implementation: `04-Greek-Public-Documents-RAG`

---

## 11. Comparison with Other Countries

| Aspect | Germany | France | Netherlands | Italy | **Greece (proposed)** |
|--------|---------|--------|-------------|-------|----------------------|
| XML Standard | XÖV/XDOMEA | schema.data.gouv.fr | StUF | AgID schemas | **AKN-GR + JSON Schema** |
| Legal Docs | XJustiz | RGS | StUF-ZKN | ModI | **Akoma Ntoso** |
| Open Data | XRepository | data.gouv.fr | Forum Std | docs.italia.it | **data.gov.gr** |
| Validation | XSD | JSON Schema | XML | XSD | **XSD + JSON Schema** |
| API | REST | REST | SOAP/REST | REST | **REST + JSON** |
| Full Text | XML | XML+PDF | XML+PDF | XML+PDF | **XML+JSON+PDF** |

**Greece would be first in EU to mandate Akoma Ntoso for all legal documents.**

---

## 12. Compliance Checklist

For each document, verify:

### Metadata (Layer 2)
- [ ] DCAT-AP compatible JSON-LD
- [ ] All required fields present
- [ ] Greek language tags correct

### Content (Layer 3)
- [ ] XML (Akoma Ntoso) OR JSON provided
- [ ] Schema validation passed
- [ ] Full text included (not just metadata)

### Presentation (Layer 1)
- [ ] PDF/A-2u compliant
- [ ] PDF/UA-1 compliant
- [ ] Greek Unicode correct (no U+2206)

### AI-Ready (Layer 4)
- [ ] Clean text provided
- [ ] CMAP repairs applied
- [ ] Boilerplate removed
- [ ] Chunked for RAG

---

## 13. Rationale

### Why Machine-Readable Standards for Greece?

1. **EU Compliance:** DCAT-AP required for open data portals
2. **Transparency:** Diavgeia decisions must be queryable
3. **AI Readiness:** RAG systems need structured data
4. **Interoperability:** Exchange with other EU systems
5. **Efficiency:** Reduce PDF processing costs
6. **Accessibility:** Screen readers need structured content

### Why Akoma Ntoso for Legal Documents?

1. **EU Standard:** Used by European Parliament and Council
2. **OASIS Standard:** Internationally recognized
3. **Rich Structure:** Captures legal document semantics
4. **Tooling:** LEOS editor available
5. **Future-proof:** Active OASIS LegalDocML committee

---

## 14. Contact and Feedback

This is a **draft standard** open for community review.

**Submitted by:** mpelas
**For:** ΕΛΛΑΚ - Google Summer of Code 2027
**Repository:** mpelas/mpelas-ELLAK-GOOGLE-SUMMER2027

**Feedback welcome via:** GitHub Issues

---

*Πρότυπο Μηχαναγνώσιμων Δημοσίων Εγγράφων - Version 0.1 Draft*
