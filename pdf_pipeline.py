"""Shared helpers for filling the LaTeX worksheet template and compiling PDFs."""

import re
import subprocess
from datetime import datetime
from pathlib import Path
from string import Template

from layout import (
    ANSWER_GROUP_ITEMSEP,
    ANSWER_ITEMSEP,
    ANSWER_KEEP,
    ANSWER_LABEL_SEP_CM,
    ANSWER_LABEL_WIDTH_CM,
    ANSWER_SECTION_AFTER,
    ANSWER_TITLE_AFTER,
    COLUMN_SEP,
    FOOT_SKIP,
    INSTRUCTIONS_AFTER,
    MARGIN_BOTTOM,
    MARGIN_LEFT,
    MARGIN_RIGHT,
    MARGIN_TOP,
    PAPER_HEIGHT_MM,
    PAPER_WIDTH_MM,
    SECTION_AFTER,
    SECTION_INSTRUCTIONS_AFTER,
    SECTION_KEEP,
    SECTION_TITLE_AFTER,
    TITLE_AFTER,
)

# Project root (directory containing this module)
ROOT = Path(__file__).resolve().parent
# Shared worksheet template with string.Template placeholders
TEMPLATE_FILE = ROOT / "templates" / "worksheet.tex"
# Multi-section worksheet template (grouped by exercise type)
GROUPED_TEMPLATE_FILE = ROOT / "templates" / "grouped_worksheet.tex"
# Intermediate LaTeX artifacts removed after a successful compile
LATEX_ARTIFACT_EXTS = (".tex", ".log", ".aux")


def rigid_length(length):
    """Return a LaTeX length that will not stretch or shrink.

    Column balancing stretches flexible gaps, so two exercises in the same
    section could end up farther apart than the value set in layout.py.
    """
    return f"{length} plus 0pt minus 0pt"


def page_fields():
    """Template fields shared by both worksheet layouts. Values live in layout.py."""
    return {
        # Fixed A4 media box. See PAPER_WIDTH_MM in layout.py.
        "paper_width": f"{PAPER_WIDTH_MM}mm",
        "paper_height": f"{PAPER_HEIGHT_MM}mm",
        "margin_left": MARGIN_LEFT,
        "margin_right": MARGIN_RIGHT,
        "margin_top": MARGIN_TOP,
        "margin_bottom": MARGIN_BOTTOM,
        "foot_skip": FOOT_SKIP,
        "column_sep": COLUMN_SEP,
        "title_after": TITLE_AFTER,
        "instructions_after": INSTRUCTIONS_AFTER,
    }


def _media_boxes(pdf_path):
    """Return (width, height) in PDF points for each inline MediaBox."""
    raw = Path(pdf_path).read_bytes()
    # pdfTeX writes the page box inline. Letter is 612 x 792; A4 is about 595 x 842.
    found = re.findall(
        rb"/MediaBox\s*\[\s*(-?[0-9.]+)\s+(-?[0-9.]+)\s+(-?[0-9.]+)\s+(-?[0-9.]+)\s*\]",
        raw,
    )
    boxes = []
    for x0, y0, x1, y1 in found:
        boxes.append((float(x1) - float(x0), float(y1) - float(y0)))
    return boxes


def _is_a4(width_pt, height_pt):
    """True when a media box matches A4 portrait within a couple of points."""
    # 1 PDF point is 1/72 inch. 25.4mm is one inch.
    expected_w = PAPER_WIDTH_MM * 72 / 25.4
    expected_h = PAPER_HEIGHT_MM * 72 / 25.4
    return abs(width_pt - expected_w) <= 2.0 and abs(height_pt - expected_h) <= 2.0


def format_enumerate_items(bodies, *, keep_together=True):
    """Turn item body strings into indented \\item lines for the template.

    When keep_together is True, wrap each item in a top-aligned minipage so a
    multi-line exercise cannot split across multicols columns. Answer keys skip
    the minipage so lookup values pack more tightly.
    """
    if keep_together:
        return "\n".join(
            rf"    \item \begin{{minipage}}[t]{{\linewidth}}{body}\end{{minipage}}"
            for body in bodies
        )
    return "\n".join(f"    \\item {body}" for body in bodies)


def wrap_in_columns(inner, column_count):
    """Wrap inner LaTeX in multicols only when more than one column is used.

    A 1-column multicols environment still balances like a multi-column
    list and can place the next item beside the current one. A plain
    enumerate keeps each exercise in a single column.
    """
    count = int(column_count)
    if count <= 1:
        return inner
    return (
        f"\\begin{{multicols}}{{{count}}}\n"
        f"{inner}"
        "\\end{multicols}\n"
    )


