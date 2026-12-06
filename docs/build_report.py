"""Build the report figures and PDF from validated audit tables and Markdown."""
from __future__ import annotations

import argparse
import csv
import html
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
REPORT = Path(__file__).with_name("SCIENTIFIC_REPORT.md")
PDF = Path(__file__).with_name("SCIENTIFIC_REPORT.pdf")
FIGURES = Path(__file__).with_name("figures")
BLUE = "#365f91"
ORANGE = "#d47b35"
TEAL = "#438b79"
GREY = "#9099a4"
INK = "#263445"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def build_figures(audit_dir: Path) -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "axes.labelcolor": INK,
        "text.color": INK,
        "axes.edgecolor": "#c5ccd3",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })

    sensitivity = read_csv(audit_dir / "constant_population_sensitivity.csv")
    sensitivity.sort(key=lambda row: int(row["n_benchmarks"]))
    labels = [row["benchmark_set"] for row in sensitivity]
    shares = [float(row["dominated_pct"]) for row in sensitivity]
    fig, ax = plt.subplots(figsize=(8, 4.1), layout="constrained")
    bars = ax.bar(labels, shares, color=[BLUE, "#537ca8", "#7594b3", ORANGE])
    ax.set_ylim(0, 70)
    ax.set_ylabel("Dominated configurations (%)")
    ax.set_xlabel("Measured capability panel")
    ax.set_title("Dominance falls as the same 37-configuration cohort is tested more strictly")
    for bar, row in zip(bars, sensitivity):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.2,
            f'{row["n_dominated"]}/37  ({row["dominated_pct"]}%)',
            ha="center",
            va="bottom",
            fontsize=8,
        )
    fig.savefig(FIGURES / "constant_population.png", dpi=180)
    plt.close(fig)

    workload = read_csv(audit_dir / "workload_comparison.csv")
    fig, ax = plt.subplots(figsize=(8.4, 4.4), layout="constrained")
    colors_by_policy = [GREY, ORANGE, BLUE, TEAL]
    bars = ax.barh(
        [row["policy"] for row in workload],
        [float(row["total_mwh_per_1b_prompts_each"]) for row in workload],
        color=colors_by_policy,
    )
    ax.invert_yaxis()
    ax.set_xlabel("Estimated total energy (MWh)")
    ax.set_title("Equal workload: one billion prompts for each of 37 configurations")
    max_value = max(float(row["total_mwh_per_1b_prompts_each"]) for row in workload)
    ax.set_xlim(0, max_value * 1.3)
    for bar, row in zip(bars, workload):
        delta = float(row["change_vs_B0_pct"])
        sign = "+" if delta > 0 else ""
        annotation = "B0 reference" if row["policy"].startswith("B0") else f"{sign}{delta:.1f}% vs B0"
        ax.text(
            bar.get_width() + max_value * 0.015,
            bar.get_y() + bar.get_height() / 2,
            f'{bar.get_width():,.0f}  |  {annotation}',
            va="center",
            fontsize=8,
        )
    fig.savefig(FIGURES / "workload_baselines.png", dpi=180)
    plt.close(fig)

    loco = read_csv(audit_dir / "leave_one_capability_out.csv")
    short_names = {
        "B1 indice global": "Global index (B1)",
        "B2 panel S5 prive de la capacite": "5-score panel (B2)",
        "CogniBudget panel S13 prive de la capacite": "CogniBudget (S13)",
    }
    fig, ax = plt.subplots(figsize=(8, 4.7), layout="constrained")
    point_colors = [ORANGE, BLUE, TEAL]
    for row, color in zip(loco, point_colors):
        x = float(row["coverage_pct"])
        y = float(row["regression_rate_on_hidden_capability_pct"])
        label = short_names.get(row["policy"], row["policy"])
        ax.scatter(x, y, s=90, color=color, edgecolor="white", linewidth=1.2, zorder=3)
        ax.annotate(label, (x, y), xytext=(7, 7), textcoords="offset points", fontsize=8)
    ax.set_xlim(0, 108)
    ax.set_ylim(0, 25)
    ax.set_xlabel("Recommendation coverage (%)")
    ax.set_ylabel("Hidden-capability regression among recommendations (%)")
    ax.set_title("Wider measured panels do not establish hidden-capability safety")
    ax.grid(axis="both", color="#e7eaee", linewidth=0.7)
    fig.savefig(FIGURES / "loco_hidden.png", dpi=180)
    plt.close(fig)

    rows = parse_selective_table(REPORT.read_text(encoding="utf-8"))
    names = [row[0] for row in rows]
    checks = [int(row[1]) for row in rows]
    early = [int(row[2]) for row in rows]
    ap = [float(row[3]) for row in rows]
    baseline_colors = [ORANGE if name == "Historical frequency" else BLUE for name in names]
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.4), layout="constrained")
    positions = range(len(names))
    axes[0].bar(positions, checks, color=baseline_colors)
    axes[0].set_ylabel("Checks")
    axes[0].set_title("Checks used")
    axes[1].bar(positions, early, color=baseline_colors)
    axes[1].set_ylabel("Pairs")
    axes[1].set_title("Regressions found within 2 checks")
    axes[2].bar(positions, ap, color=baseline_colors)
    axes[2].set_ylabel("Average precision")
    axes[2].set_ylim(0, 0.55)
    axes[2].set_title("Ranking quality")
    for ax in axes:
        ax.set_xticks(list(positions))
        ax.set_xticklabels(names, rotation=35, ha="right", fontsize=7)
        ax.grid(axis="y", color="#e7eaee", linewidth=0.7)
        ax.set_axisbelow(True)
    fig.suptitle("Selective replay: learned ordering does not beat the simple historical baseline")
    fig.savefig(FIGURES / "selective_evaluation.png", dpi=180)
    plt.close(fig)


