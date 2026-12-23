# Machine-Readable Government Document Standards: A European Comparison

**Prepared for:** ΕΛΛΑΚ (Hellenic FOSS Society) - Google Summer of Code 2027
**Project:** Greek Public Documents RAG
**Date:** December 2026

---

## Executive Summary

Since 2015-2016, leading EU countries have moved beyond human-readable PDF documents toward **machine-readable structured data standards** (XML schemas, JSON) for their national public document repositories. This document compares these standards in Germany, France, Netherlands, and Italy, and proposes a framework for Greece.

The goal: Transform Greek public documents from "PDF bloatware" into structured, queryable, AI-ready data.

---

## 1. Germany: XÖV Framework

### Overview
Germany's **XÖV** (XML für die öffentliche Verwaltung - XML for Public Administration) is a comprehensive framework for machine-readable government document exchange, maintained by **KoSIT** (Koordinierungsstelle für IT-Standards).

### Key Standards

| Standard | Purpose | Format |
|----------|---------|--------|
| **XDOMEA** | Document/record exchange between DMS, case management, archives | XML Schemas |
| **XJustiz** | Electronic legal communication (judiciary) | XML Schemas |
| **XRepository** | Central repository for all XÖV standards | Web portal |

### XDOMEA Details
- **Version:** 2.1, 3.0
- **Scope:** Document management, records management, case processing
- **Structure:** Modular XML schemas for:
  - Document metadata
  - File plans
  - Case records
  - Submission packages
- **Mapping:** XDOMEA → XJustiz for legal communication

### XJustiz Details
- **Purpose:** Electronic legal communication between authorities and judiciary
- **Based on:** XDOMEA with legal-specific extensions
- **Used for:** Court filings, legal document transmission

### Key Characteristics
- **Mandatory** for federal and state administration
- **Open standard** (published in XRepository)
- **Semantic rich:** Includes classification schemes, metadata ontologies
- **Validated:** XSD schemas with strict validation

---

## 2. France: RGS, RGI, and Open Data Schemas

### Overview
France uses a combination of security frameworks and open data schemas for machine-readable government documents.

### Key Standards

| Standard | Purpose | Format |
|----------|---------|--------|
| **RGS** (Référentiel Général de Sécurité) | Security framework for data exchange | Policy/guidelines |
| **RGI v2** (Référentiel Général d'Interopérabilité) | Interoperability guidelines | Recommendations (ODF, open standards) |
| **schema.data.gouv.fr** | Open data schemas repository | JSON Schema, XSD |

### schema.data.gouv.fr
- **Repository:** Official French open data schema repository
- **Formats:** JSON Schema, XML (XSD)
- **Examples:** Public procurement data, administrative documents
- **Validation:** Schemas are validated and versioned

### RGI v2 Recommendations
- Recommends **ODF** (OpenDocument Format) for documents
- Promotes **open standards** for data exchange
- Encourages **JSON Schema** for API data

### Key Characteristics
- **Security-first:** RGS mandates security for all exchanges
- **Open data focus:** schema.data.gouv.fr for public data
- **API-friendly:** JSON Schema for modern APIs

---

## 3. Netherlands: StUF Standard

### Overview
The Netherlands uses **StUF** (Standaard Uitwisselingsformaat - Standard Exchange Format) for XML-based data exchange between government organizations, particularly municipalities.

### Key Standards

| Standard | Purpose | Format |
|----------|---------|--------|
| **StUF** | Universal messaging standard | XML Schemas |
| **StUF-BG** | Base registrations (persons, addresses) | XML |
| **StUF-ZKN** | Case and document exchange (municipalities) | XML |
| **StUF-ZTC** | Case type catalog | XML |

### StUF Details
- **Maintained by:** VNG Realisatie (Association of Netherlands Municipalities)
- **Based on:** Internet standards (SOAP, XML)
- **Used for:** Municipal system integration
- **Status:** Feature development frozen, maintenance only

### StUF-ZKN (Zaak- en Documentservices)
- **Purpose:** Exchange cases and documents between municipal systems
- **Structure:** XML messages with case metadata and document references
- **GitHub:** vng-realisatie.github.io/StUF-onderlaag/

### Key Characteristics
- **Municipal focus:** Primarily for local government
- **Legacy support:** Integrates older systems
- **Open standard:** Published by Forum Standaardisatie

---

## 4. Italy: AgID Standards

### Overview
Italy's **AgID** (Agenzia per l'Italia Digitale) defines standards for XML and JSON to ensure interoperability across government systems.