def format_inline_answers(bodies):
    """Join numbered answers on one line for a compact lookup key."""
    return r" \quad ".join(
        f"{i}. {body}"
        for i, body in enumerate(bodies, 1)
    )


def build_answers_section(answer_bodies, *, column_count, itemsep=None):
    """
    Build a new-page answer key section for the worksheet template.
    Standalone sheets use a small-type list; combined sheets use the
    grouped compact key instead.

    itemsep defaults to ANSWER_ITEMSEP. The key is a lookup page, so the
    gap stays small. Pass another length only for a one-off sheet.
    """
    # Lookup rows, not a writing strip. See ANSWER_ITEMSEP in layout.py.
    gap = ANSWER_ITEMSEP if itemsep is None else itemsep
    items = format_enumerate_items(answer_bodies, keep_together=False)
    enum = (
        f"\\begin{{enumerate}}[label=\\arabic*., "
        f"itemsep={rigid_length(gap)}, topsep=0pt, parsep=0pt, partopsep=0pt]\n"
        f"{items}\n"
        "\\end{enumerate}\n"
    )
    return (
        "\\newpage\n"
        f"\\noindent\\textbf{{Answer Key}}\\\\[{ANSWER_TITLE_AFTER}]\n"
        "\\begingroup\n"
        "\\footnotesize\n"
        f"{wrap_in_columns(enum, column_count)}"
        "\\endgroup\n"
    )


def build_group_section(
    *,
    group_number,
    title,
    instructions,
    item_bodies,
    column_count,
    itemsep,
    include_vspace=True,
    compact=False,
):
    """
    Build one numbered group: header, instructions, and an enumerate that
    restarts at 1. item_bodies are already-formatted \\item contents.

    compact=True is for the answer key: tighter headers, gaps, and no minipage.
    """
    items = format_enumerate_items(item_bodies, keep_together=not compact)
    if compact:
        # Answer key: compact lookup, still a clear break between typed sections.
        # Lengths are ANSWER_* in layout.py.
        vspace = f"\\vspace{{{ANSWER_SECTION_AFTER}}}\n" if include_vspace else ""
        keep = f"\\Needspace{{{ANSWER_KEEP}}}\n"
        title_skip = SECTION_TITLE_AFTER
        after_header = ANSWER_TITLE_AFTER
        # Compact lists are lookup rows, so ignore the exercise writing strip.
        gap = ANSWER_ITEMSEP
    else:
        # Questions: title and instructions stay close. The writing strip is
        # the enumerate itemsep (EXERCISE_ITEMSEP), not the header gaps.
        vspace = f"\\vspace{{{SECTION_AFTER}}}\n" if include_vspace else ""
        keep = f"\\Needspace{{{SECTION_KEEP}}}\n"
        title_skip = SECTION_TITLE_AFTER
        after_header = SECTION_INSTRUCTIONS_AFTER
        gap = itemsep
    # Question groups include instructions; answer groups omit them.
    # \\* forbids a page break after the header so it cannot sit alone.
    if instructions:
        header = (
            f"{keep}"
            f"\\noindent\\textbf{{{group_number}. {title}}}\\\\*[{title_skip}]\n"
            f"\\noindent {instructions}\\\\*[{after_header}]\n"
        )
    else:
        header = (
            f"{keep}"
            f"\\noindent\\textbf{{{group_number}. {title}}}\\\\*[{after_header}]\n"
        )
    # Rigid itemsep so column balancing cannot stretch some gaps and not others.
    # Do not cancel the last itemsep: enumitem `after` only hits the last
    # list item (usually the right column), which made some section gaps smaller.
    enum = (
        f"\\begin{{enumerate}}[label=\\textbf{{\\arabic*.}}, "
        f"itemsep={rigid_length(gap)}, topsep=0pt, parsep=0pt, "
        f"partopsep=0pt]\n"
        f"{items}\n"
        "\\end{enumerate}\n"
    )
    return f"{header}{wrap_in_columns(enum, column_count)}{vspace}"


