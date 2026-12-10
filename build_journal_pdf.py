import os
import re
import subprocess
import shutil
import pymupdf as fitz

def build_pdf():
    tex_path = os.path.join('journal_paper', 'fortis_ics_journal_paper.tex')
    bib_path = os.path.join('journal_paper', 'references.bib')
    
    with open(tex_path, 'r', encoding='utf-8') as f:
        tex = f.read()

    # Pre-process for Pandoc:
    # 1. Strip resizebox around Table 1
    p_tex = tex.replace(r'\resizebox{\textwidth}{!}{%', '')
    p_tex = p_tex.replace(r'\resizebox{\textwidth}{!}{', '')
    p_tex = re.sub(r'\\end\{tabular\}%?\s*\}', r'\\end{tabular}', p_tex)
    
    # 2. Convert algorithm blocks into verbatim/styled blocks that Pandoc preserves
    # Algorithm 1
    alg1_html = '''
<div class="algorithm-block">
<div class="alg-title"><strong>Algorithm 1:</strong> In-Line Hardware Gatekeeper Protocol Pipeline</div>
<div class="alg-body">
<span class="alg-line"><span class="alg-num">1:</span> <strong>Require:</strong> Inbound frame $\\mathcal{F}_{\\text{in}}$, Backup Register sequence $k_{\\text{last}}$, Pre-shared key $K_{\\text{node}}$, System weights $\\vec{w}$</span>
<span class="alg-line"><span class="alg-num">2:</span> <strong>Ensure:</strong> Authorization response $\\mathcal{F}_{\\text{auth}}$</span>
<span class="alg-line"><span class="alg-num">3:</span> $(\\text{Header}, \\text{Node}, k, \\mathcal{P}, \\tau) \\gets \\text{ParseDelimiter}(\\mathcal{F}_{\\text{in}})$</span>
<span class="alg-line"><span class="alg-num">4:</span> <strong>if</strong> $\\text{Header} \\neq \\mathtt{"VERIFY"}$ <strong>or</strong> $\\text{Length}(\\tau) \\neq 64$ <strong>then</strong></span>
<span class="alg-line"><span class="alg-num">5:</span> &nbsp;&nbsp;&nbsp;&nbsp;<strong>return</strong> $\\text{DropFrame}()$ <span class="alg-comment">/* Stage 1: Syntax Parsing */</span></span>
<span class="alg-line"><span class="alg-num">6:</span> <strong>end if</strong></span>
<span class="alg-line"><span class="alg-num">7:</span> $\\tau\' \\gets \\text{HMAC-SHA256}(K_{\\text{node}}, \\mathcal{P})$</span>
<span class="alg-line"><span class="alg-num">8:</span> $\\Delta \\gets \\text{ConstantTimeCompare}(\\tau, \\tau\')$</span>
<span class="alg-line"><span class="alg-num">9:</span> <strong>if</strong> $\\Delta \\neq 0$ <strong>then</strong> <span class="alg-comment">/* Stage 2: Authentication */</span></span>
<span class="alg-line"><span class="alg-num">10:</span> &nbsp;&nbsp;&nbsp;&nbsp;$\\Theta \\gets 98.0$; $P_i \\gets \\mathtt{PARANOID}$</span>
<span class="alg-line"><span class="alg-num">11:</span> &nbsp;&nbsp;&nbsp;&nbsp;<strong>return</strong> $\\text{TransmitReject}(\\text{Node}, k, \\Theta, P_i)$</span>
<span class="alg-line"><span class="alg-num">12:</span> <strong>end if</strong></span>
<span class="alg-line"><span class="alg-num">13:</span> <strong>if</strong> $k \\le k_{\\text{last}}$ <strong>then</strong> <span class="alg-comment">/* Stage 3: Anti-Replay Freshness */</span></span>
<span class="alg-line"><span class="alg-num">14:</span> &nbsp;&nbsp;&nbsp;&nbsp;$\\Theta \\gets 98.0$; $P_i \\gets \\mathtt{PARANOID}$</span>
<span class="alg-line"><span class="alg-num">15:</span> &nbsp;&nbsp;&nbsp;&nbsp;<strong>return</strong> $\\text{TransmitReject}(\\text{Node}, k, \\Theta, P_i)$</span>
<span class="alg-line"><span class="alg-num">16:</span> <strong>else</strong></span>
<span class="alg-line"><span class="alg-num">17:</span> &nbsp;&nbsp;&nbsp;&nbsp;$k_{\\text{last}} \\gets k$; $\\text{BKP\\_WriteSequence}(k)$</span>
<span class="alg-line"><span class="alg-num">18:</span> <strong>end if</strong></span>
<span class="alg-line"><span class="alg-num">19:</span> $\\Theta \\gets w_T \\delta_T + w_{\\mu} \\delta_{\\mu} + w_{\\sigma} \\delta_{\\sigma} + w_{\\epsilon} \\mathcal{E}_{\\text{comm}}$ <span class="alg-comment">/* Stage 4: Threat Engine */</span></span>
<span class="alg-line"><span class="alg-num">20:</span> $P_i \\gets \\text{SelectPolicy}(\\Theta)$ <span class="alg-comment">/* Stage 5: Policy Arbitration */</span></span>
<span class="alg-line"><span class="alg-num">21:</span> $\\mathcal{F}_{\\text{auth}} \\gets \\text{FormatAuth}(\\text{Node}, k, \\mathtt{"VALID"}, P_i)$ <span class="alg-comment">/* Stage 6: Authorization */</span></span>
<span class="alg-line"><span class="alg-num">22:</span> <strong>return</strong> $\\text{Transmit}(\\mathcal{F}_{\\text{auth}})$</span>
</div>
</div>
'''

    # Algorithm 2
    alg2_html = '''
<div class="algorithm-block">
<div class="alg-title"><strong>Algorithm 2:</strong> Encrypt-then-MAC Generation and Gateway Verification</div>
<div class="alg-body">
<span class="alg-line"><span class="alg-num">1:</span> <strong>Require:</strong> Edge payload $\\mathcal{M}$, Policy $P_i$, Version $V_{\\text{key}}$, Keys $K_{\\text{master}}, K_{\\text{node}}$</span>
<span class="alg-line"><span class="alg-num">2:</span> <strong>Ensure:</strong> Gateway verified decrypted plaintext $\\mathcal{M}$</span>
<span class="alg-line"><span class="alg-num">3:</span> <strong>-- Edge Transmitter --</strong></span>
<span class="alg-line"><span class="alg-num">4:</span> $K_{\\text{enc}} \\gets \\text{Truncate}(\\text{SHA-256}(K_{\\text{master}} \\parallel P_i \\parallel V_{\\text{key}}))$</span>
<span class="alg-line"><span class="alg-num">5:</span> $IV \\stackrel{\\$}{\\gets} \\{0,1\\}^{128}$</span>
<span class="alg-line"><span class="alg-num">6:</span> $\\mathcal{C} \\gets \\text{AES-CBC-ENC}_{K_{\\text{enc}}}(IV, \\text{PKCS7}(\\mathcal{M}))$</span>
<span class="alg-line"><span class="alg-num">7:</span> $\\tau_{\\text{cipher}} \\gets \\text{HMAC-SHA256}(K_{\\text{node}}, \\text{Hex}(\\mathcal{C}))$ <span class="alg-comment">/* Encrypt-then-MAC */</span></span>
<span class="alg-line"><span class="alg-num">8:</span> $\\mathcal{F}_{\\text{trans}} \\gets \\text{PackageFrame}(\\text{Node}, P_i, V_{\\text{key}}, IV, \\mathcal{C}, \\tau_{\\text{cipher}})$</span>
<span class="alg-line"><span class="alg-num">9:</span> $\\text{TransmitToGateway}(\\mathcal{F}_{\\text{trans}})$</span>
<span class="alg-line"><span class="alg-num">10:</span> <strong>-- TM4C123G Receiver Gateway --</strong></span>
<span class="alg-line"><span class="alg-num">11:</span> $(\\text{Node}, P_i, V_{\\text{key}}, IV, \\mathcal{C}, \\tau_{\\text{cipher}}) \\gets \\text{ParseTransportFrame}(\\mathcal{F}_{\\text{trans}})$</span>
<span class="alg-line"><span class="alg-num">12:</span> $\\tau_{\\text{chk}} \\gets \\text{HMAC-SHA256}(K_{\\text{node}}, \\text{Hex}(\\mathcal{C}))$</span>
<span class="alg-line"><span class="alg-num">13:</span> <strong>if</strong> $\\text{ConstantTimeCompare}(\\tau_{\\text{cipher}}, \\tau_{\\text{chk}}) \\neq 0$ <strong>then</strong></span>
<span class="alg-line"><span class="alg-num">14:</span> &nbsp;&nbsp;&nbsp;&nbsp;$\\text{Log}(\\mathtt{"[TM4C]\\ HMAC:\\ INVALID"}); \\text{Drop}()$ <span class="alg-comment">/* Abort before AES */</span></span>
<span class="alg-line"><span class="alg-num">15:</span> <strong>else</strong></span>
<span class="alg-line"><span class="alg-num">16:</span> &nbsp;&nbsp;&nbsp;&nbsp;$K_{\\text{enc}} \\gets \\text{Truncate}(\\text{SHA-256}(K_{\\text{master}} \\parallel P_i \\parallel V_{\\text{key}}))$</span>
<span class="alg-line"><span class="alg-num">17:</span> &nbsp;&nbsp;&nbsp;&nbsp;$\\mathcal{M}^* \\gets \\text{AES-CBC-DEC}_{K_{\\text{enc}}}(IV, \\mathcal{C})$</span>
<span class="alg-line"><span class="alg-num">18:</span> &nbsp;&nbsp;&nbsp;&nbsp;$\\mathcal{M} \\gets \\text{RemovePKCS7Padding}(\\mathcal{M}^*)$</span>
<span class="alg-line"><span class="alg-num">19:</span> &nbsp;&nbsp;&nbsp;&nbsp;$\\text{Log}(\\mathtt{"[TM4C]\\ DECRYPTION\\ SUCCESS"}); \\text{PublishSCADA}(\\mathcal{M})$</span>
<span class="alg-line"><span class="alg-num">20:</span> <strong>end if</strong></span>
</div>
</div>
'''

    # Replace algorithm blocks with placeholders for Pandoc
    p_tex = re.sub(r'\\begin\{algorithm\}.*?\\end\{algorithm\}', '___ALGORITHM_PLACEHOLDER___', p_tex, flags=re.DOTALL)

    temp_tex = os.path.join('journal_paper', 'temp_for_pandoc.tex')
    with open(temp_tex, 'w', encoding='utf-8') as f:
        f.write(p_tex)

    # Run Pandoc
    pandoc_exe = r'C:\Users\ASUS\AppData\Local\Pandoc\pandoc.exe'
    raw_html_path = os.path.join('journal_paper', 'temp_raw.html')
    cmd = [
        pandoc_exe,
        temp_tex,
        '-f', 'latex',
        '-t', 'html5',
        '--mathjax',
        f'--bibliography={bib_path}',
        '--citeproc',
        '-o', raw_html_path
    ]
    subprocess.run(cmd, check=True)
    
    with open(raw_html_path, 'r', encoding='utf-8') as f:
        html = f.read()

    # Re-insert algorithms
    algs = [alg1_html, alg2_html]
    for alg in algs:
        html = html.replace('<p>___ALGORITHM_PLACEHOLDER___</p>', alg, 1)
        html = html.replace('___ALGORITHM_PLACEHOLDER___', alg, 1)

    # Fix figure image paths to absolute file:/// URLs
    fig_dir = os.path.abspath(os.path.join('journal_paper', 'figures')).replace('\\', '/')
    html = re.sub(r'src="figures/(.*?)"', f'src="file:///{fig_dir}/\\1"', html)

    # Style Header, Frontmatter, and Journal Elements
    title = "FORTIS-ICS: An In-Line Hardware Security Gatekeeper and Adaptive Cryptographic Protocol Architecture for Heterogeneous Industrial Cyber-Physical Systems"
    
    # Extract Abstract
    ab_match = re.search(r'\\begin\{abstract\}(.*?)\\end\{abstract\}', tex, re.DOTALL)
    abstract_text = ab_match.group(1).strip() if ab_match else ""

    # Generate Full Publication-Quality HTML
    styled_html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{title}</title>
