#!/usr/bin/env python3
# 2026-12-04 13:06:26 +0900
# 같은 폴더의 ai_mlops_study_roadmap_16weeks.md 를 읽어 PDF 로 만든다.
# md 가 원본이고, 이 스크립트는 제목·문단·목록·표·코드 블록만 해석하는 작은 변환기다.
# 실행: python docs/20261204/generate_roadmap_16weeks_pdf.py   (fpdf2 필요)
# 폰트: Mac 의 NanumGothic 을 먼저 찾고, 없으면 환경변수 KR_FONT_DIR 의
#       NanumGothic-Regular.ttf / NanumGothic-Bold.ttf 를 쓴다.

import os
import re
from pathlib import Path

from fpdf import FPDF

HERE = Path(__file__).resolve().parent
SRC = HERE / "ai_mlops_study_roadmap_16weeks.md"
OUT = HERE / "ai_mlops_study_roadmap_16weeks.pdf"

_font_dir = Path(os.environ.get("KR_FONT_DIR", "/nonexistent"))
FONT_CANDIDATES = [
    Path("/Users/LeeChangHwan/Library/Fonts/NanumGothic.ttf"),
    Path("/Library/Fonts/NanumGothic.ttf"),
    _font_dir / "NanumGothic-Regular.ttf",
]
FONT_BOLD_CANDIDATES = [
    Path("/Users/LeeChangHwan/Library/Fonts/NanumGothicBold.ttf"),
    Path("/Library/Fonts/NanumGothicBold.ttf"),
    _font_dir / "NanumGothic-Bold.ttf",
]

INK = (33, 37, 41)
MUTED = (108, 117, 125)
ACCENT = (37, 99, 235)  # 파랑: 제목·강조
TEAL = (13, 148, 136)  # 청록: 신규/개정 표시
RULE = (222, 226, 230)
CODE_BG = (246, 248, 250)
HEAD_BG = (239, 244, 255)


def pick_font(candidates: list[Path]) -> Path:
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError("Korean font not found. Set KR_FONT_DIR.")


