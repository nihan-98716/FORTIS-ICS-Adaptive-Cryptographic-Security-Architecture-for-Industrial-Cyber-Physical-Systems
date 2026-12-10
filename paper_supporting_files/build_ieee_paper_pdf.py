import os
import re
import subprocess
import shutil
import pymupdf as fitz

def generate_pdf():
    # 1. Read pandoc generated html
    with open('pandoc_test.html', 'r', encoding='utf-8') as f:
        raw_html = f.read()

    # 2. Extract Title and Authors
    title_match = re.search(r'<h1[^>]*>(.*?)</h1>', raw_html, re.DOTALL)
    title_text = title_match.group(1).replace('\n', ' ').strip() if title_match else ''

    # Extract 3 author blocks
    author_matches = re.findall(r'<p><strong>(.*?)</strong><br />(.*?)<code>(.*?)</code></p>', raw_html, re.DOTALL)

    authors_html = '<div class="authors-container">'
    for a in author_matches[:3]:
        name = a[0].strip()
        affil = a[1].replace('<br />', '<br>').strip()
        email = a[2].strip()
        authors_html += f'''
        <div class="author-block">
            <div class="author-name">{name}</div>
            <div class="author-affil">{affil}</div>
            <div class="author-email">{email}</div>
        </div>'''
    authors_html += '</div>'

    # Extract body after the author blocks (after the first <hr />)
    hr_pos = raw_html.find('<hr />')
    if hr_pos != -1:
        body_content = raw_html[hr_pos + 6:]
    else:
        body_content = raw_html

    # Convert image paths to absolute file:// URLs so Edge loads them properly
    fig_dir = os.path.abspath('figures').replace('\\', '/')
    body_content = re.sub(r'src="figures/(.*?)"', f'src="file:///{fig_dir}/\\1"', body_content)
    body_content = re.sub(r'src="(fig.*?)"', f'src="file:///{fig_dir}/\\1"', body_content)

    # Strip local file links to keep prose purely formal and academic
    body_content = re.sub(r'\s*\(\s*<a href="file:///[^"]*">.*?</a>(?:\s+and\s+<a href="file:///[^"]*">.*?</a>)?\s*\)', '', body_content)
    body_content = re.sub(r'<a href="file:///[^"]*">(.*?)</a>', r'\1', body_content)

    # Style abstract block
    body_content = re.sub(
        r'<h2 id="abstract">Abstract</h2>\s*<p>(.*?)</p>',
        r'<div class="abstract-box"><p class="abstract-p"><span class="abstract-label">Abstract—</span>\1</p></div>',
        body_content,
        flags=re.DOTALL
    )

    # Style index terms
    body_content = re.sub(
        r'<p><strong>Index Terms:</strong>\s*(.*?)</p>',
        r'<div class="index-terms-box"><p class="abstract-p"><span class="index-terms-label">Index Terms—</span>\1</p></div>',
        body_content,
        flags=re.DOTALL
    )

    # Break long F_trans frame equation into multi-line aligned block
    pos = body_content.find('ENC|1.0|')
    if pos != -1:
        s_start = body_content.rfind('<span', 0, pos)
        s_end = body_content.find('</span>', pos) + 7
        aligned_block = '''<span class="math display">\\[\\begin{aligned}[t]
\\mathcal{F}_{trans} = & \\;\\mathtt{"ENC|1.0|"} \\parallel \\text{Node} \\parallel \\mathtt{"|POLICY="} \\parallel \\text{Str}(P_i) \\\\
& \\parallel \\mathtt{"|ALG="} \\parallel \\text{Alg} \\parallel \\mathtt{"|KEYVER="} \\parallel V_{key} \\\\
& \\parallel \\mathtt{"|IV="} \\parallel \\text{Hex}(IV) \\parallel \\mathtt{"|DATA="} \\parallel \\text{Hex}(\\mathcal{C}) \\\\
& \\parallel \\mathtt{"|HMAC="} \\parallel \\text{Hex}(\\tau) \\parallel \\mathtt{"\\backslash r\\backslash n"}
\\end{aligned}\\]</span>'''
        body_content = body_content[:s_start] + aligned_block + body_content[s_end:]

    # Mark wide figures and tables for column-span: all
    body_content = re.sub(
        r'(<p><img[^>]*fig1_system_architecture[^>]*/>.*?</p>)',
        r'<div class="wide-element">\1</div>',
        body_content,
        flags=re.DOTALL
    )

    # Mark wide comparison table (Table VII)
    body_content = re.sub(
        r'(<table>\s*<caption>.*?Table 7.*?</caption>.*?</table>)',
        r'<div class="wide-element">\1</div>',
        body_content,
        flags=re.DOTALL | re.IGNORECASE
    )

    # Replace table class and style
    body_content = body_content.replace('<table>', '<table class="ieee-table">')

    # Master IEEE HTML Template
    full_html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title_text}</title>
