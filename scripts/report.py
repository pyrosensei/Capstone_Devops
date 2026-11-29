"""Render the four SignalTrace PDFs with ReportLab, Pillow and Pygments."""

import argparse
import ast
import json
import re
import subprocess
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape, quoteattr

from PIL import Image as Raster
from pygments import lex
from pygments.lexers import get_lexer_by_name
from pygments.token import Comment, Keyword, Literal, Name
from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
STUDY = DOCS / "study"
EVIDENCE = DOCS / "evidence"
WIDTH = A4[0] - 102
INK = colors.HexColor("#19263d")
NAVY = colors.HexColor("#1e2b50")
MUTED = colors.HexColor("#435570")
PAL = colors.HexColor("#eef2fb")
ACCENT = colors.HexColor("#4055bc")
LINE = colors.HexColor("#d9e3ef")
WHITE = colors.white
TONE = colors.HexColor("#235f52")

STYLES = {
    "body": ParagraphStyle("Body", fontSize=10.3, leading=15, textColor=INK, spaceAfter=9),
    "caption": ParagraphStyle("Caption", fontSize=9, leading=12, textColor=MUTED, spaceBefore=6, spaceAfter=14),
    "h1": ParagraphStyle("Chapter", fontName="Helvetica-Bold", fontSize=21, leading=24,
                         spaceBefore=17, spaceAfter=10, textColor=NAVY, keepWithNext=True),
    "h2": ParagraphStyle("Subsection", fontName="Helvetica-Bold", fontSize=13, leading=16,
                         spaceBefore=11, spaceAfter=6, textColor=ACCENT, keepWithNext=True),
    "q": ParagraphStyle("Question", fontName="Helvetica-Bold", fontSize=12, leading=15,
                        spaceBefore=12, spaceAfter=5, textColor=NAVY, keepWithNext=True),
    "small": ParagraphStyle("Small", fontSize=8.5, leading=12, textColor=MUTED, spaceAfter=5),
    "table": ParagraphStyle("Cell", fontSize=9.1, leading=12, textColor=INK),
    "th": ParagraphStyle("Column heading", fontName="Helvetica-Bold", fontSize=9.1, leading=12, textColor=WHITE),
    "diagram": ParagraphStyle("Diagram label", fontName="Helvetica-Bold", fontSize=9, leading=12,
                              alignment=TA_CENTER, textColor=NAVY),
    "cover": ParagraphStyle("Cover title", fontName="Helvetica-Bold", fontSize=35, leading=38, textColor=WHITE),
    "code": ParagraphStyle("Source", fontName="Courier", fontSize=8.2, leading=11, textColor=NAVY,
                           splitLongWords=True),
}


def git(*args):
    return subprocess.check_output(["git", "-C", ROOT, *args], text=True).strip("\n")


def markup(value):
    pattern = re.compile(r"(\[[^\]]+\]\(https?://[^)]+\)|`[^`]+`|\*\*[^*]+\*\*)")
    parts = []
    for index, piece in enumerate(pattern.split(value)):
        if index % 2 == 0:
            parts.append(escape(piece))
        elif piece.startswith("["):
            label, url = piece[1:-1].split("](", 1)
            parts.append(f'<link href={quoteattr(url)} color="#273b98"><u>{escape(label)}</u></link>')
        elif piece.startswith("`"):
            parts.append(f'<font name="Courier">{escape(piece[1:-1])}</font>')
        else:
            parts.append(f"<b>{escape(piece[2:-2])}</b>")
    return "".join(parts)


def paragraph(value, style="body"):
    return Paragraph(markup(value), STYLES[style])


class StudyDocument(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        if not getattr(flowable, "bookmark", None):
            return
        level = int(flowable.style.name == "Subsection")
        title = flowable.getPlainText()
        self.canv.bookmarkPage(flowable.bookmark)
        self.canv.addOutlineEntry(title, flowable.bookmark, level, False)
        self.notify("TOCEntry", (level, title, self.page, flowable.bookmark))


def page_frame(canvas, document):
    width, height = A4
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.line(49, 45, width - 49, 45)
    canvas.setFont("Helvetica-Bold", 8)
    canvas.setFillColor(NAVY)
    canvas.drawString(49, 30, "SIGNALTRACE  /  ENSP461")
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8)
    canvas.drawCentredString(width / 2, 30, document.subtitle)
    canvas.drawRightString(width - 49, 30, f"{document.page:02}")
    if document.page > 1:
        canvas.line(49, height - 43, width - 49, height - 43)
    canvas.restoreState()


