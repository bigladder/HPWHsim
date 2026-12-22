"""Convert the Markdown used in hpwh_qpl_matches.md (headings, nested lists, tables, emphasis, code, links) to HTML."""

import html
import re
import sys

src, dst = sys.argv[1:3]
lines = open(src, encoding="utf-8").read().splitlines()

CSS = """
@page { size: letter landscape; margin: 0.5in; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 10pt; line-height: 1.4; color: #222; }
h1 { font-size: 18pt; margin: 0 0 8pt; }
h2 { font-size: 13pt; margin: 16pt 0 6pt; border-bottom: 1px solid #ccc; padding-bottom: 2pt; }
code { font-family: Consolas, monospace; font-size: 9pt; background: #f3f3f3; padding: 0 2pt; }
table { border-collapse: collapse; width: 100%; font-size: 8pt; }
th, td { border: 1px solid #bbb; padding: 3pt 4pt; vertical-align: top; text-align: left; }
th { background: #e8e8e8; }
thead { display: table-header-group; }
tr { page-break-inside: avoid; }
table { table-layout: fixed; }
td { overflow-wrap: anywhere; }
table.cols6 td:nth-child(4) { font-family: Consolas, monospace; font-size: 7.5pt; }
li { margin: 2pt 0; }
"""


def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"&lt;(https?://[^&]+)&gt;", r'<a href="\1">\1</a>', text)
    text = text.replace("&lt;br&gt;", "<br>").replace("\\*", "*")
    text = re.sub(
        r"\[\^(\w+)\]", lambda m: f'<sup><a href="#fn-{m.group(1)}">{footnote_number(m.group(1))}</a></sup>', text
    )
    return text


footnotes = {}


def footnote_number(key):
    return footnotes.setdefault(key, len(footnotes) + 1)


out = [f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>"]
COLUMN_WIDTHS = {4: [18, 11, 9, 62], 6: [15, 4, 9, 21, 11, 40]}  # percentages by number of columns
list_depth = []  # indent widths of open lists, with their tag
i = 0


def close_lists(to_indent=-1):
    while list_depth and list_depth[-1][0] > to_indent:
        out.append(f"</li></{list_depth.pop()[1]}>")


definitions = {}
while i < len(lines):
    line = lines[i]
    m_def = re.match(r"^\[\^(\w+)\]: (.*)$", line)
    if m_def:
        definitions[m_def.group(1)] = m_def.group(2)
        i += 1
        continue
    m_list = re.match(r"^(\s*)([-*]|\d+\.) (.*)$", line)
    if m_list:
        indent, marker, body = len(m_list.group(1)), m_list.group(2), m_list.group(3)
        tag = "ol" if marker[0].isdigit() else "ul"
        if not list_depth or indent > list_depth[-1][0]:
            out.append(f"<{tag}><li>{inline(body)}")
            list_depth.append((indent, tag))
        else:
            close_lists(indent)
            out.append(f"</li><li>{inline(body)}")
        i += 1
        continue
    if list_depth and not line.strip():
        nxt = next((text for text in lines[i + 1 :] if text.strip()), "")
        if nxt.startswith(" "):
            i += 1
            continue
    if list_depth and line.startswith(" ") and line.strip():
        close_lists(len(line) - len(line.lstrip()))
        out.append(f"<p>{inline(line.strip())}</p>")
        i += 1
        continue
    close_lists()
    if line.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].startswith("|"):
            rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
            i += 1
        widths = COLUMN_WIDTHS.get(len(rows[0]), [])
        cols = "".join(f"<col style='width: {w}%'>" for w in widths)
        out.append(
            f"<table class='cols{len(rows[0])}'><colgroup>{cols}</colgroup><thead><tr>"
            + "".join(f"<th>{inline(c)}</th>" for c in rows[0])
            + "</tr></thead><tbody>"
        )
        for r in rows[2:]:
            out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
        out.append("</tbody></table>")
        continue
    m_head = re.match(r"^(#+) (.*)$", line)
    if m_head:
        n = len(m_head.group(1))
        out.append(f"<h{n}>{inline(m_head.group(2))}</h{n}>")
    elif line.strip():
        out.append(f"<p>{inline(line)}</p>")
    i += 1
close_lists()
if definitions:
    out.append("<h2>Footnotes</h2><ol class='footnotes'>")
    for key in sorted(definitions, key=lambda k: footnote_number(k)):
        out.append(f"<li id='fn-{key}' value='{footnote_number(key)}'>{inline(definitions[key])}</li>")
    out.append("</ol>")
out.append("</body></html>")
open(dst, "w", encoding="utf-8").write("\n".join(out))