<script src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>
<style>
    @page {{
        size: letter;
        margin: 22mm 20mm 25mm 20mm;
        @bottom-center {{
            content: counter(page);
            font-family: 'Times New Roman', Times, serif;
            font-size: 10pt;
        }}
    }}
    
    body {{
        font-family: 'Times New Roman', Times, serif;
        font-size: 11.5pt;
        line-height: 1.45;
        color: #111;
        margin: 0;
        padding: 0;
        text-align: justify;
    }}
    
    .journal-header {{
        border-bottom: 2px solid #003366;
        padding-bottom: 6px;
        margin-bottom: 24px;
        display: flex;
        justify-content: space-between;
        align-items: flex-end;
        font-family: Arial, Helvetica, sans-serif;
    }}
    .journal-title {{
        font-size: 13pt;
        font-weight: bold;
        color: #003366;
        letter-spacing: 0.5px;
    }}
    .journal-meta {{
        font-size: 9pt;
        color: #555;
        text-align: right;
    }}
    
    .paper-title {{
        font-family: 'Times New Roman', Times, serif;
        font-size: 20pt;
        font-weight: bold;
        line-height: 1.25;
        text-align: center;
        margin: 0 0 16px 0;
        color: #000;
    }}
    
    .authors-block {{
        text-align: center;
        font-size: 11pt;
        margin-bottom: 6px;
    }}
    .authors-block strong {{
        font-size: 11.5pt;
    }}
    .affiliation-block {{
        text-align: center;
        font-size: 9.5pt;
        color: #444;
        font-style: italic;
        margin-bottom: 22px;
        line-height: 1.35;
    }}
    
    .frontmatter-container {{
        background: #fdfdfd;
        border: 1px solid #dcdcdc;
        border-left: 4px solid #003366;
        padding: 14px 18px;
        margin-bottom: 26px;
    }}
    
    .abstract-title {{
        font-family: Arial, Helvetica, sans-serif;
        font-size: 10.5pt;
        font-weight: bold;
        color: #003366;
        margin-bottom: 6px;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }}
    .abstract-body {{
        font-size: 10pt;
        line-height: 1.4;
        margin-bottom: 12px;
        text-align: justify;
    }}
    
    .highlights-title {{
        font-family: Arial, Helvetica, sans-serif;
        font-size: 10pt;
        font-weight: bold;
        color: #003366;
        margin: 10px 0 4px 0;
    }}
    .highlights-list {{
        margin: 0;
        padding-left: 18px;
        font-size: 9.5pt;
        line-height: 1.35;
    }}
    .highlights-list li {{
        margin-bottom: 3px;
    }}
    
    .keywords-block {{
        font-size: 9.5pt;
        margin-top: 10px;
        border-top: 1px dashed #ccc;
        padding-top: 8px;
    }}
    .keywords-label {{
        font-weight: bold;
        color: #003366;
    }}
    
    h1 {{
        font-family: Arial, Helvetica, sans-serif;
        font-size: 13.5pt;
        font-weight: bold;
        color: #003366;
        border-bottom: 1px solid #ddd;
        padding-bottom: 4px;
        margin-top: 26px;
        margin-bottom: 10px;
        break-after: avoid;
    }}
    h2 {{
        font-family: Arial, Helvetica, sans-serif;
        font-size: 11.5pt;
        font-weight: bold;
        color: #222;
        margin-top: 18px;
        margin-bottom: 6px;
        break-after: avoid;
    }}
    h3 {{
        font-family: Arial, Helvetica, sans-serif;
        font-size: 10.5pt;
        font-weight: bold;
        color: #444;
        margin-top: 12px;
        margin-bottom: 4px;
        break-after: avoid;
    }}
    
    p {{
        margin-top: 0;
        margin-bottom: 8px;
        text-indent: 1.5em;
    }}
    p:first-of-type, .no-indent {{
        text-indent: 0;
    }}
    
    /* Tables */
    table {{
        width: 100%;
        border-collapse: collapse;
        margin: 16px 0;
        font-size: 9.5pt;
        page-break-inside: avoid;
    }}
    th {{
        border-top: 2px solid #000;
        border-bottom: 1.5px solid #000;
        padding: 5px 6px;
        text-align: left;
        font-weight: bold;
        background-color: #f7f9fa;
    }}
    td {{
        border-bottom: 1px solid #ddd;
        padding: 4px 6px;
        vertical-align: top;
    }}
    tr:last-child td {{
        border-bottom: 2px solid #000;
    }}
    caption {{
        font-size: 9.5pt;
        font-weight: bold;
        text-align: left;
        margin-bottom: 6px;
        caption-side: top;
        color: #111;
    }}
    
    /* Figures */
    figure {{
        margin: 20px 0;
        text-align: center;
        page-break-inside: avoid;
    }}
    figure img {{
        max-width: 90%;
        height: auto;
        border: 1px solid #eaeaea;
        border-radius: 2px;
        padding: 2px;
    }}
    figcaption {{
        font-size: 9.5pt;
        font-weight: normal;
        margin-top: 8px;
        text-align: center;
        color: #222;
        line-height: 1.35;
    }}
    figcaption strong {{
        font-weight: bold;
        color: #003366;
    }}
    
    /* Algorithms */
    .algorithm-block {{
        border: 1.5px solid #000;
        border-top: 2.5px solid #000;
        border-bottom: 2.5px solid #000;
        margin: 18px 0;
        padding: 8px 12px;
        font-family: 'Courier New', Courier, monospace;
        font-size: 9pt;
        background-color: #fafbfc;
        page-break-inside: avoid;
    }}
    .alg-title {{
        font-family: Arial, Helvetica, sans-serif;
        font-size: 10pt;
        font-weight: bold;
        border-bottom: 1px solid #000;
        padding-bottom: 4px;
        margin-bottom: 8px;
    }}
    .alg-line {{
        display: block;
        margin-bottom: 2px;
        line-height: 1.35;
    }}
    .alg-num {{
        display: inline-block;
        width: 24px;
        color: #777;
        font-size: 8pt;
        text-align: right;
        margin-right: 6px;
    }}
    .alg-comment {{
        color: #006600;
        font-style: italic;
    }}
    
    /* References */
    #refs {{
        font-size: 9pt;
        line-height: 1.35;
    }}
    #refs div {{
        margin-bottom: 5px;
        padding-left: 24px;
        text-indent: -24px;
    }}
