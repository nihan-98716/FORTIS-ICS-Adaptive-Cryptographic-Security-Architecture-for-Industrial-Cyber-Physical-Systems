import re

with open('generate_perfect_paper_figures_v3.py', 'r', encoding='utf-8') as f:
    v3_code = f.read()

with open('generate_perfect_paper_figures_v2.py', 'r', encoding='utf-8') as f:
    v2_code = f.read()

fig4_match = re.search(r'def generate_fig4_benchmarks\(.*?\n(?=def generate_fig5|\Z)', v2_code, re.DOTALL)
fig6_match = re.search(r'def generate_fig6_confusion_matrix\(.*?\n(?=if __name__|\Z)', v2_code, re.DOTALL)

fig4_code = fig4_match.group(0)
fig6_code = fig6_match.group(0)

idx = v3_code.rfind('if __name__ ==')
v3_part = v3_code[:idx]

old_id = 'fe671480-9a54-4596-b0dd-7a1534498e44'
new_id = '4b247f13-d850-47ea-8a59-e8593dc7aae2'

v3_part = v3_part.replace(old_id, new_id)
fig4_code = fig4_code.replace(old_id, new_id)
fig6_code = fig6_code.replace(old_id, new_id)

main_block = '''
if __name__ == '__main__':
    generate_fig1_architecture()
    generate_fig2_decision_ordering()
    generate_fig3_fsm_and_kdf()
    generate_fig4_benchmarks()
    generate_fig5_attack_timeline()
    generate_fig6_confusion_matrix()
    print("All 6 IEEE publication figures successfully generated.")
'''

with open('generate_paper_figures.py', 'w', encoding='utf-8') as f:
    f.write(v3_part + '\n' + fig4_code + '\n' + fig6_code + '\n' + main_block)

print("generate_paper_figures.py written successfully!")