def table(rows, weights=None):
    weights = weights or [1] * len(rows[0])
    widths = [weight * WIDTH / sum(weights) for weight in weights]
    rendered = [[paragraph(cell, "th" if index == 0 else "table") for cell in row]
                for index, row in enumerate(rows)]
    block = Table(rendered, colWidths=widths, repeatRows=1, hAlign="LEFT")
    block.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, PAL]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), .35, LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    return block


def diagram(name, nodes):
    width = (WIDTH - (len(nodes) - 1) * 15) / len(nodes)
    cells = []
    for node in nodes:
        if cells:
            cells.append(paragraph("→", "diagram"))
        cells.append(paragraph(node, "diagram"))
    diagram_table = Table([cells], colWidths=[width if i % 2 == 0 else 15 for i in range(len(cells))],
                          hAlign="LEFT")
    options = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 12),
               ("BOTTOMPADDING", (0, 0), (-1, -1), 12)]
    options += [("BACKGROUND", (i, 0), (i, 0), PAL) for i in range(0, len(cells), 2)]
    diagram_table.setStyle(TableStyle(options))
    return KeepTogether([paragraph(name, "h2"), diagram_table, Spacer(1, 11)])


def traffic_split():
    height = 109
    figure = Drawing(WIDTH, height)
    for x, y, width, label in [
        (6, 41, 133, "Canary Service"),
        (226, 69, 184, "Three stable blue endpoints"),
        (226, 19, 184, "One candidate green endpoint"),
    ]:
        figure.add(Rect(x, y, width, 25, fillColor=PAL, strokeColor=LINE))
        figure.add(String(x + 10, y + 9, label, fontSize=9, fillColor=NAVY))
    for y in (81.5, 31.5):
        figure.add(Line(139, 53.5, 187, 53.5, strokeColor=ACCENT))
        figure.add(Line(187, 53.5, 187, y, strokeColor=ACCENT))
        figure.add(Line(187, y, 221, y, strokeColor=ACCENT))
        figure.add(Line(215, y - 3, 221, y, strokeColor=ACCENT))
        figure.add(Line(215, y + 3, 221, y, strokeColor=ACCENT))
    return KeepTogether([paragraph("Canary traffic routing", "h2"), figure,
                         paragraph("The Service chooses among matching ready endpoints. Probe the returned revision over fresh connections.", "caption")])


def screenshot(name, description):
    path = EVIDENCE / name
    with Raster.open(path) as raw:
        width, height = raw.size
    scale = min(WIDTH / width, 370 / height)
    picture = Image(str(path), width=width * scale, height=height * scale, hAlign="CENTER")
    return KeepTogether([picture, paragraph(description, "caption")])


def result_blocks():
    data = json.loads((EVIDENCE / "demo-results.json").read_text(encoding="utf-8"))
    rows = [["Batch", "Rows", "Accuracy", "Recall", "F1", "Input signals"]]
    chart_values = []
    for title, key in [("Reference", "reference"), ("Healthy", "healthy"), ("Input shift", "drift"),
                       ("Degraded", "degraded")]:
        report = data[key]
        evaluation = report.get("performance") or report["evaluation"]
        signals = ", ".join(name for name, values in report.get("features", {}).items()
                            if values["status"] == "drift") if key != "reference" else ""
        rows.append([title, f'{evaluation["rows"]:,}', f'{evaluation["accuracy"]:.1%}',
                     f'{evaluation["recall"]:.1%}', f'{evaluation["f1"]:.1%}', signals or "—"])
        chart_values.append((title, evaluation["f1"]))
    graphic = Drawing(WIDTH, 119)
    graphic.add(String(0, 105, "F1 measured from the served model", fontName="Helvetica-Bold",
                       fontSize=11, fillColor=NAVY))
    display_width = WIDTH - 155
    for index, (title, value) in enumerate(chart_values):
        y = 82 - index * 20
        graphic.add(String(0, y, title, fontSize=9, fillColor=INK))
        graphic.add(Rect(80, y - 2, display_width, 10, strokeColor=None, fillColor=PAL))
        graphic.add(Rect(80, y - 2, max(1, display_width * value), 10, strokeColor=None, fillColor=ACCENT))
        graphic.add(String(WIDTH - 62, y, f"{value:.1%}", fontSize=9, fillColor=NAVY))
    return [graphic, table(rows, [1, .7, .86, .73, .68, 1.65]), Spacer(1, 12)]


