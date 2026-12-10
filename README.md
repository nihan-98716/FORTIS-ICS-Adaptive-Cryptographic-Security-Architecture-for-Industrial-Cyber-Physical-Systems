# FORTIS-ICS: Hardware-Enforced Adaptive Cryptographic Security for Industrial Cyber-Physical Systems

**FORTIS-ICS** (*Fast, Open-source, Resilient, Tiered Industrial Security*) is a multi-tier, hardware-enforced security architecture for heterogeneous Industrial Cyber-Physical Systems (ICPS). It positions an **In-Line Hardware Gatekeeper** (STM32F103C8T6) as a bump-in-the-wire protocol firewall between untrusted edge sensing nodes (ESP32, Arduino UNO) and a supervisory gateway (TI TM4C123GH6PM).

---

## Key Architectural Features

- **In-Line Hardware Gatekeeper (Path A):** Enforces edge-level **Encrypt-then-MAC (EtM)** (`AES-128-CBC` + `HMAC-SHA256`) so unauthenticated sensor data never traverses physical fieldbuses, while the STM32F103 coprocessor mediates syntax, integrity, and freshness.
- **Persistent Non-Volatile Anti-Replay:** Uses battery-backed STM32 Backup Domain registers (`BKP_DR1` / `BKP_DR2`) isolated from core system resets (`NRST`) to defeat power-cycle replay attacks.
- **Dynamic 4-Tier Threat-Adaptive Cryptography:** Quantifies real-time threat scores ($\Theta \in [0, 100]$) and escalates across four policies ($P_1$ Lightweight to $P_4$ Paranoid) with deterministic epoch-based key derivation (NIST SP 800-57).
- **Vaudenay Padding Oracle Immunity:** The TM4C123G gateway verifies `HMAC-SHA256` over the ciphertext *before* invoking `AES-CBC` decryption.
- **Empirical Validation:** 100% true-positive attack detection (0% false positives, ROC AUC = 1.000) across $N = 3,000$ physical hardware transmissions with bounded latency ($9.58$–$10.37\,\text{ms}$).

---

## Repository Structure

```
.
├── main.c                        # TI TM4C123GXL supervisory gateway firmware (Encrypt-then-MAC)
├── tm4c.uvprojx / tm4c.uvoptx    # Keil uVision project files for TM4C123GXL
├── bluepill/                     # STM32F103C8T6 in-line hardware gatekeeper firmware (BKP_DR anti-replay)
├── esp32/                        # ESP32-WROOM-32 edge gateway firmware
├── arduino_extracted/            # Arduino UNO / Edge node sketches
├── backend/                      # Python SCADA telemetry backend
├── frontend/                     # React + Vite SCADA monitoring dashboard
├── paper_main/                   # 6-page IEEE Conference Paper (LaTeX, BibTeX, figures, README)
├── journal_paper/                # Full single-column Journal Manuscripts (Elsevier elsarticle & IEEE TII)
├── paper_supporting_files/       # Figure generation scripts & LaTeX audit utilities
├── paper_main.zip                # Ready-to-upload IEEE Conference submission archive
└── journal_paper.zip             # Ready-to-upload Journal submission archive
```

---

## Research Manuscripts

- **IEEE Conference Paper ($\le 6$ pages):** [`paper_main/fortis_ics_ieee_conference_paper.tex`](paper_main/fortis_ics_ieee_conference_paper.tex)
- **Full Journal Manuscript (Single-Column Elsevier `elsarticle`):** [`journal_paper/fortis_ics_journal_paper.tex`](journal_paper/fortis_ics_journal_paper.tex)
- **Full Journal Manuscript (Single-Column IEEE Transactions Draft):** [`journal_paper/fortis_ics_journal_paper_ieeetran_singlecol.tex`](journal_paper/fortis_ics_journal_paper_ieeetran_singlecol.tex)
