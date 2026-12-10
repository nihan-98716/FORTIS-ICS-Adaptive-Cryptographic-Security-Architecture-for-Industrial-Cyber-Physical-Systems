# FORTIS-ICS IEEE Conference Paper - Main Submission Files

This folder contains the complete, self-contained publication source files for the research paper:

**"FORTIS-ICS: A Multi-Tier Hardware-Isolated Adaptive Cryptographic Architecture for Heterogeneous Industrial Cyber-Physical Systems"**

---

## Directory Structure

```text
paper_main/
├── fortis_ics_ieee_conference_paper.tex   # Primary IEEE conference LaTeX source file
├── references.bib                         # Complete BibTeX bibliography (39 citations)
├── figures/                               # Publication-ready figures (PNG, 300+ DPI)
│   ├── fig1_system_architecture.png       # Fig. 1: System architecture & trust boundaries
│   ├── fig2_protocol_fsm.png              # Fig. 2: Decision pipeline & protocol handshake
│   ├── fig3_latency_breakdown.png          # Fig. 3: 4-tier policy FSM & deterministic KDF
│   ├── fig4_cpu_and_memory.png            # Fig. 4: Policy latency breakdown & CPU load
│   ├── fig5_tamper_detection.png          # Fig. 5: Injected tamper/replay attack timeline
│   └── fig6_confusion_matrix.png          # Fig. 6: Verification confusion matrix (N=3,000)
└── README.md                              # This documentation file
```

---

## Compilation Instructions

### Option 1: Overleaf
1. Create a **New Project** -> **Upload Project**.
2. Upload this folder as a `.zip` archive or drag-and-drop the files.
3. Set the compiler to **pdfLaTeX** and set the main document to `fortis_ics_ieee_conference_paper.tex`.
4. Click **Recompile**.

### Option 2: Local TeX Live / MiKTeX
Run the following commands in this directory:
```bash
pdflatex fortis_ics_ieee_conference_paper.tex
pdflatex fortis_ics_ieee_conference_paper.tex
```
*(The bibliography is pre-embedded inside `\begin{thebibliography}` for single-pass compilation, while `references.bib` is also provided for BibTeX workflows).*

---

## Authors & Affiliation
- **Kailash Kumar** (`kailashkumar@ch.amrita.edu`) - Amrita School of Engineering, Chennai
- **M Nihan Anoop** (`nihananoop2020@gmail.com`) - Amrita School of Engineering, Chennai
- **Faculty Advisor** (`advisor@ch.amrita.edu`) - Amrita School of Engineering, Chennai
