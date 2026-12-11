# Hardware Testing & PQC Integration Notes

## 1. Post-Quantum Cryptography (PQC) Scope
- **Feasible Addition:** **ML-KEM-512 (Kyber-512)** for post-quantum session/epoch key establishment between the **ESP32** (240 MHz) and **TM4C123G** (80 MHz) / **STM32F103** (72 MHz) during `PARANOID` ($P_4$) key rotation.
- **Per-Packet Telemetry:** Keep **AES-128-CBC + HMAC-SHA256 (Encrypt-then-MAC)** for per-packet data so the $<15\,\text{ms}$ real-time control deadline and the 8-bit **ATmega328P** (2 KB SRAM) memory budget are preserved.

## 2. Physical Hardware Testing Workflow
- **Your Setup:**
  1. Wire UART (`TX`/`RX`/`GND`) across **Arduino UNO $\leftrightarrow$ ESP32 $\leftrightarrow$ STM32 Blue Pill $\leftrightarrow$ TM4C123G**.
  2. Connect all boards to the PC via USB.
  3. Handle any manual boot/reset triggers (`BOOT` on ESP32 or `BOOT0` on Blue Pill if flashing via UART).
- **Automated Execution:**
  1. Detect active COM ports and programmers.
  2. Compile and flash firmware via CLI tools (`arduino-cli`, `esptool`, `STM32_Programmer_CLI`/`openocd`, Keil/LMFlash).
  3. Run `backend/backend.py` and automated serial test harnesses to capture **100% authentic** hardware latency, Flash/SRAM footprints, and detection metrics.
