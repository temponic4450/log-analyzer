#!/usr/bin/env python3
# 2026-12-05 13:38:45 +0900
# 같은 폴더의 ai_mlops_study_roadmap_17weeks.md 를 읽어 PDF 로 만든다.
# md 가 원본이다. 첫 쪽은 표지(요약 카드 + 17주 간트형 타임라인)를 직접 그리고,
# 둘째 쪽부터 md 의 제목·문단·목록·표·코드 블록을 옮긴다.
# 실행: python docs/20261205/generate_roadmap_17weeks_pdf.py   (fpdf2 필요)
# 폰트: Mac 의 NanumGothic → 환경변수 KR_FONT_DIR → 리눅스 fonts-nanum 순서로 찾는다.

import os
import re
from pathlib import Path

from fpdf import FPDF
from fpdf.fonts import FontFace

HERE = Path(__file__).resolve().parent
SRC = HERE / "ai_mlops_study_roadmap_17weeks.md"
OUT = HERE / "ai_mlops_study_roadmap_17weeks.pdf"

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

# 단계별 색 (타임라인·표지 카드 공용)
PHASE_COLORS = {
    "기초": (100, 116, 139),
    "데이터": (217, 119, 6),
    "ML": (124, 58, 237),
    "인프라": (37, 99, 235),
    "운영": (13, 148, 136),
    "정리": (75, 85, 99),
}

# 타임라인 막대: (라벨, 시작 주, 끝 주, 단계, 상태 done/doing/todo, 신규·보강 표시)
TIMELINE = [
    ("Python / Git 기초", 1, 2, "기초", "done", ""),
    ("로그 파서 + ETL", 3, 4, "기초", "done", ""),
    ("FastAPI + Docker + pytest", 5, 6, "기초", "done", ""),
    ("Ollama 요약 / 에러 설명", 7, 8, "기초", "done", ""),
    ("Kafka 최소 구성", 9, 9, "데이터", "doing", ""),
    ("이상 탐지 + MLflow + CI", 10, 10, "ML", "todo", ""),
    ("Ansible 실무형 (서버 A)", 11, 11, "인프라", "todo", "보강"),
    ("Terraform 실무형 (VM 3대)", 12, 12, "인프라", "todo", "보강"),
    ("kubeadm 클러스터 + 앱", 13, 13, "인프라", "todo", ""),
    ("CI/CD (Actions→GHCR→Helm)", 14, 14, "운영", "todo", "신규"),
    ("모니터링 + 드리프트", 15, 15, "운영", "todo", "신규"),
    # 2026-12-05 13:48:40 +0900
    # AWS 대신 서버 A 운영 심화 (클라우드 미사용 결정)
    ("서버 A 운영 심화", 16, 16, "운영", "todo", "개정"),
    ("정리 · 면접 준비", 17, 17, "정리", "todo", ""),
]
TOTAL_WEEKS = 17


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