def source_code(value, language, start=1):
    plan = [(Keyword, "#3f3daf"), (Literal, "#185e4c"), (Name.Function, "#2a53a7"), (Comment, "#586e82")]
    tokens = [""]
    for kind, text in lex(value, get_lexer_by_name(language)):
        tint = next((color for category, color in plan if kind in category), None)
        for index, piece in enumerate(text.expandtabs(4).split("\n")):
            if index:
                tokens.append("")
            content = escape(piece).replace(" ", "&nbsp;")
            tokens[-1] += f'<font color="{tint}">{content}</font>' if content and tint else content
    if not tokens[-1]:
        tokens.pop()
    rows = [
        [paragraph(str(index), "small"), Paragraph(line or "&nbsp;", STYLES["code"])]
        for index, line in enumerate(tokens, start)
    ]
    block = Table(rows, colWidths=[35, WIDTH - 35], hAlign="LEFT")
    block.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PAL),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return block


def source_index(revision):
    groups = (
        ("Application and tests", ("modelwatch/", "tests/", "scripts/", "load_test/")),
        ("Build and infrastructure", ("Dockerfile", "docker-compose", "Jenkinsfile", "jenkins/", ".github/", ".devcontainer/",
                                     "kubernetes/", "ansible/", "terraform/", "gitops/", "monitoring/", "logging/")),
    )
    paths = git("ls-tree", "-r", "--name-only", revision).splitlines()
    for label, prefixes in groups:
        rows = [["Source file and exact range", "Entry points and locations"]]
        for path in paths:
            if not path.startswith(prefixes) or path == "scripts/report.py" or path.endswith((".md", ".lock")):
                continue
            source = git("show", f"{revision}:{path}")
            if not source or path.endswith("__init__.py"):
                continue
            lines = source.splitlines()
            positions = []
            if path.endswith(".py"):
                tree = ast.parse(source)
                nodes = sorted((node for node in ast.walk(tree)
                                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))),
                               key=lambda node: node.lineno)
                positions = [f"{node.name} {node.lineno}–{node.end_lineno}" for node in nodes]
            elif path.endswith(".js"):
                for i, line in enumerate(lines, 1):
                    match = re.match(r"(?:async )?function (\w+)\(", line)
                    if match:
                        last = next((end for end in range(i, len(lines)) if lines[end] == "}"), i - 1)
                        positions.append(f"{match.group(1)} {i}–{last + 1}")
            else:
                pattern = r'^\s{0,4}(?:kind: .+|image: .+|name: .+|stage\(.+\)|resource .+\{|FROM .+|<section id="[^"]+")'
                positions = [f"{line.strip().rstrip('{')} (L{i})" for i, line in enumerate(lines, 1)
                             if re.match(pattern, line)][:10]
            rows.append([f"{path} · L1–{len(lines)}", ", ".join(positions) or "Read configuration in the listed range."])
        yield paragraph(label, "h2")
        for start in range(1, len(rows), 6):
            yield table([rows[0], *rows[start:start + 6]], [1, 1.6])
            yield Spacer(1, 7)


def chapter(value, sequence, level="h1"):
    item = paragraph(value, level)
    item.bookmark = f"chapter-{sequence}"
    return item


