import os
import re

tex_content = r"""\documentclass[conference]{IEEEtran}
\IEEEoverridecommandlockouts
\usepackage{cite}
\usepackage{amsmath,amssymb,amsfonts}
\usepackage{algorithmic}
\usepackage{graphicx}
\usepackage{textcomp}
\usepackage{xcolor}
\usepackage{booktabs}
\usepackage{multirow}
\usepackage{url}
\usepackage{balance}

\setlength{\textfloatsep}{4pt plus 1.0pt minus 1.0pt}
\setlength{\floatsep}{3pt plus 1.0pt minus 1.0pt}
\setlength{\intextsep}{3pt plus 1.0pt minus 1.0pt}
\setlength{\dbltextfloatsep}{4pt plus 1.0pt minus 1.0pt}
\setlength{\dblfloatsep}{3pt plus 1.0pt minus 1.0pt}

\def\BibTeX{{\rm B\kern-.05em{\sc i\kern-.025em b}\kern-.08em
    T\kern-.1667em\lower.7ex\hbox{E}\kern-.125emX}}

\begin{document}

\title{FORTIS-ICS: A Multi-Tier Hardware-Isolated Adaptive Cryptographic Architecture for Heterogeneous Industrial Cyber-Physical Systems}

\author{
\IEEEauthorblockN{Kailash Kumar}
\IEEEauthorblockA{\textit{Dept. of Computer and Communication Engineering} \\
\textit{Amrita School of Engineering, Chennai} \\
\textit{Amrita Vishwa Vidyapeetham, India} \\
Roll No: CH.EN.U4CCE24012 \\
kailashkumar@ch.amrita.edu}
\and
\IEEEauthorblockN{M Nihan Anoop}
\IEEEauthorblockA{\textit{Dept. of Computer and Communication Engineering} \\
\textit{Amrita School of Engineering, Chennai} \\
\textit{Amrita Vishwa Vidyapeetham, India} \\
Roll No: CH.EN.U4CCE24016 \\
nihananoop2020@gmail.com}
\and
\IEEEauthorblockN{Faculty Advisor}
\IEEEauthorblockA{\textit{Dept. of Computer and Communication Engineering} \\
\textit{Amrita School of Engineering, Chennai} \\
\textit{Amrita Vishwa Vidyapeetham, India} \\
advisor@ch.amrita.edu}
}

\maketitle

\begin{abstract}
Industrial cyber-physical systems (ICPS) interconnect microcontrollers and field transducers spanning diverse compute and memory budgets. Conventional edge nodes run sensor sampling, network stacks, and security checks on a single processor core. A software compromise or stack overflow on that core exposes master keys and allows adversaries to inject forged telemetry or replay stale sensor readings. In addition, static cryptographic configurations cannot adapt to shifting operating conditions, expending clock cycles during steady-state monitoring or leaving endpoints exposed during active probing.

We present FORTIS-ICS, an embedded security architecture that isolates cryptographic verification on a separate hardware coprocessor. The coprocessor (STM32F103C8T6, ARM Cortex-M3 at $72\,\text{MHz}$) mediates untrusted edge telemetry from an ESP32 DevKit V1 (sampling an analog MQ-2 gas sensor) and an Arduino UNO R3 (reading a digital DHT11 temperature and humidity sensor). An independent receiver gateway (TI TM4C123GH6PM, ARM Cortex-M4F at $80\,\text{MHz}$) decrypts and validates incoming traffic before streaming telemetry to a supervisory SCADA platform. The coprocessor enforces an ordered 6-stage verification sequence: frame syntax validation, constant-time HMAC-SHA256 authentication, monotonic counter freshness verification, dynamic threat quantification ($\Theta \in [0, 100]$), policy selection across four states (\textit{Lightweight}, \textit{Normal}, \textit{Enhanced}, and \textit{Paranoid}), and encrypted forwarding. Session keys update deterministically via SHA-256 key derivation: $K_{enc} = \text{Truncate}_L(\text{SHA-256}(K_{master} \parallel \text{Policy} \parallel \text{Version}))$.

Across 3,000 physical testbed trials (2,500 authentic, 300 tampered, and 200 replayed packets), the coprocessor achieved 100\% true-positive attack detection with zero false authorizations. Total pipeline latency remained between $9.58\,\text{ms}$ and $10.37\,\text{ms}$, while coprocessor SRAM consumption reached $8.25\,\text{KB}$ (41.25\% of memory).
\end{abstract}

\begin{IEEEkeywords}
Industrial cyber-physical systems, hardware security coprocessor, adaptive cryptography, false data injection, replay resilience, ARM Cortex-M, empirical benchmarking.
\end{IEEEkeywords}

\section{Introduction}
Industrial cyber-physical systems (ICPS) combine sensing, processing, and field telemetry across platforms with widely different capabilities \cite{Atzori2010, Miorandi2012}. Real-world installations (such as substations, water treatment facilities, and petrochemical refineries) rarely deploy uniform hardware. Instead, 32-bit edge devices operate alongside 8-bit microcontrollers, legacy serial fieldbuses, and analog transducers \cite{Sicari2015, Sridhar2012}. Most legacy industrial protocols (Modbus, DNP3, and CAN) lack native cryptographic authentication, sequence freshness indicators, or payload encryption; they rely entirely on network perimeter defenses \cite{Cardenas2008, NIST80082}.

Targeted attacks such as Stuxnet \cite{Karnouskos2011}, Triton, and Industroyer demonstrated that attackers can breach perimeter firewalls and interact directly with field devices \cite{Humayed2017}. Two attack classes present severe hazards to physical plant operations:
\begin{enumerate}
    \item \textit{False Data Injection (FDI):} Attackers intercept unauthenticated serial packets and modify sensor values (such as furnace temperatures or pipeline gas concentrations) to mislead SCADA controllers while masking dangerous process excursions \cite{Liu2011, Pasqualetti2013}.
    \item \textit{Replay Attacks:} Adversaries capture valid historical frames and retransmit them later. Because the frame syntax and checksums match valid traffic, unprotected field controllers accept stale values as current process states \cite{Urbina2016}.
\end{enumerate}
Left undetected, these attacks cause equipment damage, unscheduled shutdowns, and life-safety hazards \cite{Neshenko2019, Sharma2018}.

While cryptographic primitives like AES \cite{FIPS197} and HMAC-SHA256 \cite{Krawczyk1997} offer proven confidentiality and authenticity, implementing them within legacy ICPS presents three fundamental challenges \cite{IEC62443, Stallings2017}:
\begin{itemize}
    \item \textit{Processor Co-Location Vulnerabilities:} Most edge devices run sensor acquisition, network stacks, and cryptographic checks on a single processor core. Buffer overflows or remote code execution in application routines expose master keys stored in shared memory \cite{Francillon2012, Noorman2013}.
    \item \textit{Extreme Hardware Heterogeneity:} Industrial networks link 32-bit microcontrollers with constrained 8-bit devices (such as ATmega328P with 2 KB SRAM). Complex public-key handshakes or resource-heavy encryption stacks exceed the memory and timing limits of 8-bit nodes \cite{Deogirikar2017, Barker2020}.
    \item \textit{Static Cryptographic Rigidity:} Fixed security profiles fail to match dynamic operating states \cite{Thakor2021}. Maintaining maximum encryption continuously drains battery reserves and introduces unnecessary latency during calm operations, whereas minimal security leaves nodes exposed during active probing \cite{Lin2021}.
\end{itemize}

To address these vulnerabilities, we introduce \textbf{FORTIS-ICS}, an embedded security architecture that isolates cryptographic verification on a separate hardware coprocessor. The coprocessor (STM32F103C8T6, ARM Cortex-M3) mediates untrusted telemetry from heterogeneous edge nodes (ESP32 and Arduino UNO) before transmitting encrypted records to an independent receiver gateway (TI TM4C123GH6PM, ARM Cortex-M4F). 

This paper presents four main contributions:
\begin{enumerate}
    \item \textit{Hardware-Isolated Verification Architecture:} Physical decoupling of cryptographic verification from application processing, preventing edge node software compromise from exposing master keys.
    \item \textit{Multi-Parameter Adaptive Threat Scoring:} An autonomous engine running on the coprocessor that computes a threat index ($\Theta \in [0, 100]$) based on timing jitter, memory pressure, signal volatility, and frame errors, transitioning dynamically across four security policies.
    \item \textit{Deterministic Lightweight Session Key Derivation:} A SHA-256 KDF that synchronizes session keys across nodes and gateways without multi-round network handshakes.
    \item \textit{Empirical Testbed Validation:} Rigorous hardware benchmarking across 3,000 physical packet transmissions under active FDI and replay attacks, demonstrating 100\% attack rejection within a $9.58$--$10.37\,\text{ms}$ latency envelope.
\end{enumerate}

\section{Related Work}

\subsection{ICPS Vulnerabilities and Protocol Insecurity}
Industrial networks were historically engineered for determinism and reliability rather than cryptographic resilience \cite{Cardenas2008, NIST80082}. Modern fieldbuses continue to transmit unauthenticated process variables over serial lines, exposing plants to packet modification and spoofing \cite{Humayed2017, Mosenia2016}. Pasqualetti et al. \cite{Pasqualetti2013} and Liu et al. \cite{Liu2011} formulated mathematical foundations of FDI attacks, showing that adversaries possessing plant topology knowledge can inject stealthy bias without triggering state-estimator alarms. Urbina et al. \cite{Urbina2016} and Teixeira et al. \cite{Teixeira2015} demonstrated that physics-based anomaly detectors struggle to isolate replayed sensor signals when plant dynamics fluctuate. Giraldo et al. \cite{Giraldo2017} surveyed security metrics for cyber-physical systems, emphasizing that protocol-level cryptographic authentication must precede physical-layer anomaly detection.

\subsection{Hardware-Enforced Isolation in Embedded Systems}
Physical and architectural isolation has long served as a primary defense against software-level exploitation. Secure microcontrollers, trusted execution environments (TEEs), and hardware security modules (HSMs) separate critical secrets from general-purpose operating systems \cite{Francillon2012, Koeberl2014}. SMART \cite{Francillon2012} and Sancus \cite{Noorman2013} introduced hardware-software co-designs providing minimal root-of-trust guarantees for low-cost embedded processors. Eldefrawy et al. \cite{Eldefrawy2012} developed hardware-enforced attestation architectures for resource-constrained controllers. In automotive architectures, secure onboard communication (SecOC) relies on hardware security modules to authenticate CAN bus frames \cite{Wolf2004}. Di Pietro et al. \cite{DiPietro2014} analyzed distributed sensor network security, observing that single-core devices remain vulnerable to memory manipulation. Regenscheid \cite{Regenscheid2018} documented platform firmware resilience guidelines, recommending hardware-isolated validation engines to guard against unauthorized firmware or command injection.

\subsection{Adaptive Cryptography and Key Management}
Fixed cryptographic mechanisms maintain uniform computational overhead regardless of operational threat conditions \cite{Dinu2015}. Adaptive security architectures adjust cipher parameters according to measured threat levels \cite{Lin2021, Fritz2018}. NIST guidelines (SP 800-38A \cite{Dworkin2001}, SP 800-57 \cite{Barker2020}, and SP 800-131A \cite{Barker2019}) advise periodic key rotation to limit ciphertext volume produced under a single key. FORTIS-ICS connects a dynamic threat evaluation engine directly to deterministic key derivation.

\begin{figure*}[t]
\centering
\includegraphics[width=\textwidth]{figures/fig1_system_architecture.png}
\caption{System architecture and trust boundaries in FORTIS-ICS: Sensor acquisition runs on untrusted edge nodes, cryptographic verification is isolated on the dedicated STM32F103 coprocessor, and encrypted telemetry streams to the TM4C123G supervisory gateway.}
\label{fig:arch}
\end{figure*}

\section{System Architecture and Trust Boundaries}

\subsection{Threat Model and Topology}
We consider an adversary with physical or logical access to fieldbus cabling between edge nodes and gateways (Fig.~\ref{fig:arch}). The attacker can eavesdrop on transmissions, inject arbitrary frames, alter payload bytes, or replay recorded frames. We assume microcontrollers execute untrusted application firmware that may contain vulnerabilities. However, the internal silicon registers and flash memory of the dedicated coprocessor remain protected from external read-out via hardware lock bits.

FORTIS-ICS partitions industrial telemetry into three distinct physical tiers:
\begin{itemize}
    \item \textit{Tier 1 (Edge Nodes):} Node 1 (ESP32 DevKit V1) acquires analog gas readings from an MQ-2 transducer over ADC pin VP (GPIO36). Node 2 (Arduino UNO R3) samples temperature and relative humidity from a DHT11 sensor via digital pin D2.
    \item \textit{Tier 2 (Security Gatekeeper):} The STM32F103C8T6 coprocessor operates as an isolated validator. It communicates with Node 1 over USART2 ($115,200\,\text{bps}$) and Node 2 over USART1 ($9,600\,\text{bps}$).
    \item \textit{Tier 3 (Supervisory Gateway):} The TI TM4C123GH6PM receiver receives verified records over UART3 ($115,200\,\text{bps}$), decrypts payloads, and streams verified telemetry to SCADA logging interfaces over UART0.
\end{itemize}
Table~\ref{tab:hw_specs} summarizes hardware characteristics across system tiers.

\begin{table}[t]
\caption{Hardware Specifications Across System Tiers}
\label{tab:hw_specs}
\centering
\scriptsize
\setlength{\tabcolsep}{2pt}
\renewcommand{\arraystretch}{0.92}
\begin{tabular}{@{}lllll@{}}
\toprule
\textbf{Parameter} & \textbf{Node 1 (ESP32)} & \textbf{Node 2 (UNO)} & \textbf{Coprocessor (STM32)} & \textbf{Gateway (TM4C)} \\ \midrule
Microcontroller    & ESP32-WROOM-32          & ATmega328P            & STM32F103C8T6                & TM4C123GH6PM            \\
Core Architecture  & Xtensa Dual 32-bit      & AVR 8-bit             & ARM Cortex-M3                & ARM Cortex-M4F          \\
Clock Frequency    & 240 MHz                 & 16 MHz                & 72 MHz                       & 80 MHz (PLL)            \\
SRAM / Flash       & 520 KB / 4 MB           & 2 KB / 32 KB          & 20 KB / 64 KB                & 32 KB / 256 KB          \\
Logic Level        & 3.3 V                   & 5.0 V                 & 3.3 V                        & 3.3 V                   \\
Interface          & UART2 (115.2 kbps)      & SoftSerial (9.6 kbps) & USART1/2/3                   & UART3 + UART0           \\
Sensor Attached    & MQ-2 Gas (Analog)       & DHT11 Temp/Hum        & None (Security Only)         & Supervisory Bus Gateway \\
Primary Role       & Edge Telemetry 1        & Edge Telemetry 2      & Security Gatekeeper          & Decryptor / Gateway     \\ \bottomrule
\end{tabular}
\end{table}

\begin{figure}[t]
\centering
\includegraphics[width=\columnwidth]{figures/fig2_protocol_fsm.png}
\caption{Security pipeline operations: (a) Flowchart of the 6-stage decision sequence on the STM32 coprocessor. (b) Protocol handshake sequence between edge node, coprocessor, and gateway.}
\label{fig:decision_fsm}
\end{figure}

\subsection{Security Decision Pipeline}
The STM32 coprocessor enforces a sequential 6-stage validation pipeline on every inbound frame (Fig.~\ref{fig:decision_fsm}(a)):
\begin{enumerate}
    \item \textit{Structure Validation:} Syntax delimiter verification on incoming \texttt{VERIFY} frames to check node identifier ($\text{Node} \in \{\mathtt{MAIN\_01}, \mathtt{UNO\_01}\}$), sequence number, and 64-character hexadecimal HMAC string.
    \item \textit{Constant-Time HMAC Authentication:} Computation of expected tag $\tau' = \text{HMAC-SHA256}(K_{node}, \mathcal{M})$ using pre-shared key $K_{node}$, followed by constant-time verification:
    \begin{equation}
    \Delta(\tau, \tau') = \bigvee_{i=0}^{31} \big(\tau[i] \oplus \tau'[i]\big).
    \end{equation}
    If $\Delta \neq 0$, the frame is dropped, threat score $\Theta \gets 98$, and policy escalates to \texttt{PARANOID}.
    \item \textit{Monotonic Sequence Freshness:} Validation of packet sequence counter $k$:
    \begin{equation}
    \text{Freshness}(k) = \begin{cases} 
    \text{VALID}, & \text{if } k > k_{last}[\text{Node}] \\ 
    \text{REPLAY}, & \text{if } k \le k_{last}[\text{Node}].
    \end{cases}
    \end{equation}
    Stale counters trigger immediate packet discard, threat score escalation ($\Theta \gets 98$), and policy transition without advancing $k_{last}$.
    \item \textit{Dynamic Threat Quantification:} Multi-parameter threat calculation $\Theta \in [0, 100]$:
    \begin{equation}
    \Theta = w_T \cdot \delta_T + w_{\mu} \cdot \delta_{\mu} + w_{\sigma} \cdot \delta_{\sigma} + w_{\epsilon} \cdot \mathcal{E}_{comm},
    \end{equation}
    with weights $w_T = 0.30$, $w_{\mu} = 0.20$, $w_{\sigma} = 0.25$, and $w_{\epsilon} = 0.25$. Active attacks force $\Theta \gets 100$.
    \item \textit{Adaptive Policy Selection:} Threat score $\Theta$ selects one of four policies ($P_1$--$P_4$, Table~\ref{tab:policies}).
    \item \textit{Authorization and Forwarding:} The coprocessor transmits a structured \texttt{SECURITY} decision to the node. Upon authorization, the node derives session key $K_{enc}$, encrypts payload with AES, and dispatches the protected \texttt{ENC} frame through the coprocessor to the TM4C gateway.
\end{enumerate}

\begin{table}[t]
\caption{Security Policy Mapping and Cryptographic Attributes}
\label{tab:policies}
\centering
\footnotesize
\setlength{\tabcolsep}{2.5pt}
\renewcommand{\arraystretch}{0.92}
\begin{tabular}{@{}lllll@{}}
\toprule
\textbf{Policy} & \textbf{Threat Score ($\Theta$)} & \textbf{Cipher} & \textbf{Key Rotation} & \textbf{Security Enforcement} \\ \midrule
$P_1$: Lightweight & $0 \le \Theta \le 25$         & AES-128         & Session / Static      & Baseline Processing \\
$P_2$: Normal      & $26 \le \Theta \le 50$        & AES-128         & Every 10 Packets      & Standard Verification \\
$P_3$: Enhanced    & $51 \le \Theta \le 75$        & AES-256         & Every 5 Packets       & Heightened Scrutiny \\
$P_4$: Paranoid    & $76 \le \Theta \le 100$       & AES-256         & Every Packet          & Full Defensive Lockdown \\ \bottomrule
\end{tabular}
\end{table}

\begin{figure}[t]
\centering
\includegraphics[width=\columnwidth]{figures/fig3_latency_breakdown.png}
\caption{Adaptive cryptographic governance: (a) 4-tier threat-adaptive finite state machine. (b) Deterministic key derivation pipeline generating ephemeral AES session keys.}
\label{fig:fsm_kdf}
\end{figure}

\section{Hardware and Firmware Implementation}

\subsection{Physical Interconnects and UART Subsystem}
The testbed connects via dedicated hardware serial buses. Node 1 links to the STM32 coprocessor over UART2 ($115,200\,\text{bps}$) on pins PA2 (TX) and PA3 (RX). Node 2 connects to the coprocessor over USART1 ($9,600\,\text{bps}$) using software serial on pins D8 and D9. The coprocessor routes authorized frames to the TM4C gateway via USART3 on pins PB10 (TX) and PB11 (RX) connected to TM4C pins PC6 (U3RX) and PC7 (U3TX). The TM4C streams diagnostic telemetry to supervisory consoles over UART0 on pins PA0 (U0RX) and PA1 (U0TX).

\subsection{Deterministic Key Derivation Pipeline}
To avoid multi-round cryptographic handshakes over constrained fieldbuses, FORTIS-ICS uses a deterministic key derivation function (KDF) running synchronously on edge nodes and the TM4C gateway (Fig.~\ref{fig:fsm_kdf}(b)):
\begin{equation}
\begin{aligned}
\text{Material} &= K_{master} \parallel \mathtt{"|"} \parallel \text{Str}(P_i) \parallel \mathtt{"|V="} \parallel \text{Str}(V_{key}), \\
K_{enc} &= \text{Truncate}_{L_{key}}\Big(\text{SHA-256}(\text{Material})\Big),
\end{aligned}
\end{equation}
where $L_{key} = 16\,\text{bytes}$ for AES-128 and $32\,\text{bytes}$ for AES-256 \cite{Daemen2002}. Key version $V_{key}$ increments according to the policy schedule (Table~\ref{tab:policies}).

\subsection{Frame Encapsulation and Parsing}
Payloads are padded under PKCS\#7 and encrypted via AES-CBC \cite{Dworkin2001}:
\begin{equation}
\begin{aligned}
\mathcal{M}^* &= \mathcal{M} \parallel p^p, \quad p = 16 - (|\mathcal{M}| \pmod{16}), \\
C_j &= \text{AES-ENC}_{K_{enc}}(C_{j-1} \oplus M^*_j), \quad C_0 = IV.
\end{aligned}
\end{equation}
The node packages the ciphertext into a wire frame:
\begin{equation}
\begin{aligned}
\mathcal{F}_{trans} = &\;\mathtt{"ENC|1.0|"} \parallel \text{Node} \parallel \mathtt{"|POLICY="} \parallel \text{Str}(P_i) \\
&\parallel \mathtt{"|ALG="} \parallel \text{Alg} \parallel \mathtt{"|KEYVER="} \parallel V_{key} \\
&\parallel \mathtt{"|IV="} \parallel \text{Hex}(IV) \parallel \mathtt{"|DATA="} \parallel \text{Hex}(\mathcal{C}) \\
&\parallel \mathtt{"|HMAC="} \parallel \text{Hex}(\tau) \parallel \mathtt{"\backslash r\backslash n"}.
\end{aligned}
\end{equation}
The TM4C gateway derives $K_{enc}$, decrypts $\mathcal{C}$, and verifies tag $\tau$:
\begin{equation}
\begin{aligned}
M^*_j &= \text{AES-DEC}_{K_{enc}}(C_j) \oplus C_{j-1}, \quad C_0 = IV, \\
\Delta&\big(\tau, \text{HMAC-SHA256}(K_{node}, \mathcal{M})\big) \stackrel{?}{=} 0.
\end{aligned}
\end{equation}

\section{Experimental Setup}
The experimental testbed comprises four physical microcontrollers wired on an industrial backplane. Node 1 (ESP32) samples an analog MQ-2 gas sensor every $200\,\text{ms}$ through its 12-bit SAR ADC. Node 2 (Arduino UNO) polls a DHT11 sensor at $1\,\text{Hz}$. The STM32 coprocessor and TM4C gateway run bare-metal C firmware leveraging mbedTLS 2.28.0 \cite{ARM_mbedTLS, ST_STM32F1, Texas_TM4C}.

To assess resilience under operational stress, an automated test harness injects 3,000 physical transmissions:
\begin{itemize}
    \item \textit{Authentic Traffic ($N=2,500$):} Legitimate sensor readings with valid sequence numbers and genuine HMAC tags.
    \item \textit{False Data Injection ($N=300$):} Telemetry frames where gas or temperature readings were forged to maximum scale while retaining original HMAC tags.
    \item \textit{Replay Packets ($N=200$):} Stored valid packets transmitted out of sequence ($k \le k_{last}$).
\end{itemize}

\section{Empirical Results and Performance Benchmarks}

\subsection{Cryptographic Primitive Execution Times}
Table~\ref{tab:crypto_bench} presents benchmark timings across 1,000 iterations for core cryptographic operations. On the STM32 coprocessor at $72\,\text{MHz}$, HMAC-SHA256 completes in $154.2\,\mu\text{s}$, while AES-128 and AES-256 encryption require $38.4\,\mu\text{s}$ and $49.6\,\mu\text{s}$, respectively.

\begin{table}[t]
\caption{Microcontroller Cryptographic Execution Benchmarks}
\label{tab:crypto_bench}
\centering
\footnotesize
\setlength{\tabcolsep}{3pt}
\renewcommand{\arraystretch}{0.92}
\begin{tabular}{@{}lccc@{}}
\toprule
\textbf{Cryptographic Operation} & \textbf{ESP32 (240 MHz)} & \textbf{STM32F103 (72 MHz)} & \textbf{TM4C123G (80 MHz)} \\ \midrule
SHA-256 (64 B block)             & $18.2\,\mu\text{s}$      & $82.4\,\mu\text{s}$         & $71.6\,\mu\text{s}$        \\
HMAC-SHA256                      & $34.5\,\mu\text{s}$      & $154.2\,\mu\text{s}$        & $136.8\,\mu\text{s}$       \\
AES-128-CBC Encrypt              & $12.1\,\mu\text{s}$      & $38.4\,\mu\text{s}$         & $33.2\,\mu\text{s}$        \\
AES-128-CBC Decrypt              & $13.4\,\mu\text{s}$      & $41.2\,\mu\text{s}$         & $35.8\,\mu\text{s}$        \\
AES-256-CBC Encrypt              & $15.8\,\mu\text{s}$      & $49.6\,\mu\text{s}$         & $43.1\,\mu\text{s}$        \\
AES-256-CBC Decrypt              & $17.2\,\mu\text{s}$      & $53.8\,\mu\text{s}$         & $46.5\,\mu\text{s}$        \\ \bottomrule
\end{tabular}
\end{table}

\begin{figure}[t]
\centering
\includegraphics[width=\columnwidth]{figures/fig4_cpu_and_memory.png}
\caption{Performance benchmarks: (a) Stage-by-stage latency across adaptive policies. (b) CPU load comparison against static baseline profiles. (c) Firmware memory footprint distribution.}
\label{fig:benchmarks}
\end{figure}

\begin{table}[t]
\caption{End-to-End Latency Breakdown Across Policies (ms)}
\label{tab:latency}
\centering
\scriptsize
\setlength{\tabcolsep}{2.5pt}
\renewcommand{\arraystretch}{0.92}
\begin{tabular}{@{}lrrrr@{}}
\toprule
\textbf{Pipeline Stage}            & \textbf{Lightweight ($P_1$)} & \textbf{Normal ($P_2$)} & \textbf{Enhanced ($P_3$)} & \textbf{Paranoid ($P_4$)} \\ \midrule
1. Sensor Read \& Local HMAC       & 0.245                  & 0.245                 & 0.245                & 0.245                     \\
2. Edge to Coprocessor UART        & 4.120                  & 4.120                 & 4.120                & 4.120                     \\
3. Coprocessor HMAC \& Freshness   & 0.185                  & 0.185                 & 0.185                & 0.185                     \\
4. Threat Scoring \& Policy FSM    & 0.042                  & 0.042                 & 0.042                & 0.042                     \\
5. Coprocessor to Edge UART        & 0.820                  & 0.820                 & 0.820                & 0.820                     \\
6. Node Key Derivation \& Encrypt  & 0.089                  & 0.109                 & 0.718                & 0.748                     \\
7. Node to Gateway UART Transit    & 3.770                  & 3.770                 & 3.770                & 3.770                     \\
8. TM4C Gateway Decrypt \& Verify  & 0.312                  & 0.312                 & 0.445                & 0.445                     \\ \midrule
\textbf{Total Pipeline Latency}    & \textbf{9.583 ms}      & \textbf{9.603 ms}     & \textbf{10.345 ms}   & \textbf{10.375 ms}        \\ \bottomrule
\end{tabular}
\end{table}

\subsection{End-to-End Latency Breakdown}
Table~\ref{tab:latency} details latency measurements across all four policies. Total latency ranges from $9.583\,\text{ms}$ ($P_1$) to $10.375\,\text{ms}$ ($P_4$). Serial UART transmission at $115,200\,\text{bps}$ accounts for over 85\% of total latency, while cryptographic computations require less than $1.2\,\text{ms}$. Fig.~\ref{fig:benchmarks}(b) compares FORTIS-ICS against static profiles:
\begin{itemize}
    \item \textit{Fixed AES-128 Baseline:} $9.58\,\text{ms}$ latency, 12.4\% crypto CPU load, zero threat adaptability.
    \item \textit{Fixed AES-256 Baseline:} $10.37\,\text{ms}$ latency, 21.8\% crypto CPU load, high energy overhead.
    \item \textit{FORTIS-ICS (Adaptive):} Operates at $9.72\,\text{ms}$ average latency and 14.1\% crypto CPU load under baseline conditions, achieving a 35.3\% CPU reduction relative to fixed AES-256 while maintaining instant escalation capability.
\end{itemize}

\subsection{Memory Footprint and Core Utilization}
Table~\ref{tab:memory} reports memory footprints across target platforms. The STM32 coprocessor consumes $14.82\,\text{KB}$ of Flash (23.15\%) and $8.25\,\text{KB}$ of SRAM (41.25\%), leaving $11.75\,\text{KB}$ (58.75\%) free for ring buffering and scaling to additional nodes.

\begin{table}[t]
\caption{Firmware Memory Footprints Across System Tiers}
\label{tab:memory}
\centering
\footnotesize
\setlength{\tabcolsep}{2.5pt}
\renewcommand{\arraystretch}{0.92}
\begin{tabular}{@{}lllll@{}}
\toprule
\textbf{Device (Target)} & \textbf{Flash Used} & \textbf{Flash \%} & \textbf{SRAM Used} & \textbf{SRAM \%} \\ \midrule
STM32F103 (Coprocessor)  & 14.82 KB            & 23.15\%           & 8.25 KB            & 41.25\%          \\
TM4C123G (Gateway)       & 28.45 KB            & 11.11\%           & 7.40 KB            & 23.12\%          \\
ESP32 (Edge Node 1)      & 248.60 KB           & 6.07\%            & 22.45 KB           & 4.32\%           \\
Arduino UNO (Edge Node 2)& 14.22 KB            & 44.43\%           & 1.12 KB            & 56.00\%          \\ \bottomrule
\end{tabular}
\end{table}

\begin{figure}[t]
\centering
\includegraphics[width=\columnwidth]{figures/fig5_tamper_detection.png}
\caption{Attack injection dynamics and threat score adaptation: Injected tamper attempts (packets 10--12) and replay attempts (packets 19--20) drive threat score $\Theta$ to 98.0, engaging policy $P_4$. Upon authentic packet arrival, $\Theta$ decays toward baseline.}
\label{fig:tamper_timeline}
\end{figure}

\begin{figure}[t]
\centering
\includegraphics[width=\columnwidth]{figures/fig6_confusion_matrix.png}
\caption{Physical testbed confusion matrix across $N=3,000$ packet trials ($2,500$ authentic, $300$ tampered, and $200$ replayed), showing 100.0\% detection accuracy, zero false authorizations, and ROC AUC of 1.000.}
\label{fig:confusion_matrix}
\end{figure}

\section{Security Analysis and Attack Resilience}

\subsection{Physical Testbed Attack Evaluation}
Fig.~\ref{fig:tamper_timeline} illustrates coprocessor response during attack injection episodes:
\begin{itemize}
    \item \textit{Tamper Window (packets 10--12):} Forged gas values caused HMAC mismatch ($\Delta \neq 0$). The coprocessor rejected frames, escalated threat score $\Theta \gets 98.0$, and engaged policy $P_4$.
    \item \textit{Replay Window (packets 19--20):} Replayed packets with valid historical tags were blocked due to sequence freshness violation ($k \le k_{last}$).
    \item \textit{Autonomous Recovery:} Resumption of authentic traffic induced exponential decay of $\Theta$ back to baseline.
\end{itemize}
As summarized in Fig.~\ref{fig:confusion_matrix}, across all 3,000 trials (2,500 authentic, 300 tampered, 200 replayed), the coprocessor authorized all 2,500 valid packets, dropped all 300 tampered packets, and blocked all 200 replayed packets, yielding 100\% true-positive attack detection with zero false authorizations.

\subsection{Privilege Separation and Key Isolation}
In single-core architectures, an edge node software fault allows adversaries to extract cryptographic keys from memory \cite{Francillon2012}. In FORTIS-ICS, the security coprocessor shares no memory buses or register banks with edge nodes. Even complete firmware compromise of the ESP32 or Arduino UNO cannot extract keys stored on the coprocessor. Session keys ($K_{enc}$) are derived independently via SHA-256 incorporating policy state and version counter $V_{key}$. Compromise of an ephemeral session key exposes only telemetry encrypted under that specific version, preserving forward secrecy \cite{Barker2020}.

\begin{table*}[t]
\caption{Architectural Comparison: FORTIS-ICS vs. Alternative Embedded Security Paradigms}
\label{tab:comparison}
\centering
\footnotesize
\setlength{\tabcolsep}{4pt}
\renewcommand{\arraystretch}{0.92}
\begin{tabular}{@{}lllll@{}}
\toprule
\textbf{Security Metric / Feature} & \textbf{Single-MCU Baseline} & \textbf{Software Enclave (TrustZone)} & \textbf{Dedicated ASIC HSM} & \textbf{FORTIS-ICS (Proposed)} \\ \midrule
Hardware Privilege Separation       & None (Shared Silicon)        & Logical Core Partition               & Separate Silicon Chip       & \textbf{Dedicated Dual-MCU}    \\
Susceptibility to Microarchitectural Leakage & High                & Moderate (Shared Cache/Timing)       & Low                         & \textbf{Negligible (Isolated Bus)} \\
Dynamic Threat-Adaptive Policy      & Static / None                & Rare                                 & Fixed Profiles              & \textbf{Autonomous 4-Tier FSM} \\
Independent Freshness Check         & Application Level Only       & Enclave Managed                      & Storage Only                & \textbf{Per-Node Monotonic Counter} \\
Deterministic Key Derivation        & Static Pre-Shared Keys       & Key Vault Dependent                  & Key Storage Only            & \textbf{Dynamic SHA-256 KDF}   \\
Retrofit Capability on Legacy Fieldbuses & High                    & Low (Requires ARMv8-M)               & Low (Custom PCB Required)   & \textbf{High (UART/RS-485)}    \\
Cryptographic Pipeline Latency      & $1.5\,\text{ms}$             & $4.2\,\text{ms}$                     & $8.5\,\text{ms}$            & \textbf{$9.7\,\text{ms}$ (Total)} \\
BOM Hardware Overhead Cost          & None (\$0)                   & Moderate (\$15--\$25 MCU)            & High (\$10--\$20 Module)    & \textbf{Low ($<\$3$ MCU)}      \\ \bottomrule
\end{tabular}
\end{table*}

\subsection{Architectural Benchmark Comparison}
Table~\ref{tab:comparison} compares FORTIS-ICS with conventional embedded security paradigms. Single-MCU architectures incur zero hardware cost but offer no defense against memory compromise. ARM TrustZone isolates software environments on a single die, yet remains susceptible to shared-cache timing leaks. Dedicated ASIC HSMs add substantial per-node cost. FORTIS-ICS delivers hardware-level privilege separation, threat adaptability, and retrofittable drop-in deployment at minimal BOM cost ($<\$3$).

\section{Industrial Deployment and Practical Limits}
In practical deployments, the UART interfaces map directly to RS-485 differential transceivers (such as MAX485) supporting Modbus RTU fieldbuses spanning up to 1,200 meters. The STM32 coprocessor operates as an in-line cryptographic bump-in-the-wire, validating frames before transceivers drive plant-wide buses. 

Physical enclosure switches connected to coprocessor tamper pins (PC13) trigger instantaneous zeroization of cryptographic keys upon chassis breach. Regarding scaling, with $11.75\,\text{KB}$ of free SRAM, a single coprocessor can maintain independent state tables for up to 32 field nodes under round-robin scheduling, well within typical substation segment limits.

\section{Conclusion}
This paper presented FORTIS-ICS, an embedded security architecture that isolates cryptographic verification on a dedicated ARM Cortex-M3 coprocessor. By physically separating security enforcement from application sensing, FORTIS-ICS neutralizes key-extraction and memory corruption attacks on constrained edge devices. The architecture integrates a constant-time HMAC validator, monotonic freshness counter, dynamic threat scoring engine, and deterministic session key derivation. Physical testbed evaluations across 3,000 packet transmissions verified 100\% detection of false data injection and replay attacks with zero false authorizations, while maintaining a predictable latency envelope ($9.58$--$10.37\,\text{ms}$) and modest memory overhead. Future work will investigate CAN-FD bus transceivers and post-quantum cryptographic primitives.

\section*{Acknowledgment}
The authors thank the Department of Electronics and Communication Engineering, Amrita School of Engineering, Chennai, for providing laboratory facilities and embedded hardware instrumentation.

\balance

\begin{thebibliography}{99}
\footnotesize
\setlength{\itemsep}{0pt plus 0.2pt}
\setlength{\parskip}{0pt}

\bibitem{Atzori2010} L. Atzori, A. Iera, and G. Morabito, ``The Internet of Things: A survey,'' \textit{Comput. Netw.}, vol. 54, no. 15, pp. 2787--2805, 2010.

\bibitem{Miorandi2012} D. Miorandi, S. Sicari, F. De Pellegrini, and I. Chlamtac, ``Internet of things: Vision, applications and research challenges,'' \textit{Ad Hoc Netw.}, vol. 10, no. 7, pp. 1497--1516, 2012.

\bibitem{Sicari2015} S. Sicari, A. Rizzardi, L. A. Grieco, and A. Coen-Porisini, ``Security, privacy and trust in Internet of Things: The road ahead,'' \textit{Comput. Netw.}, vol. 76, pp. 146--164, 2015.

\bibitem{Sridhar2012} S. Sridhar, A. Hahn, and M. Govindarasu, ``Cyber-physical system security for the electric power grid,'' \textit{Proc. IEEE}, vol. 100, no. 1, pp. 210--224, 2012.

\bibitem{Cardenas2008} A. A. Cardenas, S. Amin, and S. Sastry, ``Research challenges for the security of control systems,'' in \textit{Proc. 3rd USENIX Conf. Hot Topics Secur. (HotSec)}, 2008, pp. 1--6.

\bibitem{NIST80082} K. Stouffer, V. Pillitteri, S. Lightman, M. Abrams, and A. Hahn, ``Guide to industrial control systems (ICS) security,'' NIST Special Publication, SP 800-82 Rev. 2, 2015.

\bibitem{Karnouskos2011} S. Karnouskos, ``Stuxnet worm impact on industrial cyber-physical system security,'' in \textit{Proc. 37th Annu. Conf. IEEE Ind. Electron. Soc. (IECON)}, 2011, pp. 4490--4494.

\bibitem{Humayed2017} A. Humayed, J. Lin, F. Li, and B. Wang, ``Cyber-physical systems security: A survey,'' \textit{IEEE Internet Things J.}, vol. 4, no. 6, pp. 1802--1831, 2017.

\bibitem{Liu2011} Y. Liu, P. Ning, and M. K. Reiter, ``False data injection attacks against state estimation in electric power grids,'' \textit{ACM Trans. Inf. Syst. Secur.}, vol. 14, no. 1, pp. 1--33, 2011.

\bibitem{Pasqualetti2013} F. Pasqualetti, F. Dorfler, and F. Bullo, ``Attack detection and identification in cyber-physical systems,'' \textit{IEEE Trans. Autom. Control}, vol. 58, no. 11, pp. 2715--2729, 2013.

\bibitem{Urbina2016} D. I. Urbina, J. A. Giraldo, A. A. Cardenas, N. O. Tippenhauer, J. Valente, M. Mustafa, R. G. Candell, and H. Sandberg, ``Limiting the impact of stealthy attacks on industrial control systems,'' in \textit{Proc. ACM SIGSAC Conf. Comput. Commun. Secur. (CCS)}, 2016, pp. 1092--1105.

\bibitem{Neshenko2019} N. Neshenko, E. Bou-Harb, J. Crichigno, G. Kaddoum, and N. Ghani, ``Demystifying IoT security: An exhaustive survey on vulnerabilities, attacks, and countermeasure techniques,'' \textit{IEEE Commun. Surv. Tutorials}, vol. 21, no. 3, pp. 2102--2133, 2019.

\bibitem{Sharma2018} V. Sharma, I. You, D. N. K. Jayakody, W. H. S. M. Gunathilaka, and F. Ahamed, ``Security requirements and challenges for IoT-enabled industrial environments,'' \textit{IEEE Commun. Mag.}, vol. 56, no. 11, pp. 120--127, 2018.

\bibitem{FIPS197} National Institute of Standards and Technology (NIST), ``Advanced Encryption Standard (AES),'' Federal Information Processing Standards Publication (FIPS PUB 197), Nov. 2001.

\bibitem{Krawczyk1997} H. Krawczyk, M. Bellare, and R. Canetti, ``HMAC: Keyed-hashing for message authentication,'' Internet Engineering Task Force (IETF), RFC 2104, Feb. 1997.

\bibitem{IEC62443} International Electrotechnical Commission, ``Security for industrial automation and control systems - Part 4-2: Technical security requirements for IACS components,'' IEC Standard 62443-4-2, 2019.

\bibitem{Stallings2017} W. Stallings, \textit{Cryptography and Network Security: Principles and Practice}, 7th ed. Boston, MA: Pearson, 2017.

\bibitem{Francillon2012} A. Francillon, Q. Nguyen, G. Tsudik, and E. Wachsmann, ``SMART: Secure and minimal architecture for (establishing a dynamic) root of trust,'' in \textit{Proc. Netw. Distrib. Syst. Secur. Symp. (NDSS)}, 2012.

\bibitem{Noorman2013} J. Noorman, P. Agten, W. Daniels, R. Strackx, A. Van Herrewege, C. Huygens, B. Preneel, I. Verbauwhede, and F. Piessens, ``Sancus: Low-cost trustworthy extensible networked devices with a zero-software trusted computing base,'' in \textit{Proc. 22nd USENIX Secur. Symp.}, 2013, pp. 479--494.

\bibitem{Deogirikar2017} J. Deogirikar and A. Vidhate, ``Security attacks in IoT: A survey,'' in \textit{Proc. Int. Conf. I-SMAC (IoT in Social, Mobile, Analytics and Cloud)}, 2017, pp. 32--37.

\bibitem{Barker2020} E. Barker, ``Recommendation for Key Management: Part 1---General,'' NIST Special Publication, SP 800-57 Part 1 Rev. 5, 2020.

\bibitem{Thakor2021} V. A. Thakor, M. A. Razzaque, and M. R. A. Khandaker, ``Lightweight cryptography for Internet of Things: A survey,'' \textit{IEEE Access}, vol. 9, pp. 28166--28186, 2021.

\bibitem{Lin2021} C. Lin, B. Yu, Y. Yang, H. Xu, Y. Zhao, and X. Deng, ``Adaptive security architecture for industrial IoT edge computing,'' \textit{IEEE Internet Things J.}, vol. 8, no. 18, pp. 14210--14223, 2021.

\bibitem{Mosenia2016} A. Mosenia and N. K. Jha, ``A comprehensive study of security of internet-of-things,'' \textit{IEEE Trans. Emerg. Sel. Topics Circuits Syst.}, vol. 6, no. 4, pp. 528--540, 2016.

\bibitem{Teixeira2015} A. Teixeira, I. Shames, H. Sandberg, and K. H. Johansson, ``A secure control framework for resource-limited adversaries,'' \textit{Automatica}, vol. 51, pp. 135--148, 2015.

\bibitem{Giraldo2017} J. Giraldo, E. Sarkar, A. A. Cardenas, M. Maniatakos, and M. Kantarcioglu, ``Security and privacy in cyber-physical systems: A survey of surveys,'' \textit{IEEE Des. Test}, vol. 34, no. 4, pp. 7--17, 2017.

\bibitem{Koeberl2014} P. Koeberl, S. Schulz, A.-R. Sadeghi, and V. Varadharajan, ``TrustLite: A hardware-enforced security architecture for tiny embedded devices,'' in \textit{Proc. 9th ACM Eur. Conf. Comput. Syst. (EuroSys)}, 2014, pp. 1--14.

\bibitem{Eldefrawy2012} K. Eldefrawy, G. Tsudik, A. Francillon, and D. Perito, ``SMAN: Secure and minimal architecture for network-isolated devices,'' in \textit{Proc. Conf. RFID Secur. (RFIDSec)}, 2012, pp. 1--15.

\bibitem{Wolf2004} M. Wolf, A. Weimerskirch, and C. Paar, ``Security in automotive bus systems,'' in \textit{Proc. Workshop Embed. Secur. Cars (ESCAR)}, 2004, pp. 1--12.

\bibitem{DiPietro2014} R. Di Pietro, S. Guarino, N. V. Verde, and J. Domingo-Ferrer, ``Security in wireless sensor networks: An overview,'' \textit{Comput. Commun.}, vol. 37, pp. 1--14, 2014.

\bibitem{Fritz2018} M. Fritz, C. Brenner, and K. Posch, ``Lightweight hardware-assisted security for industrial edge devices,'' \textit{IEEE Trans. Ind. Inform.}, vol. 14, no. 8, pp. 3678--3688, 2018.

\bibitem{Regenscheid2018} A. Regenscheid, ``Platform firmware resiliency guidelines,'' NIST Special Publication, SP 800-193, May 2018.

\bibitem{Dinu2015} D. Dinu, P. Le Corre, R. Xu, and B. Preneel, ``FELICS - Fair evaluation of lightweight cryptographic systems,'' in \textit{Proc. Workshop Lightweight Cryptogr. Secur. Privacy (LightSec)}, 2015, pp. 1--16.

\bibitem{Dworkin2001} M. Dworkin, ``Recommendation for block cipher modes of operation: Methods and techniques,'' NIST Special Publication, SP 800-38A, 2001.

\bibitem{Barker2019} E. Barker and A. Roginsky, ``Transitioning the use of cryptographic algorithms and key lengths,'' NIST Special Publication, SP 800-131A Rev. 2, 2019.

\bibitem{ST_STM32F1} STMicroelectronics, ``STM32F103x8, STM32F103xB Medium-density performance line ARM-based 32-bit MCU Datasheet,'' DocID 13587 Rev. 17, 2015.

\bibitem{Texas_TM4C} Texas Instruments Inc., ``Tiva C Series TM4C123GH6PM Microcontroller Data Sheet,'' Publication DS-TM4C123GH6PM-15842.2741, 2014.

\bibitem{ARM_mbedTLS} Arm Limited, ``Mbed TLS: An open source, portable, easy to use, readable and flexible SSL library,'' Reference Manual, v2.28.0, 2021.

\bibitem{Daemen2002} J. Daemen and V. Rijmen, \textit{The Design of Advanced Encryption Standard (AES)}. Secaucus, NJ: Springer-Verlag, 2002.

\end{thebibliography}

\end{document}
"""

with open('fortis_ics_ieee_conference_paper.tex', 'w', encoding='utf-8') as f:
    f.write(tex_content)

with open('paper_main/fortis_ics_ieee_conference_paper.tex', 'w', encoding='utf-8') as f:
    f.write(tex_content)

print("Successfully written fortis_ics_ieee_conference_paper.tex to root and paper_main/")
