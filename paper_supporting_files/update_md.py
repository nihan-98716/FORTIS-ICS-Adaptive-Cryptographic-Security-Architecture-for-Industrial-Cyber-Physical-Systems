import re

with open(r'C:\Users\ASUS\.gemini\antigravity\brain\fe671480-9a54-4596-b0dd-7a1534498e44\FORTIS_ICS_IEEE_Conference_Paper.md', 'r', encoding='utf-8') as f:
    md_text = f.read()

# Update conversation ID
old_cid = 'fe671480-9a54-4596-b0dd-7a1534498e44'
new_cid = '4b247f13-d850-47ea-8a59-e8593dc7aae2'
md_text = md_text.replace(old_cid, new_cid)

# Update authors block if needed
author_old = '''**M Nihan Anoop**, **Kailash Kumar**, and **Faculty Advisor**  
*Department of Electronics and Communication Engineering, Amrita School of Engineering, Amrita Vishwa Vidyapeetham, Chennai, India*  
Contact: 
ihananoop2020@gmail.com, kailashkumar@ch.amrita.edu'''

author_new = '''**Kailash Kumar** (Roll No: CH.EN.U4CCE24012), **M Nihan Anoop** (Roll No: CH.EN.U4CCE24016), and **Faculty Advisor**  
*Department of Computer and Communication Engineering, Amrita School of Engineering, Amrita Vishwa Vidyapeetham, Chennai, India*  
Contact: kailashkumar@ch.amrita.edu, 
ihananoop2020@gmail.com, dvisor@ch.amrita.edu'''

if author_old in md_text:
    md_text = md_text.replace(author_old, author_new)
    print('Author block updated.')
else:
    print('Author block not found directly, checking regex...')

print('Length of updated md:', len(md_text))
