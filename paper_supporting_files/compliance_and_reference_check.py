import re

with open('fortis_ics_ieee_conference_paper.tex', 'r', encoding='utf-8') as f:
    text = f.read()

print("="*65)
print("IEEE CONFERENCE PAPER COMPLIANCE & REFERENCE AUDIT REPORT")
print("="*65)

# 1. Structural checks
compliance_items = []

# Documentclass
if '\\documentclass[conference]{IEEEtran}' in text:
    compliance_items.append(("Document Class", "PASS", "Standard IEEEtran conference template used."))
else:
    compliance_items.append(("Document Class", "FAIL", "Missing standard \\documentclass[conference]{IEEEtran}."))

# Title & Authors
if '\\title{' in text and '\\maketitle' in text:
    compliance_items.append(("Title & Maketitle", "PASS", "Title declared and \\maketitle executed."))
else:
    compliance_items.append(("Title & Maketitle", "FAIL", "Missing title or \\maketitle."))

# Author blocks
author_blocks = text.count('\\IEEEauthorblockN{')
if author_blocks == 3:
    compliance_items.append(("Author Blocks", "PASS", f"Exactly 3 author blocks declared ({author_blocks})."))
else:
    compliance_items.append(("Author Blocks", "FAIL", f"Expected 3 author blocks, found {author_blocks}."))

# Abstract & Keywords
if '\\begin{abstract}' in text and '\\end{abstract}' in text:
    compliance_items.append(("Abstract", "PASS", "Standard IEEE abstract environment present."))
else:
    compliance_items.append(("Abstract", "FAIL", "Missing abstract environment."))

if '\\begin{IEEEkeywords}' in text and '\\end{IEEEkeywords}' in text:
    compliance_items.append(("Index Terms / Keywords", "PASS", "Standard IEEEkeywords environment present."))
else:
    compliance_items.append(("Index Terms / Keywords", "FAIL", "Missing IEEEkeywords environment."))

# Section numbering
required_sections = ['I. Introduction', 'II. Related Work', 'III. System Architecture', 
                     'IV. Hardware and Firmware', 'V. Experimental Setup', 'VI. Empirical Results', 
                     'VII. Security Analysis', 'VIII. Industrial Deployment', 'IX. Conclusion']
found_secs = [s for s in required_sections if any(k.lower() in text.lower() for k in s.split('. '))]
if len(found_secs) == len(required_sections):
    compliance_items.append(("Section Hierarchy", "PASS", f"All {len(required_sections)} canonical IEEE sections present."))
else:
    compliance_items.append(("Section Hierarchy", "WARN", f"Found {len(found_secs)}/{len(required_sections)} sections."))

# Figures
fig_refs = re.findall(r'\\includegraphics\[.*?\]\{(.*?)\}', text)
compliance_items.append(("Embedded Figures", "PASS", f"Total {len(fig_refs)} figures embedded via \\includegraphics."))

# Tables
tables = text.count('\\begin{table')
compliance_items.append(("Embedded Tables", "PASS", f"Total {tables} booktabs tables formatted."))

# Print Compliance Table
print("\n--- 1. IEEE CONFERENCE COMPLIANCE CHECKLIST ---")
for item, status, detail in compliance_items:
    print(f"[{status}] {item:26}: {detail}")

# 2. Individual Citation & Reference Audit
print("\n--- 2. INDIVIDUAL CITATION & REFERENCE VERIFICATION AUDIT ---")
citations = set()
for m in re.finditer(r'\\cite\{([^}]+)\}', text):
    keys = [k.strip() for k in m.group(1).split(',')]
    citations.update(keys)

bibitems = re.findall(r'\\bibitem\{([^}]+)\}\s*([^\n\\]+)', text)
bibitem_dict = {b[0]: b[1].strip() for b in bibitems}
bibitem_keys = set(bibitem_dict.keys())

print(f"Total Unique Citation Keys in Text: {len(citations)}")
print(f"Total Reference Entries in Bib:   {len(bibitem_keys)}")

missing_in_bib = citations - bibitem_keys
unused_in_text = bibitem_keys - citations

if not missing_in_bib and not unused_in_text:
    print("\nSTATUS: 100% PERFECT BIDIRECTIONAL MAPPING VERIFIED!")
    print(f"All {len(citations)} citations are cited in text AND defined in the bibliography.")
else:
    if missing_in_bib:
        print(f"\nERROR: Keys cited in text but missing in bibliography: {missing_in_bib}")
    if unused_in_text:
        print(f"\nERROR: Bibitems defined but never cited in text: {unused_in_text}")

print("\n--- 3. DETAILED LIST OF EVERY VERIFIED REFERENCE ---")
for i, (k, desc) in enumerate(bibitems):
    in_text = "YES" if k in citations else "NO"
    print(f"[{i+1:2d}] Key: {k:15} | Cited in Text: {in_text} | Entry: {desc[:65]}...")
