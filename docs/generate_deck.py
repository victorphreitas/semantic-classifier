from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
import copy

# ── Palette ──────────────────────────────────────────────────────────────────
BG        = RGBColor(0x09, 0x0E, 0x1A)   # near-black navy
ACCENT    = RGBColor(0x38, 0xBD, 0xF8)   # electric blue
WHITE     = RGBColor(0xFF, 0xFF, 0xFF)
GREY      = RGBColor(0x94, 0xA3, 0xB8)
RED       = RGBColor(0xEF, 0x44, 0x44)
GREEN     = RGBColor(0x34, 0xD3, 0x99)
ORANGE    = RGBColor(0xF9, 0x73, 0x16)

W = Inches(13.33)
H = Inches(7.5)

prs = Presentation()
prs.slide_width  = W
prs.slide_height = H

BLANK = prs.slide_layouts[6]   # completely blank layout


def add_slide():
    sl = prs.slides.add_slide(BLANK)
    bg = sl.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = BG
    return sl


def txbox(slide, text, left, top, width, height,
          size=28, bold=False, color=WHITE, align=PP_ALIGN.LEFT,
          italic=False):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return tb


def accent_bar(slide, top=Inches(0.18)):
    """Thin horizontal accent line at top."""
    line = slide.shapes.add_shape(
        1,  # MSO_SHAPE_TYPE.RECTANGLE
        Inches(0.5), top, Inches(12.33), Pt(3)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = ACCENT
    line.line.fill.background()


def label(slide, text, left, top):
    """Small uppercase label in accent color."""
    txbox(slide, text, left, top, Inches(10), Inches(0.4),
          size=11, bold=True, color=ACCENT)


def big_number(slide, number, sub, left, top):
    txbox(slide, number, left, top, Inches(6), Inches(1.6),
          size=96, bold=True, color=WHITE)
    txbox(slide, sub, left, top + Inches(1.55), Inches(6), Inches(0.5),
          size=16, color=GREY)


def divider(slide, top):
    line = slide.shapes.add_shape(1, Inches(0.5), top, Inches(12.33), Pt(1))
    line.fill.solid()
    line.fill.fore_color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    line.line.fill.background()


# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 1 — TITLE / HOOK
# ─────────────────────────────────────────────────────────────────────────────
sl = add_slide()
accent_bar(sl)

txbox(sl, "AURIS INTELLIGENCE",
      Inches(0.5), Inches(1.8), Inches(12), Inches(1.2),
      size=64, bold=True, color=WHITE)

txbox(sl, "Sovereign AI for Telecom Operations",
      Inches(0.5), Inches(3.1), Inches(10), Inches(0.7),
      size=26, color=ACCENT)

txbox(sl, "280,000+ complaints cleared in production  ·  Zero human review",
      Inches(0.5), Inches(3.95), Inches(11), Inches(0.6),
      size=17, color=GREY, italic=True)

txbox(sl, "CONFIDENTIAL  —  EDWIN / VICTOR",
      Inches(0.5), Inches(6.8), Inches(8), Inches(0.4),
      size=11, color=RGBColor(0x33, 0x4C, 0x60))


# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 2 — THE PROBLEM
# ─────────────────────────────────────────────────────────────────────────────
sl = add_slide()
accent_bar(sl)
label(sl, "THE PROBLEM", Inches(0.5), Inches(0.55))

txbox(sl, "Every day, thousands of complaints\narrive as raw, unstructured text.",
      Inches(0.5), Inches(1.1), Inches(8), Inches(1.5),
      size=36, bold=True, color=WHITE)

txbox(sl, "Humans read them. Humans tag them. Humans route them.\nAt $35/hr, that's a nine-figure annual waste for a top-tier operator.",
      Inches(0.5), Inches(2.75), Inches(10), Inches(1.0),
      size=19, color=GREY)

# Three pain pills
pills = [
    ("80%",  "of triage is\nrepetitive & automatable"),
    ("72hrs", "avg. time to resolution\nwithout AI routing"),
    ("23%",  "customer churn linked\nto slow complaint handling"),
]
for i, (num, desc) in enumerate(pills):
    x = Inches(0.5 + i * 4.2)
    # box background
    box = sl.shapes.add_shape(1, x, Inches(4.1), Inches(3.8), Inches(2.8))
    box.fill.solid()
    box.fill.fore_color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    box.line.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    txbox(sl, num,
          x + Inches(0.15), Inches(4.25), Inches(3.5), Inches(1.0),
          size=52, bold=True, color=ACCENT)
    txbox(sl, desc,
          x + Inches(0.15), Inches(5.15), Inches(3.5), Inches(0.9),
          size=13, color=GREY)


# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 3 — THE COST AT SCALE
# ─────────────────────────────────────────────────────────────────────────────
sl = add_slide()
accent_bar(sl)
label(sl, "COST AT ETISALAT SCALE", Inches(0.5), Inches(0.55))

txbox(sl, "The math is brutal.",
      Inches(0.5), Inches(1.1), Inches(8), Inches(0.8),
      size=38, bold=True, color=WHITE)

rows = [
    ("10,000",   "complaints / day   (conservative estimate)"),
    ("× $17.50", "cost per manual review  (3 min @ $35/hr)"),
    ("× 365",    "days/year"),
    ("= $63.9M", "annual triage cost  —  pure waste"),
]
for i, (val, desc) in enumerate(rows):
    y = Inches(2.15 + i * 1.0)
    col = ACCENT if i == len(rows) - 1 else WHITE
    txbox(sl, val,  Inches(0.5),  y, Inches(2.8), Inches(0.75),
          size=30, bold=True, color=col)
    txbox(sl, desc, Inches(3.5), y, Inches(8.5), Inches(0.75),
          size=18, color=GREY)
    if i < len(rows) - 1:
        divider(sl, y + Inches(0.78))

txbox(sl, "And that's before accounting for churn, SLA fines, or regulatory penalties.",
      Inches(0.5), Inches(6.35), Inches(12), Inches(0.6),
      size=14, color=GREY, italic=True)


# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 4 — THE SOLUTION
# ─────────────────────────────────────────────────────────────────────────────
sl = add_slide()
accent_bar(sl)
label(sl, "THE SOLUTION", Inches(0.5), Inches(0.55))

txbox(sl, "Auris Intelligence",
      Inches(0.5), Inches(1.1), Inches(9), Inches(1.0),
      size=52, bold=True, color=WHITE)

txbox(sl, "A two-tier AI system deployed entirely on-premise.\nClassifies every complaint in milliseconds. Raw data never leaves your walls.",
      Inches(0.5), Inches(2.2), Inches(10), Inches(0.9),
      size=19, color=GREY)

# Tier boxes
tiers = [
    ("TIER 1 — LOCAL ML ENGINE",
     "185,440 labeled telecom examples\nFAISS vector search  ·  fully offline\nZero cloud dependency  ·  zero variable cost\n\nJob: classify every complaint instantly",
     ACCENT),
    ("TIER 2 — AI EXECUTIVE LAYER",
     "GPT-4o-mini  ·  aggregated data only\n3 C-suite agent personas\nCRO  ·  VP Engineering  ·  Dir. Finance\n\nJob: turn data into boardroom directives",
     GREEN),
]
for i, (title, body, col) in enumerate(tiers):
    x = Inches(0.5 + i * 6.5)
    box = sl.shapes.add_shape(1, x, Inches(3.3), Inches(6.0), Inches(3.8))
    box.fill.solid()
    box.fill.fore_color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    box.line.color.rgb = col

    # colored top accent
    top_bar = sl.shapes.add_shape(1, x, Inches(3.3), Inches(6.0), Pt(4))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = col
    top_bar.line.fill.background()

    txbox(sl, title,
          x + Inches(0.15), Inches(3.45), Inches(5.7), Inches(0.55),
          size=12, bold=True, color=col)
    txbox(sl, body,
          x + Inches(0.15), Inches(4.05), Inches(5.7), Inches(2.8),
          size=14, color=GREY)

txbox(sl, "Raw PII stays local.  Only aggregate summaries reach the cloud layer.",
      Inches(0.5), Inches(7.05), Inches(12), Inches(0.35),
      size=12, color=RGBColor(0x33, 0x4C, 0x60), italic=True)


# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 5 — HOW IT WORKS (3 STEPS)
# ─────────────────────────────────────────────────────────────────────────────
sl = add_slide()
accent_bar(sl)
label(sl, "HOW IT WORKS", Inches(0.5), Inches(0.55))

txbox(sl, "Upload  →  Classify  →  Act.",
      Inches(0.5), Inches(1.1), Inches(10), Inches(0.9),
      size=44, bold=True, color=WHITE)

steps = [
    ("01", "UPLOAD",
     "Drop any Excel or CSV file.\nOne column required: complaint text.\nNo integration project. No IT roadmap."),
    ("02", "CLASSIFY",
     "185,440-vector FAISS index runs locally.\nEvery row gets a category + confidence score.\n1,000 tickets processed in under 30 seconds."),
    ("03", "ACT",
     "Live KPI dashboard  +  risk heatmap.\n3 AI C-suite agents deliver boardroom directives.\nDownload the classified file — ready for ops."),
]
for i, (num, title, body) in enumerate(steps):
    x = Inches(0.5 + i * 4.2)
    box = sl.shapes.add_shape(1, x, Inches(2.25), Inches(3.9), Inches(4.65))
    box.fill.solid()
    box.fill.fore_color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    box.line.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    txbox(sl, num,
          x + Inches(0.2), Inches(2.4), Inches(1), Inches(0.7),
          size=36, bold=True, color=ACCENT)
    txbox(sl, title,
          x + Inches(0.2), Inches(3.0), Inches(3.5), Inches(0.5),
          size=14, bold=True, color=WHITE)
    txbox(sl, body,
          x + Inches(0.2), Inches(3.55), Inches(3.6), Inches(2.4),
          size=13, color=GREY)

txbox(sl, "→",
      Inches(4.25), Inches(3.8), Inches(0.5), Inches(0.5),
      size=28, bold=True, color=ACCENT, align=PP_ALIGN.CENTER)
txbox(sl, "→",
      Inches(8.45), Inches(3.8), Inches(0.5), Inches(0.5),
      size=28, bold=True, color=ACCENT, align=PP_ALIGN.CENTER)


# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 6 — LIVE DEMO
# ─────────────────────────────────────────────────────────────────────────────
sl = add_slide()
accent_bar(sl)

# Center everything
txbox(sl, "[ LIVE DEMO ]",
      Inches(0.5), Inches(2.4), Inches(12.33), Inches(1.4),
      size=72, bold=True, color=ACCENT, align=PP_ALIGN.CENTER)

txbox(sl, "Upload  ·  Watch it classify  ·  Summon the AI war room",
      Inches(0.5), Inches(4.0), Inches(12.33), Inches(0.7),
      size=20, color=GREY, align=PP_ALIGN.CENTER, italic=True)

txbox(sl, "1,000 rows  ·  <30 seconds  ·  80%+ automation rate",
      Inches(0.5), Inches(5.0), Inches(12.33), Inches(0.6),
      size=16, color=RGBColor(0x33, 0x4C, 0x60), align=PP_ALIGN.CENTER)


# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 7 — THE PROOF
# ─────────────────────────────────────────────────────────────────────────────
sl = add_slide()
accent_bar(sl)
label(sl, "PROOF OF CONCEPT — IN PRODUCTION", Inches(0.5), Inches(0.55))

txbox(sl, "We didn't demo this.\nWe ran it.",
      Inches(0.5), Inches(1.2), Inches(8), Inches(1.5),
      size=44, bold=True, color=WHITE)

# Big number
big_number(sl, "280,000+", "customer complaints cleared  —  major telco, Brazil",
           Inches(0.5), Inches(3.0))

txbox(sl, "Zero human reviewers required.\nFully autonomous classification  ·  Backlog from months to zero.",
      Inches(0.5), Inches(5.1), Inches(10), Inches(0.9),
      size=18, color=GREY)

txbox(sl, "This is not a pilot. This is a production receipt.",
      Inches(0.5), Inches(6.2), Inches(10), Inches(0.6),
      size=16, bold=True, color=ACCENT, italic=True)


# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 8 — THE ROI
# ─────────────────────────────────────────────────────────────────────────────
sl = add_slide()
accent_bar(sl)
label(sl, "ROI — CONSERVATIVE ESTIMATE", Inches(0.5), Inches(0.55))

txbox(sl, "80% automation = $51M saved per year.",
      Inches(0.5), Inches(1.1), Inches(10), Inches(0.85),
      size=38, bold=True, color=WHITE)

calc_rows = [
    ("10,000 complaints/day",        "input volume"),
    ("80% automated  (validated)",   "production baseline"),
    ("8,000 tickets/day × $17.50",   "cost eliminated daily"),
    ("= $140,000/day",               "daily savings"),
    ("= $51.1M / year",              "annual impact"),
]
for i, (val, desc) in enumerate(calc_rows):
    y = Inches(2.2 + i * 0.82)
    is_last = i == len(calc_rows) - 1
    col_v = GREEN if is_last else WHITE
    col_d = GREY
    txbox(sl, val,  Inches(0.5), y, Inches(5.5), Inches(0.7),
          size=20, bold=is_last, color=col_v)
    txbox(sl, desc, Inches(6.2), y, Inches(6.5), Inches(0.7),
          size=16, color=col_d)
    if not is_last:
        divider(sl, y + Inches(0.68))

txbox(sl, "Doesn't include: churn reduction  ·  SLA compliance  ·  regulatory risk mitigation",
      Inches(0.5), Inches(6.55), Inches(12), Inches(0.55),
      size=13, color=RGBColor(0x33, 0x4C, 0x60), italic=True)


# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 9 — DATA SOVEREIGNTY (THE DIFFERENTIATOR)
# ─────────────────────────────────────────────────────────────────────────────
sl = add_slide()
accent_bar(sl)
label(sl, "THE MOAT — DATA SOVEREIGNTY", Inches(0.5), Inches(0.55))

txbox(sl, "No UAE telco will send\ncustomer data to a cloud vendor.",
      Inches(0.5), Inches(1.1), Inches(9), Inches(1.5),
      size=36, bold=True, color=WHITE)

txbox(sl, "Auris runs entirely on-premise. No API calls for classification. No data residency risk.\nNCA compliance is built into the architecture — not bolted on.",
      Inches(0.5), Inches(2.75), Inches(11.5), Inches(0.9),
      size=17, color=GREY)

cols = [
    ("SaaS Competitors\n(Salesforce, ServiceNow, Zendesk AI)",
     "✗  Data leaves the country\n✗  Cloud dependency\n✗  Subscription lock-in\n✗  NCA compliance risk",
     RED),
    ("Auris Intelligence",
     "✓  Fully on-premise\n✓  Zero external ML calls\n✓  One-time license model\n✓  Data stays in your datacenter",
     GREEN),
]
for i, (title, body, col) in enumerate(cols):
    x = Inches(0.5 + i * 6.5)
    box = sl.shapes.add_shape(1, x, Inches(3.85), Inches(6.0), Inches(3.3))
    box.fill.solid()
    box.fill.fore_color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    box.line.color.rgb = col

    top_bar = sl.shapes.add_shape(1, x, Inches(3.85), Inches(6.0), Pt(4))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = col
    top_bar.line.fill.background()

    txbox(sl, title, x + Inches(0.2), Inches(4.0), Inches(5.6), Inches(0.7),
          size=12, bold=True, color=col)
    txbox(sl, body,  x + Inches(0.2), Inches(4.75), Inches(5.6), Inches(2.1),
          size=15, color=GREY)


# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 10 — THE PLAY
# ─────────────────────────────────────────────────────────────────────────────
sl = add_slide()
accent_bar(sl)
label(sl, "THE PLAY", Inches(0.5), Inches(0.55))

txbox(sl, "Incorporate in Dubai.\nSplit the roles. Own the market.",
      Inches(0.5), Inches(1.1), Inches(9), Inches(1.6),
      size=40, bold=True, color=WHITE)

roles = [
    ("VICTOR", "CTO / Technical Delivery",
     "Product  ·  Deployment  ·  Custom training per client"),
    ("EDWIN",  "CEO / Commercial",
     "Network  ·  Introductions  ·  Deal structure"),
]
for i, (name, role, desc) in enumerate(roles):
    x = Inches(0.5 + i * 6.5)
    box = sl.shapes.add_shape(1, x, Inches(2.9), Inches(6.0), Inches(2.8))
    box.fill.solid()
    box.fill.fore_color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    box.line.color.rgb = ACCENT

    txbox(sl, name, x + Inches(0.2), Inches(3.05), Inches(5.6), Inches(0.55),
          size=22, bold=True, color=WHITE)
    txbox(sl, role, x + Inches(0.2), Inches(3.55), Inches(5.6), Inches(0.45),
          size=13, bold=True, color=ACCENT)
    txbox(sl, desc, x + Inches(0.2), Inches(4.05), Inches(5.6), Inches(0.6),
          size=13, color=GREY)

# Business model
txbox(sl, "Business Model",
      Inches(0.5), Inches(5.85), Inches(5), Inches(0.45),
      size=13, bold=True, color=WHITE)
bm_rows = [
    "Enterprise license:  $500K – $2M per operator",
    "Deployment & training:  $150K – $300K  (one-time)",
    "Annual support:  20% of license  (retraining included)",
    "Year 1  (2 clients):  $2.5M – $4.6M revenue",
]
for i, row in enumerate(bm_rows):
    col = GREEN if i == len(bm_rows) - 1 else GREY
    txbox(sl, row,
          Inches(0.5), Inches(6.3 + i * 0.28), Inches(12.3), Inches(0.32),
          size=13, color=col)


# ─────────────────────────────────────────────────────────────────────────────
# SLIDE 11 — THE ASK (CLOSER)
# ─────────────────────────────────────────────────────────────────────────────
sl = add_slide()
accent_bar(sl)

txbox(sl, "I already did this\nwithout you.",
      Inches(0.5), Inches(1.4), Inches(10), Inches(2.2),
      size=64, bold=True, color=WHITE)

txbox(sl, "Imagine what we do together.",
      Inches(0.5), Inches(3.75), Inches(10), Inches(0.9),
      size=40, bold=True, color=ACCENT)

txbox(sl, "The product is built. The market is open. The only thing missing is us — in the same room, with the right doors.",
      Inches(0.5), Inches(4.85), Inches(11), Inches(0.75),
      size=17, color=GREY, italic=True)

txbox(sl, "AURIS INTELLIGENCE  ·  aurisintelligence.com",
      Inches(0.5), Inches(6.8), Inches(8), Inches(0.4),
      size=11, color=RGBColor(0x33, 0x4C, 0x60))


# ─────────────────────────────────────────────────────────────────────────────
# SAVE
# ─────────────────────────────────────────────────────────────────────────────
out = "/home/victor/Desktop/Projects/semantic-classifier-mvp/docs/Auris_Intelligence_Deck.pptx"
prs.save(out)
print(f"Saved: {out}")
print(f"Slides: {len(prs.slides)}")
