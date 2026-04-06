"""
PDF Generator — orchestrates chapter generation and builds the final PDF using fpdf2.
Run: python -m part1_pdf_guide.generator

Output: nova-ecosystem/part1_pdf_guide/output/claude_ai_money_machine.pdf
"""
import sys
from pathlib import Path
from datetime import datetime

from fpdf import FPDF, XPos, YPos
from part1_pdf_guide.assets.styles import (
    BLACK, WHITE, VIOLET, CYAN, LIGHT_GRAY, DARK_GRAY, CALLOUT_BG, GOLD,
    FONT_FAMILY, FONT_SIZE_COVER_TITLE, FONT_SIZE_COVER_SUBTITLE,
    FONT_SIZE_H1, FONT_SIZE_H2, FONT_SIZE_H3, FONT_SIZE_BODY, FONT_SIZE_FOOTER,
    LINE_HEIGHT_BODY, LINE_HEIGHT_H1, LINE_HEIGHT_H2, PARA_SPACING, SECTION_SPACING,
    MARGIN_LEFT, MARGIN_RIGHT, MARGIN_TOP, MARGIN_BOTTOM, CONTENT_WIDTH,
    PRICE, PRODUCT_NAME, PRODUCT_SUBTITLE, AUTHOR_NAME, AUTHOR_TITLE,
    AUTHOR_BIO, WEBSITE, DISCOUNT_CODE, UPSELL_TEXT,
)
from part1_pdf_guide.claude_writer import generate_all_chapters
from shared.logger import get_logger

log = get_logger("generator")

OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)
OUTPUT_FILE = OUTPUT_DIR / "claude_ai_money_machine.pdf"


