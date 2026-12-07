#!/usr/bin/env python3
# 2026-12-07 21:39:48 +0900
# 같은 폴더의 ansible_code_map_guide.md(ansible/ 폴더 길 찾기, 11주차 4일차 기준)를 읽어 PDF 로 만든다.
# md 가 원본이다. ![설명](assets/x.png) 줄은 그림으로 넣는다. 그림 원본은 diagrams/*.dot.
# 그림 다시 만들기: cd docs/ansible/diagrams && for f in *.dot; do dot -Tpng -Gdpi=200 $f -o ../assets/${f%.dot}.png; done
# 실행: python docs/ansible/generate_ansible_code_map_pdf.py   (fpdf2 필요)
# 폰트: Mac 의 NanumGothic → 환경변수 KR_FONT_DIR → 리눅스 fonts-nanum 순서로 찾는다.

import os
import re
from pathlib import Path

from fpdf import FPDF
from fpdf.fonts import FontFace

HERE = Path(__file__).resolve().parent
SRC = HERE / "ansible_code_map_guide.md"
OUT = HERE / "ansible_code_map_guide.pdf"

_font_dir = Path(os.environ.get("KR_FONT_DIR", "/nonexistent"))
_linux = Path("/usr/share/fonts/truetype/nanum")
FONT_CANDIDATES = {
    "regular": [
        Path("/Users/LeeChangHwan/Library/Fonts/NanumGothic.ttf"),
        Path("/Library/Fonts/NanumGothic.ttf"),
        _font_dir / "NanumGothic-Regular.ttf",
        _linux / "NanumGothic.ttf",
    ],
    "bold": [
        Path("/Users/LeeChangHwan/Library/Fonts/NanumGothicBold.ttf"),
        Path("/Library/Fonts/NanumGothicBold.ttf"),
        _font_dir / "NanumGothic-Bold.ttf",
        _linux / "NanumGothicBold.ttf",
    ],
    # 코드 블록용 고정폭. 없으면 본문 폰트로 대신한다.
    "mono": [
        Path("/Users/LeeChangHwan/Library/Fonts/NanumGothicCoding.ttf"),
        Path("/Library/Fonts/NanumGothicCoding.ttf"),
        _font_dir / "NanumGothicCoding-Regular.ttf",
        _linux / "NanumGothicCoding.ttf",
    ],
}

INK = (31, 41, 55)
MUTED = (107, 114, 128)
NAVY = (30, 58, 138)
ACCENT = (37, 99, 235)
TEAL = (13, 148, 136)
RULE = (226, 232, 240)
CODE_BG = (243, 246, 250)
HEAD_BG = (235, 241, 255)
ZEBRA = (248, 250, 252)

def pick_font(candidates: list[Path], required: bool = True) -> Path | None:
    for path in candidates:
        if path.exists():
            return path
    if required:
        raise FileNotFoundError("Korean font not found. Set KR_FONT_DIR.")
    return None