def parse_selective_table(markdown: str) -> list[tuple[str, str, str, str, str]]:
    lines = markdown.splitlines()
    start = next(
        (index for index, line in enumerate(lines) if line.startswith("| Ordering policy |")),
        None,
    )
    if start is None:
        raise ValueError("Selective-evaluation results table was not found in the report.")
    rows: list[tuple[str, str, str, str, str]] = []
    for line in lines[start + 1 :]:
        if not line.startswith("|"):
            if rows:
                break
            continue
        cells = tuple(cell.strip() for cell in line.strip("|").split("|"))
        if len(cells) != 5 or set(cells[0]) <= {"-", ":"}:
            continue
        if cells[0] == "Ordering policy":
            continue
        rows.append(cells)  # type: ignore[arg-type]
    if not rows:
        raise ValueError("Selective-evaluation table contains no result rows.")
    return rows


def markdown_inline(text: str) -> str:
    links: dict[str, str] = {}

    def replace_link(match: re.Match[str]) -> str:
        token = f"LINKTOKEN{len(links)}END"
        label, target = match.group(1), match.group(2)
        if target.startswith("../"):
            target = (
                "https://github.com/aminajarraya284/CogniBudget-AI/blob/main/"
                + target.removeprefix("../")
            )
        links[token] = (
            f'<link href="{html.escape(target, quote=True)}" color="{BLUE}">'
            f"{html.escape(label)}</link>"
        )
        return token

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", replace_link, text)
    text = html.escape(text)
    for token, link in links.items():
        text = text.replace(token, link)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`([^`]+)`", r'<font name="ReportMono">\1</font>', text)
    text = re.sub(r"\*(.+?)\*", r"<i>\1</i>", text)
    return text


def pdf_styles():
    font_dir = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    pdfmetrics.registerFont(TTFont("ReportSans", str(font_dir / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("ReportSans-Bold", str(font_dir / "DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFont(TTFont("ReportMono", str(font_dir / "DejaVuSansMono.ttf")))
    pdfmetrics.registerFontFamily(
        "ReportSans",
        normal="ReportSans",
        bold="ReportSans-Bold",
        italic="ReportSans",
        boldItalic="ReportSans-Bold",
    )
    base = getSampleStyleSheet()
    styles = {
        "body": ParagraphStyle(
            "ReportBody",
            parent=base["BodyText"],
            fontName="ReportSans",
            fontSize=8.8,
            leading=13,
            textColor=colors.HexColor(INK),
            spaceAfter=7,
            alignment=TA_LEFT,
        ),
        "h1": ParagraphStyle(
            "ReportH1",
            fontName="ReportSans-Bold",
            fontSize=16,
            leading=20,
            textColor=colors.HexColor(BLUE),
            spaceBefore=13,
            spaceAfter=8,
            keepWithNext=True,
        ),
        "h2": ParagraphStyle(
            "ReportH2",
            fontName="ReportSans-Bold",
            fontSize=11.5,
            leading=15,
            textColor=colors.HexColor(INK),
            spaceBefore=9,
            spaceAfter=5,
            keepWithNext=True,
        ),
        "h3": ParagraphStyle(
            "ReportH3",
            fontName="ReportSans-Bold",
            fontSize=9.5,
            leading=13,
            textColor=colors.HexColor(INK),
            spaceBefore=7,
            spaceAfter=4,
            keepWithNext=True,
        ),
        "small": ParagraphStyle(
            "ReportSmall",
            fontName="ReportSans",
            fontSize=7.5,
            leading=10,
            textColor=colors.HexColor("#5b6673"),
            alignment=TA_LEFT,
            spaceAfter=6,
        ),
        "table": ParagraphStyle(
            "ReportTable",
            fontName="ReportSans",
            fontSize=7,
            leading=9,
            textColor=colors.HexColor(INK),
        ),
        "table_header": ParagraphStyle(
            "ReportTableHeader",
            fontName="ReportSans-Bold",
            fontSize=7,
            leading=9,
            textColor=colors.white,
        ),
        "code": ParagraphStyle(
            "ReportCode",
            fontName="ReportMono",
            fontSize=7.2,
            leading=10,
            leftIndent=8,
            rightIndent=8,
            backColor=colors.HexColor("#f1f4f7"),
            borderPadding=6,
            spaceBefore=3,
            spaceAfter=7,
        ),
    }
    return styles


def render_pdf() -> None:
    markdown = REPORT.read_text(encoding="utf-8")
    styles = pdf_styles()
    page_width, page_height = A4
    available_width = page_width - 1.35 * inch

    def page_footer(canvas, doc):
        canvas.saveState()
        if doc.page > 1:
            canvas.setFont("ReportSans", 7)
            canvas.setFillColor(colors.HexColor("#66717f"))
            canvas.drawString(0.68 * inch, page_height - 0.45 * inch, "COGNIBUDGET AI  |  SCIENTIFIC REPORT")
            canvas.setStrokeColor(colors.HexColor("#dce2e8"))
            canvas.line(0.68 * inch, page_height - 0.52 * inch, page_width - 0.68 * inch, page_height - 0.52 * inch)
        canvas.setFont("ReportSans", 7)
        canvas.setFillColor(colors.HexColor("#66717f"))
        canvas.drawString(0.68 * inch, 0.42 * inch, "MindShift 3.0  |  6 December 2026")
        canvas.drawRightString(page_width - 0.68 * inch, 0.42 * inch, f"Page {doc.page}")
        canvas.restoreState()

    title = "CogniBudget AI"
    subtitle = "Application-aware sustainable LLM migration"
    story = [
        Spacer(1, 1.0 * inch),
        Paragraph(title, ParagraphStyle(
            "CoverTitle", fontName="ReportSans-Bold", fontSize=29,
            leading=35, alignment=TA_CENTER, textColor=colors.HexColor(BLUE),
        )),
        Spacer(1, 0.14 * inch),
        Paragraph(subtitle, ParagraphStyle(
            "CoverSubtitle", fontName="ReportSans", fontSize=15,
            leading=21, alignment=TA_CENTER, textColor=colors.HexColor(INK),
        )),
        Spacer(1, 0.24 * inch),
        Paragraph("Preserve what matters. Reduce what costs.", ParagraphStyle(
            "CoverTagline", fontName="ReportSans-Bold", fontSize=11,
            leading=15, alignment=TA_CENTER, textColor=colors.HexColor(TEAL),
        )),
        Spacer(1, 0.24 * inch),
        Paragraph("Scientific report  |  MindShift 3.0  |  6 December 2026", ParagraphStyle(
            "CoverMeta", fontName="ReportSans", fontSize=10,
            leading=14, alignment=TA_CENTER, textColor=colors.HexColor("#56616e"),
        )),
        Spacer(1, 1.05 * inch),
        Paragraph(
            "Decision support for lower-impact LLM migrations while preserving "
            "application-required capabilities. Environmental impacts are estimates, "
            "not direct measurements of a customer's deployment.",
            ParagraphStyle(
                "CoverNote", fontName="ReportSans", fontSize=11,
                leading=17, alignment=TA_CENTER, textColor=colors.HexColor(INK),
                leftIndent=0.5 * inch, rightIndent=0.5 * inch,
            ),
        ),
        Spacer(1, 0.45 * inch),
        Paragraph(
            "The official source CSV and external task-level records are not included. "
            "This report publishes aggregate findings and team-produced figures only.",
            ParagraphStyle(
                "CoverRights", fontName="ReportSans", fontSize=8,
                leading=12, alignment=TA_CENTER, textColor=colors.HexColor("#66717f"),
                leftIndent=0.5 * inch, rightIndent=0.5 * inch,
            ),
        ),
        PageBreak(),
    ]

    lines = markdown.splitlines()
    start = next(index for index, line in enumerate(lines) if line.startswith("### Abstract"))
    contents = [line[3:].strip() for line in lines[start:] if line.startswith("## ")]
    story.append(Paragraph("Contents", styles["h1"]))
    for item in contents:
        story.append(Paragraph(markdown_inline(item), styles["small"]))
    story.append(PageBreak())

    i = start
    in_code = False
    code_lines: list[str] = []
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            if in_code:
                story.append(Preformatted("\n".join(code_lines), styles["code"]))
                code_lines = []
                in_code = False
            else:
                in_code = True
            i += 1
            continue
        if in_code:
            code_lines.append(line)
            i += 1
            continue
        if not line.strip() or line.strip() == "---":
            i += 1
            continue
        if line.startswith("!["):
            match = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", line)
            if not match:
                raise ValueError(f"Unrecognized Markdown image syntax: {line}")
            image_path = (REPORT.parent / match.group(2)).resolve()
            image = Image(str(image_path), width=available_width, height=3.85 * inch, kind="proportional")
            story.extend([
                Spacer(1, 4),
                image,
                Paragraph(markdown_inline(match.group(1)), styles["small"]),
                Spacer(1, 7),
            ])
            i += 1
            continue
        if line.startswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].startswith("|"):
                table_lines.append(lines[i])
                i += 1
            rows = []
            for table_line in table_lines:
                cells = [cell.strip() for cell in table_line.strip("|").split("|")]
                if cells and set(cells[0]) <= {"-", ":"}:
                    continue
                rows.append(cells)
            if rows:
                column_count = len(rows[0])
                table_data = []
                for row_index, row in enumerate(rows):
                    if len(row) != column_count:
                        raise ValueError(f"Inconsistent Markdown table row: {table_line}")
                    style = styles["table_header"] if row_index == 0 else styles["table"]
                    table_data.append([Paragraph(markdown_inline(cell), style) for cell in row])
                table = Table(
                    table_data,
                    colWidths=[available_width / column_count] * column_count,
                    repeatRows=1,
                    hAlign="LEFT",
                )
                table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(BLUE)),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f5f8")]),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#d3dae2")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]))
                story.extend([Spacer(1, 4), table, Spacer(1, 8)])
            continue
        if line.startswith("# "):
            story.append(Paragraph(markdown_inline(line[2:]), styles["h1"]))
            i += 1
            continue
        if line.startswith("## "):
            story.append(Paragraph(markdown_inline(line[3:]), styles["h1"]))
            i += 1
            continue
        if line.startswith("### "):
            story.append(Paragraph(markdown_inline(line[4:]), styles["h2"]))
            i += 1
            continue
        if line.startswith("#### "):
            story.append(Paragraph(markdown_inline(line[5:]), styles["h3"]))
            i += 1
            continue
        if line.startswith("- "):
            story.append(Paragraph(markdown_inline(line[2:]), styles["body"], bulletText="•"))
            i += 1
            continue
        paragraph_lines = [line.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not (
            lines[i].startswith(("#", "|", "```", "![", "- "))
        ):
            paragraph_lines.append(lines[i].strip())
            i += 1
        story.append(Paragraph(markdown_inline(" ".join(paragraph_lines)), styles["body"]))

    doc = SimpleDocTemplate(
        str(PDF),
        pagesize=A4,
        rightMargin=0.68 * inch,
        leftMargin=0.68 * inch,
        topMargin=0.72 * inch,
        bottomMargin=0.66 * inch,
        title="CogniBudget AI - Scientific Report",
        author="CogniBudget AI team",
        subject="Application-aware sustainable LLM migration",
    )
    doc.build(story, onFirstPage=page_footer, onLaterPages=page_footer)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-dir", type=Path, default=ROOT / "outputs" / "audit")
    args = parser.parse_args()
    build_figures(args.audit_dir)
    render_pdf()
    print(f"Generated {PDF} and {len(list(FIGURES.glob('*.png')))} figures.")


if __name__ == "__main__":
    main()
