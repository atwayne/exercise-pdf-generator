"""Page spacing for A4 worksheets.

Edit this file to change how the printed page is spaced. Every generator
reads these values, so one edit updates standalone sheets and combined sheets.

Lengths are LaTeX dimensions. Centimetres match an A4 ruler.
Leave each value as a single length (for example "1.0cm"). The pipeline
keeps gaps rigid so a short column cannot stretch some of them.

What to widen or tighten:
- Exercise writing room is EXERCISE_ITEMSEP (the empty strip under each problem).
- Titles, instructions, and the answer key stay small, because nobody pencils there.
- Page edges are the MARGIN_* values. Keep them small so the spare paper
  sits next to the problems rather than in the border.
"""

# --- Paper ----------------------------------------------------------------
# Every worksheet is A4. These are the PDF page size, not the margins.
# 210mm by 297mm. Do not switch this to letter.

# Page width passed to LaTeX and checked on the finished PDF.
PAPER_WIDTH_MM = 210
# Page height passed to LaTeX and checked on the finished PDF.
PAPER_HEIGHT_MM = 297

# --- Page edges -----------------------------------------------------------
# A4 is 21.0cm by 29.7cm. These are much tighter than a 1in (2.54cm) margin.
# Bottom is a little taller so the page number still clears the paper edge.

# Left edge of the text block.
MARGIN_LEFT = "1.15cm"
# Right edge of the text block.
MARGIN_RIGHT = "1.15cm"
# Top edge. No running header, so this can sit close to the paper.
MARGIN_TOP = "0.90cm"
# Bottom edge, including room for the page number.
MARGIN_BOTTOM = "1.40cm"
# Distance from the text block down to the page number.
FOOT_SKIP = "0.90cm"

# Gutter between columns. Wide enough that a penciled digit does not cross over.
COLUMN_SEP = "0.70cm"

# --- Title and instructions (not a writing area) --------------------------

# Space under the worksheet title, before the instruction line or first section.
TITLE_AFTER = "0.16cm"
# Space under the instruction line, before the first exercise.
INSTRUCTIONS_AFTER = "0.20cm"

# --- Exercises (this is where the student writes) -------------------------

# Empty strip between problems. About a full pencil line on A4.
EXERCISE_ITEMSEP = "1.00cm"

# --- Section chrome on a combined worksheet (not a writing area) ----------

# Space under a section title, before its instruction line.
SECTION_TITLE_AFTER = "0.04cm"
# Space under a section's instruction line, before its first exercise.
SECTION_INSTRUCTIONS_AFTER = "0.08cm"
# Space after a section, before the next section title.
SECTION_AFTER = "0.32cm"
# Keep at least this much room with a section header, so the header
# is not stranded at the bottom of a page without an exercise.
SECTION_KEEP = "5.0cm"

# --- Answer key (lookup only, not a writing area) -------------------------

# Space under the "Answer Key" heading.
ANSWER_TITLE_AFTER = "0.14cm"
# Space between answers on a standalone answer page.
ANSWER_ITEMSEP = "0.18cm"
# Space between answer groups on a combined answer page.
ANSWER_GROUP_ITEMSEP = "0.28cm"
# Space after one compact section when a grouped key is built item by item.
ANSWER_SECTION_AFTER = "0.10cm"
# Keep a compact header with its first line.
ANSWER_KEEP = "2.2cm"
# Width of the group title on the combined answer page ("1. Averages").
# The answers start just to the right of this width plus ANSWER_LABEL_SEP_CM.
ANSWER_LABEL_WIDTH_CM = 5.00
# Gap between that group title and the first answer.
ANSWER_LABEL_SEP_CM = 0.25