### Key Standards

| Standard | Purpose | Format |
|----------|---------|--------|
| **ModI** (Modello di Interoperabilità) | Interoperability framework | Policy + technical guidelines |
| **XML Schemas** | PA module data exchange | XSD |
| **JSON** | API data exchange | JSON, JSON-LD |
| **Open Data Guidelines** | Open data formats | CSV, JSON, RDF |

### AgID Key Points
- **Mandated** unified XML schemas for public administration modules (2018)
- **JSON** for API interoperability and security
- **JSON-LD** for semantic interoperability
- **Open Data:** CSV, JSON, RDF formats specified

### Modelli di Interoperabilità
- **PAD** (Piattaforme di approvvigionamento digitale)
- **API security:** JWT, XML Signature
- **Data formats:** XML, JSON with validation

### Key Characteristics
- **Centralized:** AgID drives standardization
- **API-first:** Modern API architecture
- **Open data:** Strong open data format requirements

---

## 5. European Union Standards

### Akoma Ntoso (AKN4EU)

**Purpose:** Machine-readable legal and legislative documents

| Aspect | Details |
|--------|---------|
| **Standard** | OASIS Akoma Ntoso v2.0 |
| **EU Implementation** | AKN4EU (Akoma Ntoso for EU) |
| **Used by** | European Parliament, Council |
| **Format** | XML with legal document vocabulary |
| **Tools** | LEOS editor |

**Key Features:**
- Common XML vocabulary for legal documents
- Document interchange and metadata support
- Ontology-based structure
- From draft to publication workflow

### DCAT-AP (Data Catalog Application Profile)

**Purpose:** Standardize description of public sector datasets

| Aspect | Details |
|--------|---------|
| **Standard** | W3C DCAT + EU application profile |
| **Current Version** | DCAT-AP 3.0.1 |
| **Formats** | RDF/XML, JSON-LD |
| **Maintained by** | European Commission |

**Key Features:**
- JSON-LD context for JSON serialization
- Semantic interoperability
- Used across EU data portals

---

## 6. Comparison Matrix

| Country | Primary Standard | Format | Scope | Mandate |
|---------|-----------------|--------|-------|---------|
| **Germany** | XÖV (XDOMEA, XJustiz) | XML Schemas | Federal + State | Mandatory |
| **France** | RGS + schema.data.gouv.fr | JSON Schema, XSD | National + Open Data | RGS mandatory |
| **Netherlands** | StUF / StUF-ZKN | XML Schemas | Municipalities | Open standard |
| **Italy** | AgID ModI | XML, JSON | National PA | Mandated 2018 |
| **EU** | Akoma Ntoso (AKN4EU) | XML | EU Institutions | Required |
| **EU** | DCAT-AP | RDF, JSON-LD | Data Portals | Recommended |

---

## 7. Common Patterns

### 7.1 Format Preferences

| Format | Adoption | Use Case |
|--------|----------|----------|
| **XML Schemas (XSD)** | Germany, Netherlands, Italy | Document exchange, legacy systems |
| **JSON Schema** | France, Italy | Modern APIs, open data |
| **JSON-LD** | EU (DCAT-AP), Italy | Semantic web, linked data |
| **RDF** | EU (DCAT-AP) | Semantic interoperability |

### 7.2 Governance Models

| Model | Countries | Description |
|-------|-----------|-------------|
| **Central Authority** | Germany (KoSIT), Italy (AgID) | Single body maintains standards |
| **Distributed** | France (multiple bodies) | Different bodies for different domains |
| **Municipal** | Netherlands (VNG) | Local government led |
| **EU Level** | Publications Office | EU institutions drive standards |

### 7.3 Key Success Factors

1. **Open standards:** All published, no licensing fees
2. **Validation:** XSD/JSON Schema validation enforced
3. **Versioning:** Clear version management
4. **Repositories:** Centralized schema repositories
5. **Tooling:** Editors, validators, converters provided

---

