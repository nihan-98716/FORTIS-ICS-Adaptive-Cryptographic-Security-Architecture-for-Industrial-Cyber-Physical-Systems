with open('fortis_ics_ieee_conference_paper.tex', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Tighten Introduction contributions slightly
old_intro_contrib = r"""This paper delivers four contributions:
\begin{enumerate}
    \item \textit{Hardware-Isolated Verification Architecture:} Physical decoupling of cryptographic verification from application sensing, preventing edge-core compromises from exposing master secrets.
    \item \textit{Adaptive Threat Scoring:} An autonomous coprocessor engine computing threat index $\Theta \in [0, 100]$ across timing jitter, memory pressure, signal volatility, and error history to steer four security policies.
    \item \textit{Deterministic Lightweight KDF:} Synchronized session-key derivation via SHA-256 without multi-round handshakes.
    \item \textit{Empirical Testbed Validation:} Physical benchmarking across 3,000 packet transmissions under active FDI and replay attacks, demonstrating 100\% attack rejection within a $9.58$--$10.37\,\text{ms}$ latency envelope.
\end{enumerate}"""

new_intro_contrib = r"""Our primary contributions are:
\begin{enumerate}
    \item \textit{Hardware Isolation:} Physical decoupling of security checks on a dedicated coprocessor, preventing edge-core exploitation from revealing master keys.
    \item \textit{Adaptive Threat Scoring:} An autonomous coprocessor engine evaluating $\Theta \in [0, 100]$ to steer four dynamic security policies.
    \item \textit{Deterministic KDF:} Synchronized ephemeral key derivation via SHA-256 without multi-round handshakes.
    \item \textit{Empirical Validation:} Physical benchmarking across 3,000 trials under active FDI and replay attacks, confirming 100\% attack rejection within a $9.58$--$10.37\,\text{ms}$ latency envelope.
\end{enumerate}"""

text = text.replace(old_intro_contrib, new_intro_contrib)

# 2. Tighten Section III pipeline stages
old_stages = r"""\begin{enumerate}
    \item \textit{Structure Validation:} Syntax delimiter verification on incoming \texttt{VERIFY} frames to check node identifier ($\text{Node} \in \{\mathtt{MAIN\_01}, \mathtt{UNO\_01}\}$), sequence number, and 64-character hexadecimal HMAC string.
    \item \textit{Constant-Time HMAC Authentication:} Expected tag $\tau' = \text{HMAC-SHA256}(K_{node}, \mathcal{M})$ computation using pre-shared key $K_{node}$, followed by constant-time verification:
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
    Stale counters trigger immediate packet discard, threat escalation ($\Theta \gets 98$), and policy transition without advancing $k_{last}$.
    \item \textit{Dynamic Threat Quantification:} Multi-parameter threat calculation $\Theta \in [0, 100]$:
    \begin{equation}
    \Theta = w_T \cdot \delta_T + w_{\mu} \cdot \delta_{\mu} + w_{\sigma} \cdot \delta_{\sigma} + w_{\epsilon} \cdot \mathcal{E}_{comm},
    \end{equation}
    with weights $w_T = 0.30$, $w_{\mu} = 0.20$, $w_{\sigma} = 0.25$, and $w_{\epsilon} = 0.25$. Active attacks force $\Theta \gets 100$.
    \item \textit{Adaptive Policy Selection:} Threat score $\Theta$ selects one of four policies ($P_1$--$P_4$, Table~\ref{tab:policies}).
    \item \textit{Authorization and Forwarding:} The coprocessor transmits a structured \texttt{SECURITY} decision to the node. Upon authorization, the node derives session key $K_{enc}$, encrypts payload with AES, and dispatches the protected \texttt{ENC} frame through the coprocessor to the TM4C gateway.
\end{enumerate}"""

new_stages = r"""\begin{enumerate}
    \item \textit{Structure Validation:} Syntax parsing of incoming \texttt{VERIFY} frames to check node ID ($\text{Node} \in \{\mathtt{MAIN\_01}, \mathtt{UNO\_01}\}$), sequence counter, and 64-character hex HMAC string. Malformed frames drop immediately.
    \item \textit{Constant-Time HMAC Authentication:} Expected tag $\tau' = \text{HMAC-SHA256}(K_{node}, \mathcal{M})$ computation using pre-shared key $K_{node}$, verified in constant time:
    \begin{equation}
    \Delta(\tau, \tau') = \bigvee_{i=0}^{31} \big(\tau[i] \oplus \tau'[i]\big).
    \end{equation}
    If $\Delta \neq 0$, the frame drops, $\Theta \gets 98$, and policy sets to \texttt{PARANOID}.
    \item \textit{Monotonic Sequence Freshness:} Sequence counter $k$ verification:
    \begin{equation}
    \text{Freshness}(k) = \begin{cases} 
    \text{VALID}, & \text{if } k > k_{last}[\text{Node}] \\ 
    \text{REPLAY}, & \text{if } k \le k_{last}[\text{Node}].
    \end{cases}
    \end{equation}
    Stale counters ($k \le k_{last}$) trigger discard and escalation ($\Theta \gets 98$) without advancing $k_{last}$.
    \item \textit{Dynamic Threat Quantification:} Multi-parameter threat calculation:
    \begin{equation}
    \Theta = w_T \cdot \delta_T + w_{\mu} \cdot \delta_{\mu} + w_{\sigma} \cdot \delta_{\sigma} + w_{\epsilon} \cdot \mathcal{E}_{comm},
    \end{equation}
    with weights $w_T = 0.30$, $w_{\mu} = 0.20$, $w_{\sigma} = 0.25$, and $w_{\epsilon} = 0.25$. Active attacks force $\Theta \gets 100$.
    \item \textit{Adaptive Policy Selection:} Threat score $\Theta$ selects policies $P_1$--$P_4$ (Table~\ref{tab:policies}).
    \item \textit{Authorization and Forwarding:} The coprocessor signals authorization, prompting the edge node to derive $K_{enc}$, encrypt the payload via AES, and transmit the protected \texttt{ENC} frame through the coprocessor to the TM4C gateway.
\end{enumerate}"""

text = text.replace(old_stages, new_stages)

# 3. Tighten Security Analysis attack bullets
old_sec_bullets = r"""\begin{itemize}
    \item \textit{Tamper Window (packets 10--12):} Forged gas values caused HMAC mismatch ($\Delta \neq 0$). The coprocessor rejected frames, escalated threat score $\Theta \gets 98.0$, and engaged policy $P_4$.
    \item \textit{Replay Window (packets 19--20):} Replayed packets with valid historical tags were blocked due to sequence freshness violation ($k \le k_{last}$).
    \item \textit{Autonomous Recovery:} Resumption of authentic traffic induced exponential decay of $\Theta$ back to baseline.
\end{itemize}
As summarized in Fig.~\ref{fig:confusion_matrix}, across all 3,000 trials (2,500 authentic, 300 tampered, 200 replayed), the coprocessor authorized all 2,500 valid packets, dropped all 300 tampered packets, and blocked all 200 replayed packets, yielding 100\% true-positive attack detection with zero false authorizations."""

new_sec_bullets = r"""\begin{itemize}
    \item \textit{Tamper Episodes (packets 10--12):} Forged sensor payloads induced HMAC mismatch ($\Delta \neq 0$). The coprocessor discarded frames, raised $\Theta \gets 98.0$, and engaged $P_4$.
    \item \textit{Replay Episodes (packets 19--20):} Replayed frames with valid historical tags were rejected via freshness checking ($k \le k_{last}$).
    \item \textit{Autonomous Recovery:} Normal traffic arrival decayed $\Theta$ back to baseline.
\end{itemize}
As shown in Fig.~\ref{fig:confusion_matrix}, across all 3,000 trials (2,500 authentic, 300 tampered, 200 replayed), the coprocessor achieved 100\% true-positive attack rejection with zero false authorizations."""

text = text.replace(old_sec_bullets, new_sec_bullets)

with open('fortis_ics_ieee_conference_paper.tex', 'w', encoding='utf-8') as f:
    f.write(text)

with open('paper_main/fortis_ics_ieee_conference_paper.tex', 'w', encoding='utf-8') as f:
    f.write(text)

print('Applied targeted precision trims.')