def clean_inline(text: str) -> str:
    """md 인라인 표기(`code`, **bold**)를 PDF 본문용 평문으로."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    return text


class RoadmapPDF(FPDF):
    def __init__(self) -> None:
        super().__init__(format="A4")
        self.set_auto_page_break(auto=True, margin=18)
        self.set_margins(18, 18, 18)
        self.add_font("KR", "", str(pick_font(FONT_CANDIDATES)))
        self.add_font("KR", "B", str(pick_font(FONT_BOLD_CANDIDATES)))

    def header(self) -> None:
        if self.page_no() == 1:
            return
        self.set_font("KR", "", 8.5)
        self.set_text_color(*MUTED)
        self.cell(0, 6, "AI/MLOps + 인프라 로드맵 3차 개정 (16주)  ·  2026-12-04  ·  log-analyzer", align="R")
        self.ln(4)
        self.set_draw_color(*RULE)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(5)

    def footer(self) -> None:
        self.set_y(-12)
        self.set_font("KR", "", 8.5)
        self.set_text_color(*MUTED)
        self.cell(0, 6, f"{self.page_no()} / {{nb}}", align="C")

    # --- 블록 ---------------------------------------------------------------

    def title_block(self, title: str, meta: list[str]) -> None:
        self.set_fill_color(*ACCENT)
        self.rect(self.l_margin, self.get_y(), 3, 16, style="F")
        self.set_x(self.l_margin + 7)
        self.set_font("KR", "B", 19)
        self.set_text_color(*INK)
        self.multi_cell(0, 9, title)
        self.set_x(self.l_margin + 7)
        self.ln(2)
        for line in meta:
            self.set_x(self.l_margin + 7)
            self.set_font("KR", "", 9.5)
            self.set_text_color(*MUTED)
            self.multi_cell(0, 5.4, clean_inline(line), align="L")
        self.ln(4)

    def h2(self, text: str) -> None:
        if self.get_y() > self.h - 60:
            self.add_page()
        self.ln(4)
        self.set_x(self.l_margin)
        self.set_font("KR", "B", 14)
        is_new = "신규" in text or "개정" in text
        self.set_text_color(*(TEAL if is_new else ACCENT))
        self.multi_cell(0, 8, clean_inline(text))
        self.set_draw_color(*(TEAL if is_new else ACCENT))
        self.set_line_width(0.5)
        self.line(self.l_margin, self.get_y() + 0.5, self.l_margin + 24, self.get_y() + 0.5)
        self.set_line_width(0.2)
        self.ln(3.5)

    def h3(self, text: str) -> None:
        self.ln(2)
        self.set_x(self.l_margin)
        self.set_font("KR", "B", 11.5)
        self.set_text_color(*INK)
        self.multi_cell(0, 6.5, clean_inline(text))
        self.ln(0.8)

    def para(self, text: str) -> None:
        self.set_x(self.l_margin)
        self.set_font("KR", "", 10.3)
        self.set_text_color(*INK)
        self.multi_cell(0, 6, clean_inline(text), align="L")
        self.ln(1.2)

    def item(self, marker: str, text: str) -> None:
        indent = 6
        self.set_x(self.l_margin)
        self.set_font("KR", "B" if marker != "•" else "", 10.3)
        self.set_text_color(*ACCENT)
        self.cell(indent, 6, marker)
        self.set_font("KR", "", 10.3)
        self.set_text_color(*INK)
        self.multi_cell(self.epw - indent, 6, clean_inline(text), align="L")
        self.ln(0.6)

    def code(self, lines: list[str]) -> None:
        self.ln(0.5)
        self.set_x(self.l_margin)
        self.set_font("KR", "", 8.6)
        self.set_text_color(55, 65, 81)
        self.set_fill_color(*CODE_BG)
        self.multi_cell(0, 4.8, "\n".join(lines), fill=True, padding=(3, 4, 3, 4))
        self.ln(2)

    def table(self, rows: list[list[str]]) -> None:
        header, body = rows[0], rows[1:]
        n = len(header)
        # 2026-12-04 13:06:39 +0900
        # 열 너비: 내용 길이에 비례하되 너무 좁지 않게.
        # 가장 긴 단어(Kubernetes 등)가 중간에서 끊기지 않도록 단어 길이도 하한으로 본다.
        lengths = [max(len(clean_inline(r[i])) if i < len(r) else 0 for r in rows) for i in range(n)]
        words = [max((len(w) for r in rows if i < len(r) for w in clean_inline(r[i]).split()), default=0) for i in range(n)]
        weights = [max(l, w * 1.8, 6) for l, w in zip(lengths, words)]
        total = sum(weights)
        widths = [self.epw * w / total for w in weights]
        self.ln(0.5)
        self.set_draw_color(*RULE)
        with self.table_ctx(widths) as t:
            hrow = t.row()
            for cell in header:
                hrow.cell(clean_inline(cell))
            for r in body:
                row = t.row()
                for i in range(n):
                    row.cell(clean_inline(r[i]) if i < len(r) else "")
        self.ln(2.5)

    def table_ctx(self, widths: list[float]):
        self.set_font("KR", "", 9.3)
        self.set_text_color(*INK)
        self.set_fill_color(255, 255, 255)
        return super().table(
            col_widths=widths,
            width=self.epw,
            line_height=5.6,
            padding=(1.6, 2, 1.6, 2),
            headings_style=_heading_style(),
            borders_layout="HORIZONTAL_LINES",
            text_align="LEFT",
        )


def _heading_style():
    from fpdf.fonts import FontFace

    return FontFace(emphasis="BOLD", color=ACCENT, fill_color=HEAD_BG)


def render(md: str, pdf: RoadmapPDF) -> None:
    lines = md.splitlines()
    i = 0
    # 첫 '# 제목' 과 그 아래 메타 줄들은 표지 블록으로
    title, meta = "", []
    while i < len(lines) and not lines[i].startswith("## "):
        line = lines[i].rstrip()
        if line.startswith("# "):
            title = line[2:]
        elif line.strip():
            meta.append(line.strip())
        i += 1
    pdf.title_block(title, meta)

    para_buf: list[str] = []

    def flush_para() -> None:
        if para_buf:
            pdf.para(" ".join(s.strip() for s in para_buf))
            para_buf.clear()

    while i < len(lines):
        line = lines[i].rstrip()
        if line.startswith("```"):
            flush_para()
            block = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                block.append(lines[i])
                i += 1
            pdf.code(block)
        elif line.startswith("|"):
            flush_para()
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            pdf.table(rows)
            continue
        elif line.startswith("## "):
            flush_para()
            pdf.h2(line[3:])
        elif line.startswith("### "):
            flush_para()
            pdf.h3(line[4:])
        elif line.strip() == "---":
            flush_para()
        elif re.match(r"^\s*- ", line):
            flush_para()
            pdf.item("•", re.sub(r"^\s*- ", "", line))
        elif re.match(r"^\d+\. ", line):
            flush_para()
            num, rest = line.split(". ", 1)
            pdf.item(f"{num}.", rest)
        elif not line.strip():
            flush_para()
        else:
            para_buf.append(line)
        i += 1
    flush_para()


def main() -> None:
    pdf = RoadmapPDF()
    pdf.alias_nb_pages()
    pdf.add_page()
    render(SRC.read_text(encoding="utf-8"), pdf)
    pdf.output(str(OUT))
    print(f"Wrote {OUT} ({pdf.pages_count} pages)")


if __name__ == "__main__":
    main()