## 8. The Greek Gap

### Current State

Greece has:
- **Diavgeia API:** JSON/XML for decision metadata (limited)
- **e-GIF:** e-Government Interoperability Framework (exists but underutilized)
- **PDF documents:** Majority of content is PDF (human-readable only)

### Problems

1. **No unified schema:** Different agencies use different formats
2. **PDF-only content:** Legal text trapped in PDFs
3. **Broken CMaps:** Text extraction fails (our research)
4. **No validation:** No schema validation for submitted documents
5. **Limited APIs:** Diavgeia API covers metadata, not full text

### Comparison with EU Leaders

| Aspect | Greece | Germany | France | Netherlands | Italy |
|--------|--------|---------|--------|-------------|-------|
| XML Schemas | e-GIF (limited) | XÖV (comprehensive) | schema.data.gouv.fr | StUF | AgID schemas |
| JSON APIs | Diavgeia (metadata only) | REST APIs | data.gouv.fr | API catalog | API platform |
| Validation | None | XSD validation | Schema validation | XML validation | XSD validation |
| Full-text access | PDF only | XML documents | XML + PDF | XML + PDF | XML + PDF |
| Open source tools | Limited | XRepository tools | schema.data.gouv.fr | StUF tools | AgID tools |

---

## 9. Recommendations for Greece

### 9.1 Adopt a Multi-Layer Standard

```
┌─────────────────────────────────────┐
│   Layer 4: AI/RAG Ready             │
│   (Clean text, embeddings, chunks)  │
├─────────────────────────────────────┤
│   Layer 3: Structured Content       │
│   (XML/JSON with full text)         │
├─────────────────────────────────────┤
│   Layer 2: Metadata                 │
│   (DCAT-AP compatible)              │
├─────────────────────────────────────┤
│   Layer 1: Presentation             │
│   (PDF/A-2u + PDF/UA for humans)    │
└─────────────────────────────────────┘
```

### 9.2 Proposed Greek Standards

| Layer | Standard | Rationale |
|-------|----------|-----------|
| **Metadata** | DCAT-AP compatible | EU interoperability |
| **Content** | Greek LegalDocML (based on Akoma Ntoso) | Machine-readable legal text |
| **API** | JSON Schema + OpenAPI | Modern API architecture |
| **Presentation** | PDF/A-2u + PDF/UA-1 | Human-readable + accessibility |
| **Validation** | XSD + JSON Schema | Automated quality checks |

### 9.3 Implementation Priority

1. **Phase 1:** Extend Diavgeia API to include full text in structured format
2. **Phase 2:** Adopt Akoma Ntoso for legal documents (ΦΕΚ, laws)
3. **Phase 3:** DCAT-AP for all open data catalogs
4. **Phase 4:** JSON Schema validation for all submissions

---

## 10. References

### Germany
1. XRepository - https://www.xrepository.de
2. XDOMEA Specification - https://www.xrepository.de/details/urn:xoev-de:xdomea
3. XJustiz - https://xjustiz.justiz.de

### France
4. RGS - https://www.ssi.gouv.fr/administration/rgs/
5. schema.data.gouv.fr - https://schema.data.gouv.fr
6. RGI v2 - https://www.numerique.gouv.fr

### Netherlands
7. StUF - https://www.forumstandaardisatie.nl/open-standaarden/stuf
8. StUF-ZKN - https://vng-realisatie.github.io/Zaak-en-Documentservices/
9. VNG Realisatie - https://standaarden.vng.nl

### Italy
10. AgID - https://www.agid.gov.it
11. ModI - https://www.agid.gov.it
12. Open Data Guidelines - https://docs.italia.it

### European Union
13. Akoma Ntoso - https://www.oasis-open.org/committees/legaldocml/
14. AKN4EU - https://op.europa.eu/en/web/eu-vocabularies/akn4eu
15. DCAT-AP - https://semiceu.github.io/DCAT-AP/

### Greece
16. Diavgeia API - https://diavgeia.gov.gr/api/help
17. Greek e-GIF - https://interoperable-europe.ec.europa.eu
18. Antoniou et al. (2025) - arXiv:2512.05647

---

*Document prepared for ΕΛΛΑΚ Google Summer of Code 2027 submission.*
