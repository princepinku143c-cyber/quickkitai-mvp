#!/usr/bin/env python3
import markdown, os, sys
from weasyprint import HTML

md_path = sys.argv[1]
pdf_path = sys.argv[2]

with open(md_path, 'r', encoding='utf-8') as f:
    md_content = f.read()

html_content = markdown.markdown(md_content, extensions=[
    'tables', 'fenced_code', 'codehilite', 'toc',
])

full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>QuickKitAI Browser System</title>
<style>
@page {{ size: A4; margin: 1.8cm; }}
body {{ font-family: 'DejaVu Sans', Arial, sans-serif; font-size: 10pt; line-height: 1.55; color: #1f1f1f; }}
h1 {{ font-size: 20pt; color: #0f172a; border-bottom: 2px solid #0f172a; padding-bottom: 5px; }}
h2 {{ font-size: 15pt; color: #1e3a5f; margin-top: 18pt; border-bottom: 1px solid #cbd5e1; padding-bottom: 3px; }}
h3 {{ font-size: 12pt; color: #334155; margin-top: 12pt; }}
table {{ border-collapse: collapse; width: 100%; margin: 8px 0; font-size: 8.5pt; }}
th, td {{ border: 1px solid #cbd5e1; padding: 4px 7px; text-align: left; vertical-align: top; }}
th {{ background-color: #f1f5f9; color: #0f172a; }}
tr:nth-child(even) {{ background-color: #f8fafc; }}
code {{ background-color: #f1f5f9; padding: 1px 4px; border-radius: 3px; font-family: monospace; font-size: 8pt; }}
pre {{ background-color: #f6f8fa; color: #1f1f1f; padding: 8px; border-radius: 4px; overflow-x: auto; font-size: 7.5pt; border: 1px solid #e2e8f0; page-break-inside: avoid; }}
pre code {{ background: none; padding: 0; color: inherit; }}
hr {{ border: none; border-top: 1px solid #cbd5e1; margin: 14px 0; }}
ul, ol {{ margin: 5px 0; padding-left: 22px; }}
li {{ margin: 2px 0; }}
p {{ margin: 5px 0; }}
</style>
</head>
<body>
{html_content}
</body>
</html>"""

HTML(string=full_html).write_pdf(pdf_path)
print(f"PDF written: {pdf_path}")