</style>
</head>
<body>

<div class="journal-header">
    <div class="journal-title">Elsevier Microprocessors and Microsystems</div>
    <div class="journal-meta">Single-Column Peer-Review / Research Article<br>ISSN: 0141-9331 &bull; 2026</div>
</div>

<h1 class="paper-title" style="border:none; margin-bottom:14px;">{title}</h1>

<div class="authors-block">
    <strong>Kailash Kumar</strong><sup>a,*</sup>, &nbsp;
    <strong>M Nihan Anoop</strong><sup>a</sup>, &nbsp;
    <strong>Faculty Advisor</strong><sup>a</sup>
</div>

<div class="affiliation-block">
    <sup>a</sup> Department of Computer and Communication Engineering, Amrita School of Engineering, Chennai,<br>
    Amrita Vishwa Vidyapeetham, India<br>
    <sup>*</sup> Corresponding author: <em>kailashkumar@ch.amrita.edu</em>
</div>

<div class="frontmatter-container">
    <div class="abstract-title">Abstract</div>
    <div class="abstract-body">{abstract_text}</div>
    
    <div class="highlights-title">Research Highlights</div>
    <ul class="highlights-list">
        <li>In-line physical hardware gatekeeper architecture (Path A) enforcing edge-level Encrypt-then-MAC (EtM) security.</li>
        <li>Non-volatile anti-replay sequence verification utilizing battery-backed STM32 Backup Domain registers (<code>BKP_DR1/DR2</code>).</li>
        <li>Deterministic dynamic cryptographic tiering escalating between HMAC-only, AES-128-CBC, and dynamic key rotation.</li>
        <li>Hardware retrofit feasibility evaluated at $2.60 unit cost, eliminating $15&ndash;$25 HSM cost premiums.</li>
        <li>Zero false alarm empirical validation across 3,000 physical injection trials with 100% true positive detection.</li>
    </ul>
    
    <div class="keywords-block">
        <span class="keywords-label">Keywords:</span> 
        Industrial cyber-physical systems; Hardware security gatekeeper; Bump-in-the-wire firewall; Adaptive cryptography; False data injection; Replay resilience; Encrypt-then-MAC; Microcontroller retrofit
    </div>
