import re

with open('fortis_ics_ieee_conference_paper.tex', 'r', encoding='utf-8') as f:
    text = f.read()

bib_match = re.search(r'\\begin\{thebibliography\}\{00\}(.*?)\\end\{thebibliography\}', text, re.DOTALL)
bib_text = bib_match.group(1)
items = re.findall(r'\\bibitem\{([^}]+)\}\s*(.*?)(?=\\bibitem|\Z)', bib_text, re.DOTALL)

for i, (k, v) in enumerate(items):
    v_clean = ' '.join(v.split())
    # find citations in text
    contexts = []
    for m in re.finditer(r'([^.\n]*?\\cite\{[^}]*?' + re.escape(k) + r'[^}]*?\}[^.\n]*?\.)', text):
        c_text = ' '.join(m.group(1).split())
        contexts.append(c_text[:120])
    
    ctx = contexts[0] if contexts else "NO CONTEXT FOUND"
    print(f'[{i+1:2d}] KEY: {k}')
    print(f'     BIB: {v_clean}')
    print(f'     CTX: {ctx}')
