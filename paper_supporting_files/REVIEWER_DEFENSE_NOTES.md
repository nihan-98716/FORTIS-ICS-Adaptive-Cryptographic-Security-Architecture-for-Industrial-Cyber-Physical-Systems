# FORTIS-ICS: Reviewer Defense & Paper Revision Notes

This note records architectural boundaries, hardware/firmware mitigations, and journal-specific submission requirements to reference when revising or writing papers (including *EAI Endorsed Transactions on Industrial Networks and Intelligent Systems*).

---

## 1. Single-Point-of-Failure / Gatekeeper Availability (STM32F103)

**Reviewer Question:**  
*Since the STM32F103 is an in-line bump-in-the-wire, what happens if the Blue Pill itself hangs or loses power (fail-safe vs. fail-open)?*

**Implemented Code Mitigations:**
1. **Hardware Independent Watchdog (`IWDG`) on STM32F103 (`bluepill/Core/Src/main.c`):**
   - Configured via `IWDG_Init()` (~3.2 s timeout using LSI 40 kHz, prescaler `/32`, reload `4095`) and refreshed on every iteration of `while (1)` via `IWDG_Refresh()`.
   - Because `ReceiveLine()` uses a bounded `1000 ms` UART timeout, normal idle operation refreshes the watchdog cleanly. If the firmware deadlocks or hangs, `IWDG` forces a hardware reset within ~3.2 s, and `k_last` is immediately recovered from non-volatile `BKP_DR1/DR2`.
2. **Gatekeeper Heartbeat & Gateway Fail-Safe Timeout (`bluepill/Core/Src/main.c` & `main.c`):**
   - The STM32F103 emits a periodic `HEARTBEAT|STM32|<seq>|ALIVE` frame every `2000 ms` when idle.
   - The TM4C123G supervisory gateway tracks gatekeeper activity and enters a **fail-safe (fail-closed)** state (`[TM4C] FAIL-SAFE: GATEKEEPER TIMEOUT`) if the gatekeeper goes silent.

**Paper Framing:**  
- In ICS security, **fail-safe (fail-closed)** is the required behavior: a dead or powered-off firewall must *not* fail-open and pass unauthenticated traffic. Total power loss cannot be solved in software alone, but firmware `IWDG` + gateway heartbeat timeouts guarantee bounded recovery from hangs and deterministic fail-safe detection on power loss.

---

## 2. UART-Level Physical Threat (UNO ↔ ESP32 and ESP32 ↔ STM32)

**Reviewer Question:**  
*Path A protects against compromised edge software and network replay/FDI, but what about physical UART tapping between the ESP32 and STM32, or between the Arduino UNO and ESP32?*

**Actual Security Boundary:**
1. **ESP32 ↔ STM32 UART:** Already cryptographically protected under Path A—frames carry AES-128-CBC ciphertext and HMAC-SHA256. A physical tap sees only ciphertext and cannot forge valid frames without `K_node` and `K_master`.
2. **Arduino UNO ↔ ESP32 UART:** Protected against *active injection* when authenticated with `makeHMAC` (`arduino_node2.ino`), preventing an attacker from injecting forged serial bytes.
3. **Hard Physical Limit (Acknowledge Honestly in Paper):**
   - **Raw analog/digital sensor leads** (before the ADC/MCU) carry unencrypted physical voltages—code cannot encrypt an analog wire.
   - **Physical wire cutting (DoS) or voltage glitching** cannot be prevented by firmware; they are detected via the **chassis tamper loop** and **gateway heartbeat timeout**.

---

## 3. EAI Endorsed Transactions on Industrial Networks and Intelligent Systems (INIS) Checklist

- **Template:** Must use the official EAI Endorsed Transactions LaTeX template (`eai.cls`), not `elsarticle` or `IEEEtran`.
- **Abstract:** Strictly **200–1,000 characters** (currently 2,545 chars in `fortis_ics_journal_paper.tex`—must be shortened). No citations in abstract.
- **References:** **Vancouver** style, with DOIs/URLs. Every `.bib` entry must be cited in the text (prune the 8 uncited entries in `references.bib`).
- **Authors:** Replace `Faculty Advisor` placeholder with real author/advisor names and affiliations.
- **AI Disclosure:** Disclose any substantial AI tool usage per EAI policy.
