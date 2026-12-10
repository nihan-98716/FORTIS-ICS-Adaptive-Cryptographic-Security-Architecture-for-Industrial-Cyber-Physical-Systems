with open('fortis_ics_ieee_conference_paper.tex', 'r', encoding='utf-8') as f:
    text = f.read()

text = text.replace(
    'Modern fieldbuses continue to transmit unauthenticated process variables over serial lines, exposing plants to spoofing and tampering',
    'Modern fieldbuses transmit unauthenticated process variables over serial lines, exposing plants to spoofing and tampering'
)
text = text.replace(
    'Urbina et al. \\cite{Urbina2016} and Teixeira et al. \\cite{Teixeira2015} demonstrated that physics-based anomaly detectors struggle to isolate replayed sensor signals when plant dynamics fluctuate.',
    'Urbina et al. \\cite{Urbina2016} and Teixeira et al. \\cite{Teixeira2015} showed that physics-based anomaly detectors struggle to isolate replayed sensor signals during plant fluctuations.'
)
text = text.replace(
    'Eldefrawy et al. \\cite{Eldefrawy2012} developed attestation architectures for network-isolated devices, while SecOC architectures use hardware security modules to authenticate automotive CAN frames \\cite{Wolf2004}.',
    'Eldefrawy et al. \\cite{Eldefrawy2012} developed attestation for isolated devices, while SecOC uses hardware security modules to authenticate CAN frames \\cite{Wolf2004}.'
)
text = text.replace(
    'Di Pietro et al. \\cite{DiPietro2014} analyzed sensor network vulnerabilities, noting single-core exposure to memory tampering.',
    'Di Pietro et al. \\cite{DiPietro2014} noted single-core sensor vulnerabilities to memory tampering.'
)
text = text.replace(
    'Regenscheid \\cite{Regenscheid2018} recommended hardware-isolated engines to resist unauthorized firmware modification.',
    'Regenscheid \\cite{Regenscheid2018} recommended hardware-isolated engines to resist firmware modification.'
)
text = text.replace(
    'NIST guidelines (SP 800-38A \\cite{Dworkin2001}, SP 800-57 \\cite{Barker2020}, SP 800-131A \\cite{Barker2019}) advise periodic key rotation to limit ciphertext exposure. FORTIS-ICS links real-time threat evaluation directly to deterministic key derivation on an isolated coprocessor.',
    'NIST guidelines (SP 800-38A \\cite{Dworkin2001}, SP 800-57 \\cite{Barker2020}, SP 800-131A \\cite{Barker2019}) advise key rotation to limit ciphertext volume. FORTIS-ICS links threat evaluation to deterministic key derivation on an isolated coprocessor.'
)
text = text.replace(
    'Legacy industrial protocols (such as Modbus, DNP3, and CAN) lack native cryptographic authentication, sequence freshness indicators, or payload encryption, relying entirely on perimeter firewalls \\cite{Cardenas2008, NIST80082}.',
    'Legacy protocols (Modbus, DNP3, and CAN) lack native authentication, sequence freshness indicators, or payload encryption, relying on perimeter firewalls \\cite{Cardenas2008, NIST80082}.'
)
text = text.replace(
    'Unmitigated, these attacks cause equipment damage, unscheduled shutdowns, and life-safety hazards \\cite{Neshenko2019, Sharma2018}.',
    'Unmitigated, these attacks cause equipment damage, shutdowns, and life-safety hazards \\cite{Neshenko2019, Sharma2018}.'
)

with open('fortis_ics_ieee_conference_paper.tex', 'w', encoding='utf-8') as f:
    f.write(text)

with open('paper_main/fortis_ics_ieee_conference_paper.tex', 'w', encoding='utf-8') as f:
    f.write(text)

print('Micro-trims applied successfully.')
