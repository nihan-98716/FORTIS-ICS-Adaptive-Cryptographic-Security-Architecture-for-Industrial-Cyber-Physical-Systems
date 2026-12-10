# FORTIS-ICS: Single-Column Journal Manuscript Submission Package

**Manuscript Title:**  
*FORTIS-ICS: An In-Line Hardware Security Gatekeeper and Adaptive Cryptographic Protocol Architecture for Heterogeneous Industrial Cyber-Physical Systems*

**Target Journal Venues:**  
1. **Elsevier *Microprocessors and Microsystems (MICPRO)* — Embedded Hardware Design & ICS Security Track**  
2. **IEEE *Transactions on Industrial Informatics (TII)***  
3. **Elsevier *Computers & Security (COSE)* / *Journal of Systems Architecture (JSA)***  

---

## 1. Single-Column Journal Layout Rationale & Formats Provided

Standard academic journals (including Elsevier and IEEE Transactions) universally require **single-column format** during the initial submission and peer-review phases. This provides reviewers with generous margins for annotations, prevents line-wrapping distortion on mathematical formulations, and ensures high readability.

This package includes two dedicated single-column implementations:

| File Name | Journal Publisher Standard | Document Class & Specification | Primary Intended Target |
| :--- | :--- | :--- | :--- |
| **`fortis_ics_journal_paper.tex`** *(Primary)* | **Elsevier Official Format** | `\documentclass[preprint,12pt]{elsarticle}` | *Elsevier Microprocessors and Microsystems* / Elsevier Engineering Journals |
| **`fortis_ics_journal_paper_ieeetran_singlecol.tex`** | **IEEE Transactions Draft Format** | `\documentclass[journal,onecolumn,12pt,draftclsnofoot]{IEEEtran}` | *IEEE Transactions on Industrial Informatics* / IEEE Systems Journals |

---

## 2. Directory Structure & File Manifest

```
journal_paper/
├── fortis_ics_journal_paper.tex                    # Primary Elsevier elsarticle single-column manuscript (~60 KB)
├── fortis_ics_journal_paper_ieeetran_singlecol.tex # IEEE Transactions single-column review draft (~60 KB)
├── references.bib                                  # Complete BibTeX bibliography (50 authoritative references)
├── README.md                                       # Submission guidelines and single-column compilation instructions
└── figures/                                        # High-resolution publication figures (single-column proportioned)
    ├── fig1_system_architecture.png                # Multi-tier physical testbed architecture (0.85\textwidth)
    ├── fig2_protocol_fsm.png                       # Gatekeeper 6-stage decision pipeline & FSM (0.75\textwidth)
    ├── fig3_latency_breakdown.png                  # Adaptive cryptographic governance & KDF (0.75\textwidth)
    ├── fig4_cpu_and_memory.png                     # Performance benchmarks & resource footprints (0.75\textwidth)
    ├── fig5_tamper_detection.png                   # Dynamic tamper detection & threat adaptation timeline (0.80\textwidth)
    └── fig6_confusion_matrix.png                   # Physical testbed confusion matrix & ROC curve (0.70\textwidth)
```

---

## 3. Compilation Guide

### 3.1. Elsevier Format (`fortis_ics_journal_paper.tex`)
Compatible with standard **TeX Live 2022+**, **MacTeX**, **MikTeX**, and **Overleaf** (select **pdfLaTeX**):
```bash
pdflatex fortis_ics_journal_paper.tex
bibtex fortis_ics_journal_paper
pdflatex fortis_ics_journal_paper.tex
pdflatex fortis_ics_journal_paper.tex
```

### 3.2. IEEE Transactions Format (`fortis_ics_journal_paper_ieeetran_singlecol.tex`)
```bash
pdflatex fortis_ics_journal_paper_ieeetran_singlecol.tex
bibtex fortis_ics_journal_paper_ieeetran_singlecol
pdflatex fortis_ics_journal_paper_ieeetran_singlecol.tex
pdflatex fortis_ics_journal_paper_ieeetran_singlecol.tex
```

---

## 4. Single-Column Architectural Enhancements

1. **Figure Proportions:** All 6 publication figures have been tailored from two-column columnwidth dimensions (`width=\columnwidth`) to balanced single-column display geometries (`0.70\textwidth` to `0.85\textwidth`), centered with `\centering`.
2. **Table Widths & Formatting:**
   - Table 1 (Taxonomy & State-of-the-Art Architecture Comparison) incorporates `\resizebox{\textwidth}{!}{...}` to fit its 8 descriptive columns across the single-column text width.
   - Tables 2–7 fit within the single-column margins using clean `booktabs` formatting.
3. **Formal Algorithms:** Algorithm 1 (*Dynamic Threat Level Escalation*) and Algorithm 2 (*In-Line Hardware Gatekeeper Frame Ingestion & Anti-Replay Verification*) format across the single column width.
4. **Mathematical Formulations:** All 10 equations (including PKCS#7 padding bounds, HMAC-SHA256, Encrypt-then-MAC security game, and Backup Domain sequence verification $\Delta k$) span across the single-column width without split lines.
5. **Research Highlights:** Includes Elsevier-compliant 5-point research highlights summarizing hardware isolation, non-volatile anti-replay, and \$2.60 retrofit feasibility.