def clean_inline(text: str) -> str:
    """md 인라인 표기(`code`, **bold**)를 PDF 본문용 평문으로."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    return text


def tint(rgb: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    """흰색 쪽으로 amount(0~1)만큼 섞은 색."""
    return tuple(round(c + (255 - c) * amount) for c in rgb)


class GuidePDF(FPDF):
    def __init__(self) -> None:
        super().__init__(format="A4")
        self.set_auto_page_break(auto=True, margin=18)
        self.set_margins(18, 18, 18)
        self.add_font("KR", "", str(pick_font(FONT_CANDIDATES["regular"])))
        self.add_font("KR", "B", str(pick_font(FONT_CANDIDATES["bold"])))
        mono = pick_font(FONT_CANDIDATES["mono"], required=False)
        self.mono = "MONO" if mono else "KR"
        if mono:
            self.add_font("MONO", "", str(mono))

    def header(self) -> None:
        if self.page_no() == 1:
            return
        self.set_font("KR", "", 8.5)
        self.set_text_color(*MUTED)
        self.cell(0, 6, "Ansible 코드 지도  ·  log-analyzer 11주차", align="R")
        self.ln(4)
        self.set_draw_color(*RULE)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(5)

    def footer(self) -> None:
        self.set_y(-12)
        self.set_font("KR", "", 8.5)
        self.set_text_color(*MUTED)
        self.cell(0, 6, f"{self.page_no()} / {{nb}}", align="C")

    # --- 표지 ---------------------------------------------------------------

    def cover(self, title: str, meta: list[str]) -> None:
        # 상단 남색 띠 + 제목. 보고서는 표지 쪽에 본문을 바로 이어 쓴다.
        self.set_fill_color(*NAVY)
        self.rect(0, 0, self.w, 44, style="F")
        self.set_xy(self.l_margin, 12)
        self.set_font("KR", "", 10)
        self.set_text_color(191, 219, 254)
        self.cell(0, 6, "log-analyzer  ·  Ansible 가이드")
        self.set_xy(self.l_margin, 20)
        self.set_font("KR", "B", 19)
        self.set_text_color(255, 255, 255)
        self.multi_cell(0, 10, title)
        self.set_y(52)
        for line in meta:
            self.set_x(self.l_margin)
            self.set_font("KR", "", 9.5)
            self.set_text_color(*MUTED)
            self.multi_cell(0, 5.4, clean_inline(line))
        self.ln(4)

    def image_block(self, path: Path, caption: str) -> None:
        # 페이지 폭에 맞추되, 남은 공간이 모자라면 다음 쪽으로 넘긴다. 너무 길면 높이 기준으로 줄인다.
        from PIL import Image
        with Image.open(path) as im:
            w_px, h_px = im.size
        max_w = self.w - self.l_margin - self.r_margin
        max_h = self.h - 18 - 30
        w = max_w
        h = w * h_px / w_px
        if h > max_h:
            h = max_h
            w = h * w_px / h_px
        if self.get_y() + h + 10 > self.h - self.b_margin:
            self.add_page()
        x = self.l_margin + (max_w - w) / 2
        self.image(str(path), x=x, y=self.get_y(), w=w, h=h)
        self.set_y(self.get_y() + h + 1.5)
        self.set_font("KR", "", 8.5)
        self.set_text_color(*MUTED)
        self.cell(0, 5, caption, align="C")
        self.ln(7)

    def h2(self, text: str) -> None:
        if self.get_y() > self.h - 70:
            self.add_page()
        self.ln(4)
        color = NAVY
        y = self.get_y()
        self.set_fill_color(*color)
        self.rect(self.l_margin, y + 1, 2.2, 6.5, style="F")
        self.set_xy(self.l_margin + 5, y)
        self.set_font("KR", "B", 14)
        self.set_text_color(*color)
        self.multi_cell(0, 8.5, clean_inline(text))
        self.ln(2.5)

    def h3(self, text: str) -> None:
        if self.get_y() > self.h - 50:
            self.add_page()
        self.ln(1.5)
        self.set_x(self.l_margin)
        self.set_font("KR", "B", 11.2)
        self.set_text_color(*ACCENT)
        self.multi_cell(0, 6.5, clean_inline(text))
        self.ln(0.8)

    def para(self, text: str) -> None:
        # 코드 블록을 여는 "...:" 문단은 아래 블록과 같은 쪽에 둔다
        if text.endswith(":") and self.get_y() > self.h - 80:
            self.add_page()
        self.set_x(self.l_margin)
        self.set_font("KR", "", 10)
        self.set_text_color(*INK)
        self.multi_cell(0, 5.9, clean_inline(text), align="L")
        self.ln(1.2)

    def item(self, marker: str, text: str) -> None:
        indent = 6
        self.set_x(self.l_margin)
        self.set_font("KR", "B", 10)
        self.set_text_color(*ACCENT)
        self.cell(indent, 5.9, marker)
        self.set_font("KR", "", 10)
        self.set_text_color(*INK)
        self.multi_cell(self.epw - indent, 5.9, clean_inline(text), align="L")
        self.ln(0.6)

    def code(self, lines: list[str]) -> None:
        # 블록이 쪽 끝에서 잘리지 않도록 높이를 보고 넘긴다
        need = 4.6 * len(lines) + 8
        if self.get_y() + need > self.h - 18 and need < self.h - 60:
            self.add_page()
        self.ln(0.5)
        self.set_x(self.l_margin)
        self.set_font(self.mono, "", 8.2)
        self.set_text_color(51, 65, 85)
        self.set_fill_color(*CODE_BG)
        self.multi_cell(0, 4.6, "\n".join(lines), fill=True, padding=(3, 4, 3, 4))
        self.ln(2.5)

    def table(self, rows: list[list[str]]) -> None:
        header = rows[0]
        n = len(header)
        lengths = [max(len(clean_inline(r[i])) if i < len(r) else 0 for r in rows) for i in range(n)]
        words = [
            max((len(w) for r in rows if i < len(r) for w in clean_inline(r[i]).split()), default=0)
            for i in range(n)
        ]
        # 긴 단어 한 개가 열 하나를 독차지하지 않도록 상한, 좁은 열은 최소 12mm.
        weights = [min(max(l, w * 2.2, 6), 70) for l, w in zip(lengths, words)]
        total = sum(weights)
        widths = [max(self.epw * w / total, 17) for w in weights]
        scale = self.epw / sum(widths)
        widths = [w * scale for w in widths]
        self.ln(0.5)
        self.set_draw_color(*RULE)
        self.set_font("KR", "", 9)
        self.set_text_color(*INK)
        self.set_fill_color(*ZEBRA)  # 줄무늬 행은 현재 채움색을 쓴다
        with super().table(
            col_widths=widths,
            width=self.epw,
            line_height=5.3,
            padding=(1.6, 2, 1.6, 2),
            headings_style=FontFace(emphasis="BOLD", color=NAVY, fill_color=HEAD_BG),
            cell_fill_color=ZEBRA,
            cell_fill_mode="ROWS",
            borders_layout="HORIZONTAL_LINES",
            text_align="LEFT",
        ) as t:
            for r in rows:
                row = t.row()
                for i in range(n):
                    cell = clean_inline(r[i]) if i < len(r) else ""
                    row.cell(cell)
        self.ln(2.5)


def render(md: str, pdf: GuidePDF) -> None:
    lines = md.splitlines()
    i = 0
    title, meta = "", []
    while i < len(lines) and not lines[i].startswith("## "):
        line = lines[i].rstrip()
        if line.startswith("# "):
            title = line[2:]
        elif line.strip() and line.strip() != "---":
            meta.append(line.strip())
        i += 1
    pdf.cover(title, meta)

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
        elif line.startswith("!["):
            flush_para()
            m = re.match(r"!\[(.*?)\]\((.+?)\)", line)
            if m:
                pdf.image_block(HERE / m.group(2), m.group(1))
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
    pdf = GuidePDF()
    pdf.alias_nb_pages()
    pdf.add_page()
    render(SRC.read_text(encoding="utf-8"), pdf)
    pdf.output(str(OUT))
    print(f"Wrote {OUT} ({pdf.pages_count} pages)")


if __name__ == "__main__":
    main()