def markdown(path, revision):
    lines = iter(path.read_text(encoding="utf-8").splitlines())
    for sequence, line in enumerate(lines):
        if not line or line.startswith("# "):
            continue
        if line.startswith("## "):
            yield chapter(line[3:], sequence)
        elif line.startswith("### "):
            yield chapter(line[4:], sequence, "h2")
        elif line.startswith("|"):
            pending = [line]
            for row in lines:
                if not row.startswith("|"):
                    if row:
                        raise ValueError(f"Leave a blank line after tables in {path}: {row}")
                    break
                pending.append(row)
            cells = [[part.strip() for part in row.strip("|").split("|")] for row in pending]
            if len(cells) > 1 and set("".join(cells[1])) <= {"-", ":", " "}:
                cells.pop(1)
            weights = {2: [1, 3], 3: [1, 1.2, 2.3]}.get(len(cells[0]))
            yield table(cells, weights)
            yield Spacer(1, 10)
        elif line.startswith("@diagram "):
            title, *labels = line[9:].split("|")
            yield diagram(title, labels)
        elif line == "@traffic":
            yield traffic_split()
        elif line.startswith("@shot "):
            yield screenshot(*line[6:].split("|", 1))
        elif line.startswith("@code "):
            filename, first, last, language = line[6:].split("|")
            snippet = git("show", f"{revision}:{filename}").splitlines()[int(first) - 1:int(last)]
            yield paragraph(f"{filename} · lines {first}–{last}", "caption")
            yield source_code("\n".join(snippet), language, int(first))
            yield Spacer(1, 10)
        elif line.startswith("```"):
            snippet = []
            for raw in lines:
                if raw == "```":
                    break
                snippet.append(raw)
            yield source_code("\n".join(snippet), line[3:] or "text")
            yield Spacer(1, 10)
        elif line == "@results":
            yield from result_blocks()
        elif line == "@evidence":
            yield from markdown(STUDY / "phases.md", revision)
        elif line == "@index":
            yield from source_index(revision)
        else:
            yield paragraph(("•  " + line[2:]) if line.startswith("- ") else line)


def questions():
    yield chapter("Use the questions in pairs", "intro")
    yield paragraph("Read the question aloud, give the short answer, then explain the reasoning without referring to the page. "
                    "Ask the follow-up to test a neighbouring concept. Source locations point to the implementation behind each answer.")
    yield diagram("Reason through an answer", ["Claim", "Actual code path", "Measured example", "Limitation"])
    yield screenshot("signaltrace-drift.png", "Use the labeled drift example to practise interpreting different measurements.")
    yield from result_blocks()
    count = 0
    for index, line in enumerate((STUDY / "questions.txt").read_text(encoding="utf-8").splitlines()):
        if line.startswith("# "):
            yield chapter(line[2:], index)
        elif line:
            heading, answer, reasoning, source, followup = line.split(" | ")
            count += 1
            yield KeepTogether([
                paragraph(f"{count:03d}   {heading}", "q"),
                paragraph(f"**Oral answer.** {answer}"),
                paragraph(f"**Reasoning.** {reasoning}"),
                paragraph(f"**Source.** {source}   **Follow-up.** {followup}", "small"),
            ])
    if not 150 <= count <= 200:
        raise ValueError(f"Unexpected question count: {count}")
    yield chapter("Last-minute revision", "revision")
    for item in [
        "Say the project purpose. A model can stay online while performance changes. Monitor feature distributions, model scores and actual labeled quality separately.",
        "Recall the model. Four synthetic features, training 6,000, holdout 2,000, StandardScaler plus LogisticRegression. The decision threshold is 0.35.",
        "Recompute the central numbers. TN 1824, FP 31, FN 121, TP 24. Accuracy 92.4%, recall 16.6%, F1 24.0%, AUC 0.8235.",
        "Read the KS gate. ≥30 rows, p < .01, D ≥ .10. F1 degradation needs ≥10 labels of each class and a drop of at least 15 points.",
        "Find the code. model.py trains. analysis.py validates and compares. api.py serves. policies.py authenticates and persists. static/app.js displays the backend response.",
        "Find the runtime proof. Use /health/ready for the image SHA, Jenkins SCM cause for the push trigger and Argo’s observed revision for GitOps.",
    ]:
        yield paragraph(item)
    command = (
        "curl -fsS http://127.0.0.1:8085/health/ready\n"
        "python scripts/smoke.py\n"
        "kubectl --context kind-modelwatch-lab -n modelwatch rollout history deployment/modelwatch"
    )
    yield source_code(command, "bash")