<script>
window.MathJax = {{
  tex: {{
    inlineMath: [['\\\\(', '\\\\)'], ['$', '$']],
    displayMath: [['\\\\[', '\\\\]'], ['$$', '$$']]
  }},
  svg: {{ fontCache: 'global' }}
}};
</script>
<script src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-chtml.js" id="MathJax-script" async></script>
<style>
@page {{
    size: letter;
    margin: 0.75in 0.625in 0.75in 0.625in;
}}

@media print {{
    body {{
        -webkit-print-color-adjust: exact;
        print-color-adjust: exact;
    }}
}}

* {{
    box-sizing: border-box;
}}

body {{
    font-family: 'Times New Roman', Times, serif;
    font-size: 10pt;
    line-height: 1.18;
    color: #000;
    margin: 0;
    padding: 0;
}}

/* Header spans both columns */
.header-wrapper {{
    width: 100%;
    text-align: center;
    margin-bottom: 14pt;
}}

h1.paper-title {{
    font-size: 20pt;
    font-weight: bold;
    line-height: 1.22;
    margin: 0 0 14pt 0;
    text-align: center;
    font-family: 'Times New Roman', Times, serif;
}}

.authors-container {{
    display: flex;
    justify-content: space-between;
    width: 100%;
    margin-bottom: 14pt;
}}

.author-block {{
    flex: 1;
    text-align: center;
    padding: 0 6pt;
    font-size: 9.5pt;
    line-height: 1.25;
}}

.author-name {{
    font-size: 10.5pt;
    font-weight: bold;
    margin-bottom: 2pt;
}}

.author-affil {{
    font-size: 8.8pt;
    color: #222;
    margin-bottom: 2pt;
}}

.author-email {{
    font-size: 8.8pt;
    font-family: 'Courier New', monospace;
}}

/* Two column body */
.columns-container {{
    column-count: 2;
    column-gap: 0.25in;
    column-fill: balance;
    width: 100%;
    text-align: justify;
    text-justify: inter-word;
}}

.wide-element {{
    column-span: all;
    width: 100%;
    margin: 12pt 0;
    break-inside: avoid;
    text-align: center;
}}

.wide-element img {{
    max-width: 100%;
    height: auto;
    display: block;
    margin: 0 auto;
}}

/* Headings */
h2 {{
    font-size: 10pt;
    font-weight: bold;
    text-transform: uppercase;
    text-align: center;
    margin: 12pt 0 4pt 0;
    letter-spacing: 0.5px;
    break-after: avoid;
}}

h3 {{
    font-size: 10pt;
    font-weight: bold;
    font-style: italic;
    text-align: left;
    margin: 9pt 0 3pt 0;
    break-after: avoid;
}}

h4 {{
    font-size: 10pt;
    font-style: italic;
    text-align: left;
    margin: 7pt 0 2pt 0;
    break-after: avoid;
}}

p {{
    margin: 0 0 5pt 0;
    text-indent: 0.15in;
}}

p.no-indent, h2 + p, h3 + p, h4 + p, .abstract-p {{
    text-indent: 0 !important;
}}

/* Abstract styling */
.abstract-box, .index-terms-box {{
    margin-bottom: 8pt;
    font-size: 9pt;
    line-height: 1.15;
    text-align: justify;
}}

.abstract-label, .index-terms-label {{
    font-weight: bold;
    font-style: italic;
    font-size: 9pt;
}}