class RoadmapPDF(FPDF):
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
        self.cell(0, 6, "AI/MLOps + 인프라 로드맵 4차 개정 (17주)  ·  2026-12-05  ·  log-analyzer", align="R")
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
        # 상단 남색 띠 + 제목
        self.set_fill_color(*NAVY)
        self.rect(0, 0, self.w, 52, style="F")
        self.set_xy(self.l_margin, 14)
        self.set_font("KR", "", 10)
        self.set_text_color(191, 219, 254)
        self.cell(0, 6, "log-analyzer  ·  학습 로드맵")
        self.set_xy(self.l_margin, 22)
        self.set_font("KR", "B", 21)
        self.set_text_color(255, 255, 255)
        self.multi_cell(0, 10, title)
        self.set_x(self.l_margin)
        self.set_font("KR", "", 9.5)
        self.set_text_color(219, 234, 254)
        self.cell(0, 6, "기준일 2026-12-05  ·  3차 개정(16주)을 덮어쓰지 않은 새 판")
        self.set_y(60)

        for line in meta[:2]:
            self.set_x(self.l_margin)
            self.set_font("KR", "", 9.5)
            self.set_text_color(*MUTED)
            self.multi_cell(0, 5.4, clean_inline(line))
        self.ln(4)

        self.summary_cards()
        self.ln(6)
        self.timeline()

    def summary_cards(self) -> None:
        cards = [
            ("17주", "16주 → 17주 (+1주)", "Ansible·Terraform을 줄이지 않고 모니터링 주를 따로 만들었다", NAVY),
            ("11–12주", "Ansible·Terraform 실무형", "역할·group_vars·Vault·lint / 모듈·tfvars·state·import", ACCENT),
            # 2026-12-05 13:48:47 +0900
            # 세 번째 카드: 16주 운영 심화까지 포함
            ("14–16주", "CI/CD · 드리프트 · 운영", "Actions→GHCR→Helm, PSI 드리프트, 백업·업그레이드 (서버 A만, 비용 0)", TEAL),
        ]
        gap = 4
        w = (self.epw - gap * 2) / 3
        h = 34
        y = self.get_y()
        for i, (big, head, body, color) in enumerate(cards):
            x = self.l_margin + i * (w + gap)
            self.set_fill_color(*tint(color, 0.9))
            self.set_draw_color(*tint(color, 0.6))
            self.rect(x, y, w, h, style="DF", round_corners=True, corner_radius=2)
            self.set_fill_color(*color)
            self.rect(x, y, 2.2, h, style="F")
            self.set_xy(x + 6, y + 4)
            self.set_font("KR", "B", 16)
            self.set_text_color(*color)
            self.cell(w - 8, 8, big)
            self.set_xy(x + 6, y + 13)
            self.set_font("KR", "B", 9.8)
            self.set_text_color(*INK)
            self.cell(w - 8, 5.5, head)
            self.set_xy(x + 6, y + 19.5)
            self.set_font("KR", "", 8.3)
            self.set_text_color(*MUTED)
            self.multi_cell(w - 9, 4.4, body, align="L")
        self.set_y(y + h)

    def timeline(self) -> None:
        self.set_x(self.l_margin)
        self.set_font("KR", "B", 13)
        self.set_text_color(*NAVY)
        self.cell(0, 8, "17주 타임라인", new_x="LMARGIN", new_y="NEXT")
        self.ln(1)

        label_w = 52
        grid_x = self.l_margin + label_w
        grid_w = self.epw - label_w
        col = grid_w / TOTAL_WEEKS
        row_h = 9.4
        top = self.get_y()

        # 주차 머리줄
        self.set_font("KR", "B", 7.5)
        self.set_text_color(*MUTED)
        for wk in range(1, TOTAL_WEEKS + 1):
            self.set_xy(grid_x + (wk - 1) * col, top)
            self.cell(col, 5, str(wk), align="C")
        y0 = top + 6

        # 오늘 위치(9주) 배경
        self.set_fill_color(254, 243, 199)
        self.rect(grid_x + 8 * col, y0, col, row_h * len(TIMELINE), style="F")

        # 세로 격자
        self.set_draw_color(*RULE)
        self.set_line_width(0.15)
        for wk in range(TOTAL_WEEKS + 1):
            x = grid_x + wk * col
            self.line(x, y0, x, y0 + row_h * len(TIMELINE))

        for r, (label, start, end, phase, status, flag) in enumerate(TIMELINE):
            y = y0 + r * row_h
            color = PHASE_COLORS[phase]
            # 줄 구분선
            self.set_draw_color(*RULE)
            self.line(self.l_margin, y + row_h, grid_x + grid_w, y + row_h)
            # 라벨
            self.set_xy(self.l_margin, y + 1.6)
            self.set_font("KR", "B" if flag else "", 8.4)
            self.set_text_color(*(TEAL if flag else INK))
            self.cell(label_w - 2, 5, label)
            # 막대
            bx = grid_x + (start - 1) * col + 0.8
            bw = (end - start + 1) * col - 1.6
            by, bh = y + 1.7, row_h - 3.4
            if status == "done":
                self.set_fill_color(*color)
                self.rect(bx, by, bw, bh, style="F", round_corners=True, corner_radius=1.2)
            elif status == "doing":
                self.set_fill_color(*tint(color, 0.55))
                self.set_draw_color(*color)
                self.set_line_width(0.5)
                self.rect(bx, by, bw, bh, style="DF", round_corners=True, corner_radius=1.2)
                self.set_line_width(0.15)
            else:
                self.set_fill_color(*tint(color, 0.8))
                self.set_draw_color(*tint(color, 0.35))
                self.rect(bx, by, bw, bh, style="DF", round_corners=True, corner_radius=1.2)
            if flag:
                self.set_xy(bx, by)
                self.set_font("KR", "B", 6.5)
                self.set_text_color(*(255, 255, 255) if status == "done" else color)
                self.cell(bw, bh, flag, align="C")

        # 범례
        ly = y0 + row_h * len(TIMELINE) + 4
        self.set_xy(self.l_margin, ly)
        self.set_font("KR", "", 7.8)
        x = self.l_margin
        for phase, color in PHASE_COLORS.items():
            self.set_fill_color(*color)
            self.rect(x, ly + 1.3, 3.2, 3.2, style="F")
            self.set_xy(x + 4.2, ly)
            self.set_text_color(*INK)
            self.cell(16, 6, phase)
            x += 4.2 + self.get_string_width(phase) + 6
        self.set_xy(self.l_margin, ly + 6.5)
        self.set_text_color(*MUTED)
        self.multi_cell(
            0,
            4.6,
            "진한 막대 = 완료, 테두리 막대 = 진행 중(9주, 노란 열이 현재 위치), 연한 막대 = 예정. "
            "'신규'·'보강'·'개정'은 이번 개정에서 새로 넣거나 바꾼 주차.",
        )

    # --- 본문 블록 ----------------------------------------------------------

    def h2(self, text: str) -> None:
        if self.get_y() > self.h - 70:
            self.add_page()
        self.ln(4)
        # 2026-12-05 13:48:40 +0900
        # "개정" 주차(16주)도 신규·보강과 같은 색으로
        is_new = any(k in text for k in ("신규", "보강", "개정"))
        color = TEAL if is_new else NAVY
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
                    style = None
                    # 2026-12-05 13:43:56 +0900
                    # 결정된 선택지("선택 (...)")도 강조한다
                    if r is not header and re.search(r"\((신규|보강)\)|실무형으로 보강|^추천|^선택 \(", cell):
                        style = FontFace(emphasis="BOLD", color=TEAL)
                    row.cell(cell, style=style)
        self.ln(2.5)


def render(md: str, pdf: RoadmapPDF) -> None:
    lines = md.splitlines()
    i = 0
    title, meta = "", []
    while i < len(lines) and not lines[i].startswith("## "):
        line = lines[i].rstrip()
        if line.startswith("# "):
            title = line[2:]
        elif line.strip():
            meta.append(line.strip())
        i += 1
    # 표지: 목표·프로젝트 두 줄만. 기준일·바탕 줄은 본문 첫머리에 둔다.
    pdf.cover(title, meta)
    pdf.add_page()
    for line in meta[2:]:
        pdf.para(line)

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
