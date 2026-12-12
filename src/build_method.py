#!/usr/bin/env python3
"""Render docs/method.md as docs/method.pdf (reportlab, P44).

Run: python3 src/build_method.py
"""
import re
import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, Preformatted, SimpleDocTemplate, Spacer

ROOT = Path(__file__).resolve().parents[1]
ST = getSampleStyleSheet()


def esc(text):
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`([^`]+)`", r"<font face='Courier'>\1</font>", text)
    return text


def main():
    if not (ROOT / "docs/method.md").exists():
        print("FAIL: docs/method.md not found", file=sys.stderr)
        raise SystemExit(1)
    lines = (ROOT / "docs/method.md").read_text().splitlines()
    story, para, code = [], [], []

    def flush_para():
        if para:
            story.append(Paragraph(esc(" ".join(para)), ST["BodyText"]))
            story.append(Spacer(1, 2 * mm))
            para.clear()

    def flush_code():
        if code:
            story.append(Preformatted("\n".join(code), ST["Code"]))
            story.append(Spacer(1, 2 * mm))
            code.clear()

    in_code = False
    for line in lines:
        if line.startswith("```"):
            flush_para()
            if in_code:
                flush_code()
            in_code = not in_code
        elif in_code:
            code.append(line)
        elif line.startswith("# "):
            flush_para(); story.append(Paragraph(esc(line[2:]), ST["Title"]))
        elif line.startswith("## "):
            flush_para()
            story.append(Paragraph(esc(line[3:]), ST["Heading2"]))
        elif line.startswith("- "):
            flush_para()
            story.append(Paragraph("• " + esc(line[2:]), ST["BodyText"]))
        elif line.strip():
            para.append(line.strip())
        else:
            flush_para()
    flush_para(); flush_code()
    doc = SimpleDocTemplate(str(ROOT / "docs/method.pdf"), pagesize=A4,
                            leftMargin=15 * mm, rightMargin=15 * mm,
                            topMargin=15 * mm, bottomMargin=16 * mm,
                            title="P44 method run-book",
                            author="Muhammad Hashir")
    doc.build(story)
    print("wrote docs/method.pdf")


if __name__ == "__main__":
    main()
