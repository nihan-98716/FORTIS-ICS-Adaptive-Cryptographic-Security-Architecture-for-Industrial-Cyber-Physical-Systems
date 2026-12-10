import re

with open('fortis_ics_ieee_conference_paper.tex', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Environment matching
begins = re.findall(r'\\begin\{([^}]+)\}', text)
ends = re.findall(r'\\end\{([^}]+)\}', text)

print('Total \\begin:', len(begins))
print('Total \\end:  ', len(ends))

env_stack = []
for line_no, line in enumerate(text.splitlines(), 1):
    for m in re.finditer(r'\\(begin|end)\{([^}]+)\}', line):
        cmd, env = m.group(1), m.group(2)
        if cmd == 'begin':
            env_stack.append((env, line_no))
        else:
            if not env_stack:
                print(f'Error: Unmatched \\end{{{env}}} at line {line_no}')
            else:
                last_env, start_line = env_stack.pop()
                if last_env != env:
                    print(f'Error: Mismatched \\begin{{{last_env}}} (line {start_line}) and \\end{{{env}}} (line {line_no})')

if env_stack:
    for env, line_no in env_stack:
        print(f'Error: Unclosed \\begin{{{env}}} from line {line_no}')
else:
    print('PASS: All environments perfectly matched and closed!')

# 2. Math mode balance ($ count)
# Strip comments first
text_no_comments = re.sub(r'(?<!\\)%.*$', '', text, flags=re.MULTILINE)
dollars = text_no_comments.count('$')
print(f'Total $ tokens: {dollars} (Even: {dollars % 2 == 0})')

# 3. Check labels and refs
labels = set(re.findall(r'\\label\{([^}]+)\}', text))
refs = set(re.findall(r'\\ref\{([^}]+)\}', text))
print(f'Total labels: {len(labels)}, Total refs: {len(refs)}')
missing_labels = refs - labels
if missing_labels:
    print(f'Error: Missing labels for refs: {missing_labels}')
else:
    print('PASS: All \\ref targets exist in \\label definitions!')

# 4. Check citations and bibitems
citations = set()
for m in re.finditer(r'\\cite\{([^}]+)\}', text):
    for k in m.group(1).split(','):
        citations.add(k.strip())
bibitems = set(re.findall(r'\\bibitem\{([^}]+)\}', text))
print(f'Citations: {len(citations)}, Bibitems: {len(bibitems)}')
if citations == bibitems:
    print('PASS: Perfect 100% 1:1 bidirectional mapping between citations and bibitems!')
else:
    print('Mismatch:', citations ^ bibitems)
