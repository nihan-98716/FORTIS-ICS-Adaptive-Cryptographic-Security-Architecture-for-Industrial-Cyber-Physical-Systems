# FORTIS-ICS: Hardware Testing & PQC Additions Note

## 1. Post-Quantum Cryptography (PQC) Feasibility
- **In Scope:** Hybrid **ML-KEM-512 (Kyber-512)** for epoch/session key establishment ($K_{\text{master}}$ / $K_{\text{enc}}$) between **ESP32** and **TM4C123G / STM32F103** during `PARANOID` ($P_4$) key rotation.
- **Out of Scope:** Per-packet PQC signatures (ML-DSA / SLH-DSA) or running PQC on the 8-bit **ATmega328P** (2 KB SRAM), as this exceeds memory and $<15\,\text{ms}$ real-time deadlines.
- **Per-Packet Telemetry:** Remains **AES-128-CBC + HMAC-SHA256 (Encrypt-then-MAC)**.

## 2. Physical Hardware Test Checklist
### User Steps
1. Wire UART (`TX`/`RX`/`GND`) across **Arduino UNO $\leftrightarrow$ ESP32 $\leftrightarrow$ STM32 Blue Pill $\leftrightarrow$ TM4C123G**.
2. Connect USB cables to the PC.
3. Toggle `BOOT` (ESP32) or `BOOT0` (STM32) if manual bootloader entry is needed.

### Automated Agent Steps (Once Connected)
1. Detect active COM ports and programmers (`ST-Link`, `ICDI`, USB-UART).
2. Flash firmware to all four tiers.
3. Run automated serial/SCADA test scripts (`backend/backend.py`) to collect authentic hardware latency, memory footprints, and confusion-matrix metrics.