class NovaPDF(FPDF):
    """Custom FPDF subclass with Nova Dev branding helpers."""

    def __init__(self):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.set_margins(MARGIN_LEFT, MARGIN_TOP, MARGIN_RIGHT)
        self.set_auto_page_break(auto=True, margin=MARGIN_BOTTOM)
        self._current_chapter = ""
        self._page_count_offset = 0  # cover + TOC don't count

    # ── Headers & Footers ─────────────────────────────────────────────────
    def header(self):
        if self.page_no() <= 2:
            return  # No header on cover or TOC
        self.set_font(FONT_FAMILY, "I", FONT_SIZE_FOOTER)
        self.set_text_color(*DARK_GRAY)
        self.cell(0, 5, f"{PRODUCT_NAME}  |  {self._current_chapter}", align="L",
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(*VIOLET)
        self.set_line_width(0.3)
        self.line(MARGIN_LEFT, self.get_y(), 210 - MARGIN_RIGHT, self.get_y())
        self.ln(3)

    def footer(self):
        if self.page_no() <= 2:
            return
        self.set_y(-15)
        self.set_font(FONT_FAMILY, "I", FONT_SIZE_FOOTER)
        self.set_text_color(*DARK_GRAY)
        self.cell(0, 5, f"Page {self.page_no() - 2}  |  {WEBSITE}  |  Code: {DISCOUNT_CODE}",
                  align="C")

    # ── Layout helpers ────────────────────────────────────────────────────
    def set_chapter_name(self, name: str):
        self._current_chapter = name

    def h1(self, text: str):
        self.ln(SECTION_SPACING)
        self.set_font(FONT_FAMILY, "B", FONT_SIZE_H1)
        self.set_text_color(*VIOLET)
        self.multi_cell(0, LINE_HEIGHT_H1, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(*CYAN)
        self.set_line_width(0.5)
        self.line(MARGIN_LEFT, self.get_y(), MARGIN_LEFT + 40, self.get_y())
        self.ln(4)
        self.set_text_color(*BLACK)

    def h2(self, text: str):
        self.ln(SECTION_SPACING // 2)
        self.set_font(FONT_FAMILY, "B", FONT_SIZE_H2)
        self.set_text_color(*CYAN)
        self.multi_cell(0, LINE_HEIGHT_H2, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(2)
        self.set_text_color(*BLACK)

    def body(self, text: str):
        self.set_font(FONT_FAMILY, "", FONT_SIZE_BODY)
        self.set_text_color(*BLACK)
        # Split into paragraphs
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        for para in paragraphs:
            if para.startswith("- ") or para.startswith("* ") or para[0].isdigit():
                # Render bullet/numbered list lines
                for line in para.split("\n"):
                    line = line.strip()
                    if line:
                        self.set_x(MARGIN_LEFT + 4)
                        self.multi_cell(
                            CONTENT_WIDTH - 4, LINE_HEIGHT_BODY,
                            line, new_x=XPos.LMARGIN, new_y=YPos.NEXT
                        )
            else:
                self.multi_cell(
                    CONTENT_WIDTH, LINE_HEIGHT_BODY, para,
                    new_x=XPos.LMARGIN, new_y=YPos.NEXT
                )
            self.ln(PARA_SPACING)

    def callout(self, label: str, text: str, bg_color=CALLOUT_BG, label_color=VIOLET):
        """Styled callout box (Pro Tip, Key Stat, etc.)."""
        self.ln(3)
        x = self.get_x()
        y = self.get_y()
        # Estimate height
        self.set_font(FONT_FAMILY, "", FONT_SIZE_BODY)
        lines_needed = max(3, len(text) // 70 + 2)
        box_h = lines_needed * LINE_HEIGHT_BODY + 10

        self.set_fill_color(*bg_color)
        self.set_draw_color(*label_color)
        self.set_line_width(0.8)
        self.rect(MARGIN_LEFT, y, CONTENT_WIDTH, box_h, style="DF")

        # Label
        self.set_xy(MARGIN_LEFT + 4, y + 3)
        self.set_font(FONT_FAMILY, "B", FONT_SIZE_BODY - 1)
        self.set_text_color(*label_color)
        self.cell(0, 5, f"  {label}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        # Content
        self.set_x(MARGIN_LEFT + 4)
        self.set_font(FONT_FAMILY, "", FONT_SIZE_BODY)
        self.set_text_color(*DARK_GRAY)
        self.multi_cell(CONTENT_WIDTH - 8, LINE_HEIGHT_BODY, text,
                        new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(*BLACK)
        self.ln(5)

    # ── Page builders ─────────────────────────────────────────────────────
    def add_cover(self):
        self.add_page()
        # Dark background
        self.set_fill_color(*BLACK)
        self.rect(0, 0, 210, 297, style="F")

        # Decorative violet bar
        self.set_fill_color(*VIOLET)
        self.rect(0, 0, 8, 297, style="F")

        # Cyan accent line
        self.set_fill_color(*CYAN)
        self.rect(0, 260, 210, 5, style="F")

        # Price badge
        self.set_fill_color(*GOLD[0] if isinstance(GOLD[0], int) else 234, 179, 8)
        self.set_fill_color(234, 179, 8)
        self.set_xy(145, 20)
        self.set_font(FONT_FAMILY, "B", 14)
        self.set_text_color(*BLACK)
        self.cell(50, 10, f"  {PRICE}  ", align="C", fill=True)

        # Main title
        self.set_xy(20, 60)
        self.set_font(FONT_FAMILY, "B", FONT_SIZE_COVER_TITLE)
        self.set_text_color(*WHITE)
        self.multi_cell(170, 14, PRODUCT_NAME, align="L",
                        new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        # Cyan underline
        self.set_draw_color(*CYAN)
        self.set_line_width(1.5)
        self.line(20, self.get_y() + 2, 190, self.get_y() + 2)
        self.ln(8)

        # Subtitle
        self.set_font(FONT_FAMILY, "I", FONT_SIZE_COVER_SUBTITLE)
        self.set_text_color(*CYAN)
        self.set_x(20)
        self.multi_cell(170, 9, PRODUCT_SUBTITLE, align="L",
                        new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(15)

        # Chapter preview bullets
        self.set_font(FONT_FAMILY, "", 12)
        self.set_text_color(*LIGHT_GRAY)
        chapters_preview = [
            "✓ Freelancing with Claude — $500-$2,000/client",
            "✓ Building & selling AI SaaS products",
            "✓ Prompt packs that sell on autopilot",
            "✓ The Nova Dev Automation agency model",
            "✓ Content creation at 10x speed",
            "✓ Your 30-day action plan",
        ]
        for line in chapters_preview:
            self.set_x(20)
            self.cell(0, 8, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        # Author
        self.set_xy(20, 255)
        self.set_font(FONT_FAMILY, "B", 11)
        self.set_text_color(*WHITE)
        self.cell(0, 6, f"By {AUTHOR_NAME}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font(FONT_FAMILY, "", 9)
        self.set_text_color(*CYAN)
        self.set_x(20)
        self.cell(0, 5, AUTHOR_TITLE)

    def add_toc(self, chapters: list[dict]):
        self.add_page()
        self.set_text_color(*BLACK)
        self.ln(5)
        self.set_font(FONT_FAMILY, "B", 20)
        self.set_text_color(*VIOLET)
        self.cell(0, 10, "Table of Contents", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(*VIOLET)
        self.line(MARGIN_LEFT, self.get_y(), 190, self.get_y())
        self.ln(6)

        for ch in chapters:
            self.set_font(FONT_FAMILY, "B", 12)
            self.set_text_color(*DARK_GRAY)
            self.cell(0, 7, f"Chapter {ch['number']}: {ch['title']}",
                      new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.set_font(FONT_FAMILY, "I", 10)
            self.set_text_color(*DARK_GRAY)
            self.set_x(MARGIN_LEFT + 5)
            self.cell(0, 5, ch["intro"], new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.ln(3)

        self.ln(8)
        self.callout(
            "Who This Guide Is For",
            "Entrepreneurs, freelancers, and side-hustlers who want to build real income "
            "with Claude AI — even with zero technical background. Each chapter includes "
            "concrete tools, income estimates, and ready-to-use prompts.",
        )

    def add_chapter(self, chapter: dict):
        self.add_page()
        self.set_chapter_name(f"Ch {chapter['number']}: {chapter['title']}")

        # Chapter header band
        self.set_fill_color(*VIOLET)
        self.rect(0, 0, 210, 22, style="F")
        self.set_xy(MARGIN_LEFT, 5)
        self.set_font(FONT_FAMILY, "B", 11)
        self.set_text_color(*WHITE)
        self.cell(0, 6, f"CHAPTER {chapter['number']}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        # Chapter title
        self.h1(chapter["title"])

        # Chapter intro / lead paragraph
        self.set_font(FONT_FAMILY, "I", FONT_SIZE_BODY + 1)
        self.set_text_color(*DARK_GRAY)
        self.multi_cell(CONTENT_WIDTH, LINE_HEIGHT_BODY + 1, chapter["intro"],
                        new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(4)
        self.set_text_color(*BLACK)

        # Sections
        for section in chapter["sections"]:
            self.h2(section["heading"])
            self.body(section["content"])


    def add_back_cover(self):
        self.add_page()
        self.set_fill_color(*BLACK)
        self.rect(0, 0, 210, 297, style="F")
        self.set_fill_color(*VIOLET)
        self.rect(0, 0, 8, 297, style="F")
        self.set_fill_color(*CYAN)
        self.rect(0, 40, 210, 3, style="F")
        self.rect(0, 254, 210, 3, style="F")

        self.set_xy(20, 60)
        self.set_font(FONT_FAMILY, "B", 22)
        self.set_text_color(*WHITE)
        self.multi_cell(170, 10, "Want Us to Build This For You?",
                        new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(4)

        self.set_font(FONT_FAMILY, "", 13)
        self.set_text_color(*LIGHT_GRAY)
        self.set_x(20)
        self.multi_cell(170, 7, UPSELL_TEXT, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(10)

        self.set_font(FONT_FAMILY, "B", 16)
        self.set_text_color(*CYAN)
        self.set_x(20)
        self.cell(0, 8, WEBSITE, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        self.set_font(FONT_FAMILY, "B", 14)
        self.set_text_color(*GOLD if not isinstance(GOLD[0], tuple) else WHITE)
        self.set_text_color(234, 179, 8)
        self.set_x(20)
        self.cell(0, 8, f"Discount code: {DISCOUNT_CODE}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        self.set_xy(20, 240)
        self.set_font(FONT_FAMILY, "I", 10)
        self.set_text_color(*DARK_GRAY)
        self.multi_cell(
            170, 5,
            f"{AUTHOR_NAME} — {AUTHOR_TITLE}\n{AUTHOR_BIO}",
            new_x=XPos.LMARGIN, new_y=YPos.NEXT
        )


def build_pdf(use_cache: bool = True) -> Path:
    """Full pipeline: generate content → build PDF → save to disk."""
    log.info("=== PDF Generator starting ===")

    # Step 1: Generate all chapter content via Claude
    log.info("Generating chapter content with Claude API...")
    chapters = generate_all_chapters(use_cache=use_cache)

    # Step 2: Build PDF
    log.info("Building PDF...")
    pdf = NovaPDF()
    pdf.set_title(PRODUCT_NAME)
    pdf.set_author(AUTHOR_NAME)
    pdf.set_creator("Nova Dev Automation — nova-ecosystem")

    pdf.add_cover()
    pdf.add_toc(chapters)

    for chapter in chapters:
        pdf.add_chapter(chapter)

    pdf.add_back_cover()

    # Step 3: Save
    pdf.output(str(OUTPUT_FILE))
    size_mb = OUTPUT_FILE.stat().st_size / 1024 / 1024
    log.info(f"PDF saved: {OUTPUT_FILE} ({size_mb:.2f} MB)")
    print(f"\n✓ PDF generated: {OUTPUT_FILE}")
    print(f"  Size: {size_mb:.2f} MB")
    print(f"  Pages: {pdf.page}")
    return OUTPUT_FILE


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-cache", action="store_true", help="Regenerate all content (no cache)")
    args = parser.parse_args()
    build_pdf(use_cache=not args.no_cache)
