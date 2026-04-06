"""
Design system for the Claude AI Money-Making PDF Guide.
Matches the Nova Dev Automation brand: dark violet/cyan palette.
"""

# ── Colors (RGB tuples) ────────────────────────────────────────────────────
BLACK = (4, 4, 13)           # #04040d — background (used for cover)
WHITE = (255, 255, 255)
VIOLET = (124, 58, 237)      # #7c3aed — primary accent
CYAN = (8, 145, 178)         # #0891b2 — secondary accent
LIGHT_GRAY = (240, 240, 245)
DARK_GRAY = (60, 60, 80)
CALLOUT_BG = (245, 243, 255) # Light violet tint for callout boxes
GOLD = (234, 179, 8)         # For "Pro Tip" highlights

# ── Typography ─────────────────────────────────────────────────────────────
FONT_FAMILY = "Helvetica"    # Built-in fpdf2 font (no external TTF needed)

FONT_SIZE_COVER_TITLE = 36
FONT_SIZE_COVER_SUBTITLE = 18
FONT_SIZE_H1 = 26            # Chapter titles
FONT_SIZE_H2 = 16            # Section headings
FONT_SIZE_H3 = 13            # Sub-section headings
FONT_SIZE_BODY = 11
FONT_SIZE_CAPTION = 9
FONT_SIZE_FOOTER = 8

# ── Page Layout ────────────────────────────────────────────────────────────
PAGE_WIDTH = 210             # A4 mm
PAGE_HEIGHT = 297            # A4 mm
MARGIN_LEFT = 20
MARGIN_RIGHT = 20
MARGIN_TOP = 25
MARGIN_BOTTOM = 25
CONTENT_WIDTH = PAGE_WIDTH - MARGIN_LEFT - MARGIN_RIGHT

# ── Spacing ────────────────────────────────────────────────────────────────
LINE_HEIGHT_BODY = 6         # mm between body lines
LINE_HEIGHT_H1 = 10
LINE_HEIGHT_H2 = 8
PARA_SPACING = 4             # mm between paragraphs
SECTION_SPACING = 8          # mm before/after headings

# ── Callout box ────────────────────────────────────────────────────────────
CALLOUT_PADDING = 5
CALLOUT_BORDER_WIDTH = 0.5

# ── Price / Sell page ──────────────────────────────────────────────────────
PRICE = "$47"
PRODUCT_NAME = "The Claude AI Money Machine"
PRODUCT_SUBTITLE = "How to Build Real Income Streams with Claude AI"
AUTHOR_NAME = "Frank Gerv"
AUTHOR_TITLE = "Founder, Nova Dev Automation"
AUTHOR_BIO = (
    "Frank Gerv helps small businesses automate their operations using AI. "
    "He has built Nova Dev Automation from scratch using the exact strategies in this guide."
)
WEBSITE = "novadevautomation.com"
DISCOUNT_CODE = "NOVAPDF20"
UPSELL_TEXT = (
    f"Ready to have us do it for you? Visit {WEBSITE} and use code {DISCOUNT_CODE} "
    "for 20% off your first month of our Done-For-You AI Automation service."
)
