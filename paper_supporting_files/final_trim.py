with open('fortis_ics_ieee_conference_paper.tex', 'r', encoding='utf-8') as f:
    text = f.read()

text = text.replace(
    'In single-core architectures, an edge node software fault allows adversaries to extract cryptographic keys from memory \\cite{Francillon2012}. In FORTIS-ICS, the security coprocessor shares no memory buses or register banks with edge nodes. Even complete firmware compromise of the ESP32 or Arduino UNO cannot extract keys stored on the coprocessor.',
    'In single-core architectures, edge software faults allow adversaries to extract cryptographic keys from memory \\cite{Francillon2012}. In FORTIS-ICS, the security coprocessor shares no memory buses or registers with edge nodes; firmware compromise of the ESP32 or Arduino UNO cannot extract keys from the coprocessor.'
)

text = text.replace(
    'In practical deployments, the UART interfaces map directly to RS-485 differential transceivers (such as MAX485) supporting Modbus RTU fieldbuses spanning up to 1,200 meters. The STM32 coprocessor operates as an in-line cryptographic bump-in-the-wire, validating frames before transceivers drive plant-wide buses.',
    'In field deployments, UART interfaces map directly to RS-485 transceivers (such as MAX485) supporting Modbus RTU fieldbuses up to 1,200 meters. The coprocessor operates as an in-line bump-in-the-wire, validating frames before transceivers drive plant buses.'
)

with open('fortis_ics_ieee_conference_paper.tex', 'w', encoding='utf-8') as f:
    f.write(text)

with open('paper_main/fortis_ics_ieee_conference_paper.tex', 'w', encoding='utf-8') as f:
    f.write(text)

print('Final 16 words trimmed successfully.')
