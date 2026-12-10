import re

def check_file(filename, cutoff_heading):
    print(f"--- Checking {filename} ---")
    with open(filename, 'r', encoding='utf-8') as f:
        text = f.read()

    pos = text.find(cutoff_heading)
    body = text[:pos] if pos != -1 else text

    # Check for em-dashes
    em_dashes = re.findall(r'[^\w\d\-]—[^\w\d\-]|---\s', body)
    # Filter out markdown horizontal rules (which are line-start ---)
    em_dashes_filtered = [d for d in em_dashes if not d.strip() == '---']
    print('Em-dashes in body:', len(em_dashes_filtered))

    stock_words = ['crucial', 'delve', 'showcase', 'testament', 'underscore', 'paramount', 'pivotal', 
                   'tapestry', 'landscape', 'at its core', 'not only', 'sheds light', 'plays a key role',
                   'furthermore', 'moreover', 'comprehensive', 'it is worth noting']
    for w in stock_words:
        matches = len(re.findall(r'\b' + re.escape(w) + r'\b', body, re.IGNORECASE))
        if matches > 0:
            print(f'Stock phrase "{w}": {matches} occurrences')

    robust_matches = re.findall(r'.{0,30}robust.{0,30}', body, re.IGNORECASE)
    print('Robust occurrences:', robust_matches)

check_file('fortis_ics_ieee_conference_paper.tex', r'\begin{thebibliography}')
check_file(r'C:\Users\ASUS\.gemini\antigravity\brain\fe671480-9a54-4596-b0dd-7a1534498e44\FORTIS_ICS_IEEE_Conference_Paper.md', '## References')
