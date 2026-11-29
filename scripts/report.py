"""Build the submission PDF from checked-in documentation and verified captures.

Install reportlab and pillow in the documentation environment before running.
"""

import os
from io import BytesIO
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape

from PIL import Image as PillowImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
INK = colors.HexColor("#132334")
MUTED = colors.HexColor("#3e5669")
GREEN = colors.HexColor("#08745c")
styles = {
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=33, leading=37,
                            textColor=INK, spaceAfter=18),
    "heading": ParagraphStyle("heading", fontName="Helvetica-Bold", fontSize=20, leading=24,
                              textColor=INK, spaceBefore=14, spaceAfter=8),
    "sub": ParagraphStyle("sub", fontName="Helvetica-Bold", fontSize=12, leading=15,
                          textColor=INK, spaceBefore=7, spaceAfter=5),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=10.1, leading=14,
                           textColor=MUTED, spaceAfter=8),
    "small": ParagraphStyle("small", fontName="Helvetica-Bold", fontSize=10, leading=13,
                            textColor=GREEN, spaceAfter=10),
    "code": ParagraphStyle("code", fontName="Courier", fontSize=8.7, leading=12,
                           textColor=INK, backColor=colors.HexColor("#f1f6f5"), spaceAfter=5),
}
story = []


def paragraph(content, style="body"):
    text = escape(content.replace("`", "").replace("**", ""))
    story.append(Paragraph(text, styles[style]))


def section(label, title):
    if story:
        story.append(PageBreak())
    paragraph(label, "small")
    paragraph(title, "title")


def markdown(path, *, omit_title=True):
    in_code = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            in_code = not in_code
        elif in_code and line:
            paragraph(line, "code")
        elif line.startswith("## "):
            paragraph(line.removeprefix("## "), "heading")
        elif line.startswith("# "):
            if not omit_title:
                paragraph(line.removeprefix("# "), "heading")
        elif line:
            paragraph(line.removeprefix("- "))


def plain_footer(canvas, document):
    width, height = A4
    canvas.setStrokeColor(colors.HexColor("#bbcec9"))
    canvas.line(48, height - 39, width - 48, height - 39)
    canvas.line(48, 42, width - 48, 42)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(48, 29, "MODELWATCH  /  ENSP461 DEVOPS AND AUTOMATION LAB")
    canvas.drawRightString(width - 48, 29, str(document.page))


def main():
    section("DEVOPS CAPSTONE  /  IMPLEMENTATION REPORT", "ModelWatch")
    paragraph("Machine learning model health and drift detection", "heading")
    paragraph("Swetank Pritam · K.R. Mangalam University", "small")
    paragraph("Fraud models can stay online even as their predictions get worse. "
              "ModelWatch lets a reviewer see what changed and what can actually be measured.")
    story.append(Spacer(1, 22))
    for item in ("A  Project, architecture, measurements and verified delivery",
                 "B  Ten-minute single-speaker presentation",
                 "C  Viva questions and technical counterquestions",
                 "D  Emergency revision sheet"):
        paragraph(item, "sub")
    paragraph("The fraud examples use synthetic transactions. All model scores, drift tests and performance metrics are calculated from those inputs.")

    section("A  /  COMPLETE PROJECT EXPLANATION", "What happens when the data changes?")
    paragraph("A bank might use a risk model to decide which transactions merit human review. "
              "If shopping patterns change, transaction amounts can rise even while the model's classification quality stays steady. "
              "A new fraud tactic can also lower performance without shifting the four monitored features.")
    paragraph("Who uses it? An engineer or analyst who needs a quick first investigation after a change in model traffic.")
    for title, desc in [
        ("Data drift", "The mix of input values changes, such as larger amounts or more transactions per account."),
        ("Prediction drift", "The distribution of output risk scores changes. It may occur because inputs changed or the model version changed."),
        ("Performance degradation", "With known labels, metrics such as F1 or recall fall. Unlabeled CSVs cannot establish this."),
        ("Concept drift", "The relationship between features and actual fraud changes. Establishing that requires comparable labeled evidence, not an input alert alone."),
    ]:
        paragraph(title, "sub")
        paragraph(desc)

    section("A  /  IMPLEMENTATION", "From transaction to report")
    markdown(ROOT / "TECHNICAL_REPORT.md")
    section("A  /  MODEL AND EVIDENCE", "Measured demo outcomes")
    table = Table([
        ["Batch", "F1", "Input warnings"],
        ["Held-out reference", "24.0%", "Comparison baseline"],
        ["Healthy", "35.1%", "None"],
        ["Input shift", "86.8%", "Amount and transaction frequency"],
        ["Degradation", "0.0%", "None"],
    ], colWidths=[150, 58, 235])
    table.setStyle([("BACKGROUND", (0, 0), (-1, 0), GREEN),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eaf6f0")]),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 8)])
    story.append(table)
    story.append(Spacer(1, 15))
    markdown(DOCS / "evidence/verification.md")
    capture = DOCS / "evidence/modelwatch-browser.png"
    if capture.exists():
        section("A  /  VERIFIED BROWSER CAPTURE", "A real warning in the Demo Lab")
        with PillowImage.open(capture) as captured:
            desktop = captured.crop((0, 0, captured.width, min(captured.height, 1430)))
            figure = BytesIO()
            desktop.save(figure, format="PNG")
            figure.seek(0)
        width, height = desktop.size
        desired = min(493, 590 * width / height)
        story.append(Image(figure, width=desired, height=desired * height / width))
        paragraph("Screenshot captured after running the shifted batch in a real browser.")

    section("B  /  PRESENTATION", "Ten minutes, one speaker")
    markdown(DOCS / "demo.md")
    section("C  /  VIVA", "Answer in plain language")
    markdown(DOCS / "viva.md")
    section("D  /  LAST-MINUTE REVIEW", "Before you walk in")
    for title, desc in [
        ("The two sentences to remember", "The monitor independently checks traffic, scores and labeled model quality. A healthy API can still serve an unreliable model."),
        ("Live sequence", "Healthy → Drift → Degradation → upload unlabeled sample → single prediction → reset."),
        ("Numbers", "6,000 train; 2,000 held out. Review threshold 0.35. KS p < 0.01 and KS ≥ 0.10. Held-out F1 0.24 and ROC-AUC 0.8235."),
        ("Files", "modelwatch/model.py trains. analysis.py validates CSV and computes reports. api.py serves FastAPI and metrics. policies.py covers role-gated SQLite policy CRUD."),
        ("Commands", "docker compose up --build --wait api · pytest --cov=modelwatch · python scripts/smoke.py · python scripts/browser_demo.py"),
        ("Evidence boundary", "Use actual runtime evidence for each phase. If a scan, automatic Jenkins build, public deployment or GitOps change lacks a recorded run, say so."),
    ]:
        paragraph(title, "sub")
        paragraph(desc)
    output = Path(os.getenv("MODELWATCH_REPORT_PATH", DOCS / "ModelWatch-Capstone-Report-and-Viva.pdf"))
    with TemporaryDirectory() as directory:
        temporary = Path(directory) / output.name
        document = SimpleDocTemplate(str(temporary), pagesize=A4, rightMargin=48, leftMargin=48,
                                     topMargin=56, bottomMargin=56, author="Swetank Pritam",
                                     title="ModelWatch — DevOps Capstone and Viva")
        document.build(story, onFirstPage=plain_footer, onLaterPages=plain_footer)
        with temporary.open("rb") as source, output.open("wb") as destination:
            copyfileobj(source, destination, length=4096)
    print(output)


if __name__ == "__main__":
    main()