/* Images */
img {{
    max-width: 100%;
    height: auto;
    display: block;
    margin: 6pt auto;
    break-inside: avoid;
}}

/* Captions */
p:has(img) + p, figcaption, .caption {{
    font-size: 8pt;
    line-height: 1.2;
    text-align: justify;
    margin-top: 3pt;
    margin-bottom: 8pt;
    text-indent: 0;
}}

/* Tables */
table.ieee-table {{
    width: 100%;
    max-width: 100%;
    border-collapse: collapse;
    margin: 8pt 0;
    font-size: 7.5pt;
    line-height: 1.12;
    break-inside: avoid;
    border-top: 1.5pt solid #000;
    border-bottom: 1.5pt solid #000;
}}

table.ieee-table caption {{
    font-size: 8pt;
    font-weight: bold;
    text-transform: uppercase;
    text-align: center;
    margin-bottom: 4pt;
    caption-side: top;
}}

table.ieee-table th {{
    border-bottom: 0.75pt solid #000;
    padding: 3pt 2pt;
    text-align: left;
    font-weight: bold;
}}

table.ieee-table td {{
    padding: 2.2pt 2pt;
    border-bottom: 0.5pt solid #E5E7EB;
}}

table.ieee-table tr:last-child td {{
    border-bottom: none;
}}

/* Code & pre */
code {{
    font-family: 'Courier New', monospace;
    font-size: 8.5pt;
    background: #F3F4F6;
    padding: 1px 3px;
    border-radius: 2px;
}}

pre {{
    font-family: 'Courier New', monospace;
    font-size: 8pt;
    background: #F9FAFB;
    padding: 4pt;
    border: 0.5pt solid #D1D5DB;
    overflow-x: auto;
    break-inside: avoid;
}}

/* Equations */
.math.display {{
    display: block;
    text-align: center;
    margin: 6pt 0;
    font-size: 9.0pt;
    max-width: 100%;
    overflow-x: hidden;
}}

/* Lists */
ul, ol {{
    margin: 0 0 6pt 0;
    padding-left: 18pt;
}}

li {{
    margin-bottom: 2pt;
}}

/* References section */
#references + ol, #references + ul {{
    font-size: 8pt;
    line-height: 1.2;
    padding-left: 16pt;
}}

#references + ol li, #references + ul li {{
    margin-bottom: 3pt;
    text-align: justify;
}}
</style>
</head>
<body>

<div class="header-wrapper">
    <h1 class="paper-title">{title_text}</h1>
    {authors_html}
</div>

<div class="columns-container">
    {body_content}
</div>

</body>
</html>'''

    out_html = 'ieee_conference_paper_formatted.html'
    with open(out_html, 'w', encoding='utf-8') as f:
        f.write(full_html)
    print(f'Saved {out_html}')

    # Run Edge headless with virtual time budget for MathJax rendering
    edge_path = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
    html_path = os.path.abspath(out_html).replace('\\', '/')
    pdf_path = os.path.abspath('FORTIS_ICS_IEEE_Conference_Paper.pdf')

    cmd = [
        edge_path,
        '--headless=new',
        '--disable-gpu',
        '--no-pdf-header-footer',
        '--virtual-time-budget=8000',
        f'--print-to-pdf={pdf_path}',
        f'file:///{html_path}'
    ]

    print('Running Edge headless PDF rendering...')
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
    print('Edge return code:', res.returncode)
    print('PDF exists:', os.path.exists(pdf_path))

    if os.path.exists(pdf_path):
        doc = fitz.open(pdf_path)
        print(f'SUCCESS! Generated PDF: {pdf_path}')
        print(f'Total pages: {len(doc)}')
        doc.close()

        # Copy to artifact directory
        brain_pdf = r'C:\Users\ASUS\.gemini\antigravity\brain\fe671480-9a54-4596-b0dd-7a1534498e44\FORTIS_ICS_IEEE_Conference_Paper.pdf'
        shutil.copy(pdf_path, brain_pdf)
        print(f'Copied PDF to artifact directory: {brain_pdf}')

if __name__ == '__main__':
    generate_pdf()