def front(title, tag, blurb, revision):
    art = Drawing(WIDTH, 136)
    art.add(Rect(0, 0, WIDTH, 136, fillColor=NAVY, strokeColor=None))
    art.add(String(20, 110, "SIGNALTRACE", fontName="Helvetica-Bold", fontSize=12, fillColor=WHITE))
    art.add(String(20, 87, "FRAUD MODEL MONITORING", fontSize=9, fillColor=colors.HexColor("#bbc9f4")))
    for i, height in enumerate([12, 23, 19, 35, 44, 32, 61, 74, 90, 54]):
        x = WIDTH - 179 + i * 15
        art.add(Rect(x, 22, 9, height, strokeColor=None, fillColor=ACCENT if i % 2 else colors.HexColor("#a2b2eb")))
    art.add(Line(WIDTH - 188, 20, WIDTH - 20, 20, strokeColor=colors.HexColor("#6173c8")))
    cover_title = Table([[paragraph(title, "cover")]], colWidths=[WIDTH], hAlign="LEFT")
    cover_title.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, 0), NAVY),
                                     ("LEFTPADDING", (0, 0), (0, 0), 20),
                                     ("TOPPADDING", (0, 0), (0, 0), 13),
                                     ("BOTTOMPADDING", (0, 0), (0, 0), 24)]))
    toc = TableOfContents()
    toc.levelStyles = [
        ParagraphStyle("TOC0", fontName="Helvetica-Bold", fontSize=10.5, leading=13,
                       spaceBefore=3, leftIndent=0, textColor=NAVY),
        ParagraphStyle("TOC1", fontSize=9.5, leading=12, leftIndent=17, textColor=MUTED),
    ]
    return [
        Spacer(1, 68), art, cover_title, Spacer(1, 27), paragraph(tag, "h2"), paragraph(blurb),
        paragraph("K.R. Mangalam University · ENSP461 DevOps and Automation Lab"),
        paragraph(f"Swetank Pritam · Application source revision {revision[:12]}", "small"),
        PageBreak(), paragraph("Contents", "h1"), toc, PageBreak(),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", default="HEAD", help="Git revision for source excerpts and ranges")
    parser.add_argument("--output-dir", type=Path, default=DOCS)
    parser.add_argument("--document", choices=["all", "handbook", "team", "questions", "submission"], default="all")
    args = parser.parse_args()
    revision = git("rev-parse", args.revision)
    documents = {
        "handbook": ("Complete Technical Study Handbook", "Project learning guide",
                     "Start at the fraud desk and follow the data into the model, inference, statistics, browser, and each DevOps phase."),
        "team": ("Team Study Plan", "Six-member preparation",
                 "Shared foundations, specialist responsibilities, repository exercises and rehearsal schedules."),
        "questions": ("Technical Questions and Answers", "162 questions and follow-ups",
                      "From the first project explanation to actual code, troubleshooting, delivery and challenging counterquestions."),
        "submission": ("Capstone Report and Viva", "University submission",
                       "Implementation report, measured model results, eleven-phase evidence, and the ten-minute presentation."),
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for kind, (title, tag, blurb) in documents.items():
        if args.document not in ("all", kind):
            continue
        content = questions() if kind == "questions" else markdown(STUDY / f"{kind}.md", revision)
        story = front(title, tag, blurb, revision) + list(content)
        output = args.output_dir / f"SignalTrace {title}.pdf"
        with TemporaryDirectory() as directory:
            temp = Path(directory) / "report.pdf"
            document = StudyDocument(str(temp), pagesize=A4, leftMargin=45, rightMargin=45,
                                     topMargin=55, bottomMargin=57, author="Swetank Pritam",
                                     title=f"SignalTrace {title}")
            document.subtitle = title
            document.multiBuild(story, onFirstPage=page_frame, onLaterPages=page_frame)
            with temp.open("rb") as source, output.open("wb") as destination:
                copyfileobj(source, destination, length=4096)
        print(f"{output} ({document.page} pages)")


if __name__ == "__main__":
    main()