</div>

<div class="main-content">
{html}
</div>

</body>
</html>
'''
    # Clean up pandoc frontmatter in main-content
    styled_html = re.sub(r'<div class="frontmatter">.*?</div>\s*<h1', '<h1', styled_html, flags=re.DOTALL)
    
    out_html = os.path.join('journal_paper', 'journal_paper_formatted.html')
    with open(out_html, 'w', encoding='utf-8') as f:
        f.write(styled_html)
    print(f'Saved formatted HTML: {out_html}')

    # Render PDF using Headless Edge
    edge_exe = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
    abs_html = os.path.abspath(out_html).replace('\\', '/')
    pdf_path = os.path.abspath(os.path.join('journal_paper', 'fortis_ics_journal_paper.pdf'))
    
    cmd = [
        edge_exe,
        '--headless=new',
        '--disable-gpu',
        '--no-pdf-header-footer',
        '--virtual-time-budget=9000',
        f'--print-to-pdf={pdf_path}',
        f'file:///{abs_html}'
    ]
    
    print('Rendering single-column PDF via Edge Headless...')
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    print('Edge return code:', res.returncode)
    
    if os.path.exists(pdf_path):
        doc = fitz.open(pdf_path)
        print(f'SUCCESS: Generated {pdf_path}')
        print(f'Total pages in single-column format: {len(doc)}')
        doc.close()
        
        # Copy to artifact directory
        artifact_pdf = r'C:\Users\ASUS\.gemini\antigravity\brain\fe671480-9a54-4596-b0dd-7a1534498e44\FORTIS_ICS_Journal_Paper.pdf'
        shutil.copy(pdf_path, artifact_pdf)
        print(f'Copied PDF to artifact directory: {artifact_pdf}')

    # Clean up temporary files
    for tmp in [temp_tex, raw_html_path]:
        if os.path.exists(tmp):
            os.remove(tmp)

    # Now also build the IEEE Transactions Single-Column Draft PDF
    print("\n--- Generating IEEE Transactions Single-Column PDF ---")
    ieee_tex_path = os.path.join('journal_paper', 'fortis_ics_journal_paper_ieeetran_singlecol.tex')
    with open(ieee_tex_path, 'r', encoding='utf-8') as f:
        i_tex = f.read()

    p_i_tex = i_tex.replace(r'\resizebox{\textwidth}{!}{%', '')
    p_i_tex = p_i_tex.replace(r'\resizebox{\textwidth}{!}{', '')
    p_i_tex = re.sub(r'\\end\{tabular\}%?\s*\}', r'\\end{tabular}', p_i_tex)
    p_i_tex = re.sub(r'\\begin\{algorithm\}.*?\\end\{algorithm\}', '___ALGORITHM_PLACEHOLDER___', p_i_tex, flags=re.DOTALL)

    temp_i_tex = os.path.join('journal_paper', 'temp_ieee.tex')
    with open(temp_i_tex, 'w', encoding='utf-8') as f:
        f.write(p_i_tex)

    raw_i_html = os.path.join('journal_paper', 'temp_raw_ieee.html')
    cmd_i = [
        pandoc_exe,
        temp_i_tex,
        '-f', 'latex',
        '-t', 'html5',
        '--mathjax',
        f'--bibliography={bib_path}',
        '--citeproc',
        '-o', raw_i_html
    ]
    subprocess.run(cmd_i, check=True)

    with open(raw_i_html, 'r', encoding='utf-8') as f:
        i_html = f.read()

    for alg in algs:
        i_html = i_html.replace('<p>___ALGORITHM_PLACEHOLDER___</p>', alg, 1)
        i_html = i_html.replace('___ALGORITHM_PLACEHOLDER___', alg, 1)

    i_html = re.sub(r'src="figures/(.*?)"', f'src="file:///{fig_dir}/\\1"', i_html)

    ieee_pdf_path = os.path.abspath(os.path.join('journal_paper', 'fortis_ics_journal_paper_ieeetran_singlecol.pdf'))
    out_i_html = os.path.join('journal_paper', 'journal_paper_ieee_formatted.html')
    
    # Styled IEEE HTML
    styled_i_html = styled_html.replace(
        '<div class="journal-title">Elsevier Microprocessors and Microsystems</div>',
        '<div class="journal-title">IEEE Transactions on Industrial Informatics</div>'
    ).replace(
        'Single-Column Peer-Review / Research Article',
        'Initial Submission Draft (Single-Column Review Format)'
    ).replace(
        '{html}',
        i_html
    )

    with open(out_i_html, 'w', encoding='utf-8') as f:
        f.write(styled_i_html)

    cmd_pdf_i = [
        edge_exe,
        '--headless=new',
        '--disable-gpu',
        '--no-pdf-header-footer',
        '--virtual-time-budget=9000',
        f'--print-to-pdf={ieee_pdf_path}',
        f'file:///{os.path.abspath(out_i_html).replace(chr(92), "/")}'
    ]
    subprocess.run(cmd_pdf_i, check=True)

    if os.path.exists(ieee_pdf_path):
        doc_i = fitz.open(ieee_pdf_path)
        print(f'SUCCESS: Generated {ieee_pdf_path}')
        print(f'Total pages in IEEE format: {len(doc_i)}')
        doc_i.close()

    for tmp in [temp_i_tex, raw_i_html]:
        if os.path.exists(tmp):
            os.remove(tmp)

if __name__ == '__main__':
    build_pdf()