def build_grouped_answers_section(groups):
    """
    Build a one-page lookup key: small type, two columns, one block per group.

    Each entry in groups is a dict with keys:
    group_number, title, answer_bodies. column_count is accepted and ignored;
    the key is one full-width row per group. Gaps come from layout.py.
    """
    if not groups:
        return ""

    items = []
    for group in groups:
        answers = format_inline_answers(group["answer_bodies"])
        items.append(
            f"\\item[{group['group_number']}. {group['title']}] {answers}\n"
        )

    # Label width plus the gap before the answers. They must add up, or the
    # title overlaps the first answer on a sameline description.
    label_width = f"{ANSWER_LABEL_WIDTH_CM:.2f}cm"
    label_sep = f"{ANSWER_LABEL_SEP_CM:.2f}cm"
    left_margin = f"{ANSWER_LABEL_WIDTH_CM + ANSWER_LABEL_SEP_CM:.2f}cm"
    # Full-width rows. Same type size as the questions; only the page title is bold.
    # The row gap is ANSWER_GROUP_ITEMSEP: enough to separate groups, not to write in.
    return (
        "\\newpage\n"
        f"\\noindent\\textbf{{Answer Key}}\\\\[{ANSWER_TITLE_AFTER}]\n"
        "\\begingroup\n"
        "\\raggedright\n"
        "\\begin{description}["
        "font=\\normalfont, style=sameline, "
        f"leftmargin={left_margin}, labelwidth={label_width}, labelsep={label_sep}, "
        f"itemsep={rigid_length(ANSWER_GROUP_ITEMSEP)}, "
        "parsep=0pt, topsep=0pt, partopsep=0pt]\n"
        f"{''.join(items)}"
        "\\end{description}\n"
        "\\endgroup\n"
    )


def render_worksheet(
    *,
    title,
    instructions,
    column_count,
    itemsep,
    items,
    answers_section="",
):
    """Fill templates/worksheet.tex and return the complete LaTeX source."""
    columns_begin = ""
    columns_end = ""
    if int(column_count) > 1:
        columns_begin = f"\\begin{{multicols}}{{{column_count}}}\n"
        columns_end = "\\end{multicols}\n"
    # itemsep is the writing strip. page_fields() supplies margins and title gaps.
    return Template(TEMPLATE_FILE.read_text(encoding="utf-8")).substitute(
        **page_fields(),
        title=title,
        instructions=instructions,
        columns_begin=columns_begin,
        columns_end=columns_end,
        itemsep=rigid_length(itemsep),
        items=items,
        answers_section=answers_section,
    )


def render_grouped_worksheet(
    *,
    title,
    body,
    answers_section="",
    instructions="",
):
    """Fill templates/grouped_worksheet.tex and return the complete LaTeX source."""
    # instructions kept for API compatibility; combined sheets leave it unused
    _ = instructions
    return Template(GROUPED_TEMPLATE_FILE.read_text(encoding="utf-8")).substitute(
        **page_fields(),
        title=title,
        body=body,
        answers_section=answers_section,
    )


def write_and_compile(latex_content, output_prefix, *, working_directory=None):
    """
    Write a timestamped .tex file, run pdflatex, and clean artifacts on success.
    Returns the PDF path string when successful, otherwise None.
    """
    # Default to the project root so scripts and pipeline share one output folder
    cwd = Path(working_directory) if working_directory else ROOT
    output_base = f"{output_prefix}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
    tex_file = f"{output_base}.tex"
    pdf_file = f"{output_base}.pdf"
    tex_path = cwd / tex_file
    pdf_path = cwd / pdf_file

    # Persist the generated LaTeX source next to the eventual PDF
    tex_path.write_text(latex_content, encoding="utf-8")

    # Compile from the output directory so relative paths stay simple
    result = subprocess.run(
        ["pdflatex", tex_file],
        capture_output=True,
        text=True,
        cwd=cwd,
    )

    if pdf_path.exists():
        # Reject a letter-size file even if pdflatex exited cleanly.
        boxes = _media_boxes(pdf_path)
        if not boxes or any(not _is_a4(width, height) for width, height in boxes):
            print(
                "Failed to generate PDF: page size is not A4 "
                f"({PAPER_WIDTH_MM}mm x {PAPER_HEIGHT_MM}mm). "
                f"Media boxes in points: {boxes or 'none found'}"
            )
            print("Output:\n", result.stdout, "\nErrors:\n", result.stderr)
            return None
        # Drop intermediate files; keep only the PDF
        for ext in LATEX_ARTIFACT_EXTS:
            artifact = cwd / f"{output_base}{ext}"
            if artifact.exists():
                artifact.unlink()
        print(f"\nPDF generated successfully (A4): {pdf_file}")
        return pdf_file

    print("Failed to generate PDF. Output:\n", result.stdout, "\nErrors:\n", result.stderr)
    return None
