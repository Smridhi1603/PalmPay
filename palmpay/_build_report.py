"""Generate 'project report.docx' for the Biometric Palm Payment Gateway.

Follows the COOP-I template (Project Report Format COOP-I.docx):
- A4 page, Times New Roman
- Chapter headings 16pt bold, subheadings 14pt bold
- Body 12pt, 1.5 line spacing, justified
- Front matter: title page, contents, declaration, acknowledgement,
  list of figures, list of tables, abstract
- Chapters: 1 Introduction/Problem Statement, 2 Research Methodology,
  3 System Flow Chart, 4 Tools and Technologies Used, 5 Solution
  Implementation, 6 Major Findings/Outcomes/Output/Results,
  7 Conclusion and Future Scope, then References and Appendices.
"""
from __future__ import annotations

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.shared import Pt, Cm, RGBColor

FONT = "Times New Roman"

# ---------------------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------------------

def set_base_style(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(12)
    # Make sure east-asian fallback also uses the font
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:ascii"), FONT)
    rfonts.set(qn("w:hAnsi"), FONT)
    rfonts.set(qn("w:cs"), FONT)


def _set_run(run, size=12, bold=False, italic=False, color=None):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:ascii"), FONT)
    rfonts.set(qn("w:hAnsi"), FONT)
    rfonts.set(qn("w:cs"), FONT)


def para(doc, text="", size=12, bold=False, italic=False, align=None,
         spacing=1.5, space_after=6, color=None):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = spacing
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(0)
    if text:
        r = p.add_run(text)
        _set_run(r, size=size, bold=bold, italic=italic, color=color)
    return p


def heading(doc, text):
    """Chapter heading: 16pt Times New Roman bold."""
    return para(doc, text, size=16, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
                spacing=1.5, space_after=10)


def subheading(doc, text):
    """Subheading: 14pt Times New Roman bold."""
    return para(doc, text, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
                spacing=1.5, space_after=8)


def body(doc, text):
    """Justified body text: 12pt, 1.5 line spacing."""
    return para(doc, text, size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                spacing=1.5, space_after=8)


def bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = 1.5
    pf.space_after = Pt(4)
    r = p.add_run(text)
    _set_run(r, size=12)
    return p


def numbered(doc, text):
    p = doc.add_paragraph(style="List Number")
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = 1.5
    pf.space_after = Pt(4)
    r = p.add_run(text)
    _set_run(r, size=12)
    return p


def caption(doc, text):
    """Figure/table caption, centered, 11pt italic bold."""
    return para(doc, text, size=11, bold=True, italic=True,
                align=WD_ALIGN_PARAGRAPH.CENTER, spacing=1.0, space_after=10)


def page_break(doc):
    doc.add_page_break()


def code_block(doc, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pf.space_after = Pt(6)
    pf.left_indent = Cm(0.5)
    for i, line in enumerate(text.split("\n")):
        r = p.add_run(line)
        r.font.name = "Consolas"
        r.font.size = Pt(9.5)
        rpr = r._element.get_or_add_rPr()
        rfonts = rpr.get_or_add_rFonts()
        rfonts.set(qn("w:ascii"), "Consolas")
        rfonts.set(qn("w:hAnsi"), "Consolas")
        if i < text.count("\n"):
            r.add_break()
    return p


def shade_cell(cell, hex_fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = tcpr.makeelement(qn("w:shd"), {
        qn("w:val"): "clear", qn("w:color"): "auto", qn("w:fill"): hex_fill
    })
    tcpr.append(shd)


def make_table(doc, headers, rows, widths=None, header_fill="D9E2F3"):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        _set_run(r, size=11, bold=True)
        shade_cell(hdr[i], header_fill)
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            r = p.add_run(str(val))
            _set_run(r, size=11)
    if widths:
        for i, w in enumerate(widths):
            for row in table.rows:
                row.cells[i].width = w
    # spacing after table
    para(doc, "", space_after=6)
    return table


# ---------------------------------------------------------------------------
# Document assembly
# ---------------------------------------------------------------------------

def build():
    doc = Document()
    set_base_style(doc)

    # A4 page with template-like margins
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.5)
    sec.right_margin = Cm(2.4)
    sec.top_margin = Cm(2.5)
    sec.bottom_margin = Cm(1.9)

    title_page(doc)
    page_break(doc)
    contents_page(doc)
    page_break(doc)
    declaration_page(doc)
    page_break(doc)
    acknowledgement_page(doc)
    page_break(doc)
    list_of_figures(doc)
    page_break(doc)
    list_of_tables(doc)
    page_break(doc)
    abstract_page(doc)
    page_break(doc)

    chapter1(doc); page_break(doc)
    literature_survey(doc); page_break(doc)
    chapter2(doc); page_break(doc)
    chapter3(doc); page_break(doc)
    chapter4(doc); page_break(doc)
    chapter5(doc); page_break(doc)
    chapter6(doc); page_break(doc)
    chapter7(doc); page_break(doc)
    references(doc); page_break(doc)
    appendices(doc)

    out = "project report.docx"
    doc.save(out)
    print(f"Saved {out}")


# ---- Front matter ---------------------------------------------------------

def title_page(doc):
    para(doc, "", space_after=0)
    para(doc, "PROJECT REPORT OF CO-OP PROJECT at INDUSTRY (MODULE-I)",
         size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
    para(doc, "ON", size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
    para(doc, "BIOMETRIC-DRIVEN CONTACTLESS PALM PAYMENT GATEWAY",
         size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=18)

    para(doc, "Submitted in partial fulfilment of the requirements for the award of the degree of",
         size=12, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    para(doc, "BACHELOR OF ENGINEERING", size=12, bold=True,
         align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
    para(doc, "In", size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
    para(doc, "COMPUTER SCIENCE AND ENGINEERING (ARTIFICIAL INTELLIGENCE)",
         size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=24)

    # Submitted by / Supervised by block
    t = doc.add_table(rows=4, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    left = ["Submitted by:", "<Student Name>", "<Student Roll Number>", ""]
    right = ["Supervised By:", "Dr. Manu Midha", "Assistant Professor", "CSE-AI"]
    for i in range(4):
        lc = t.rows[i].cells[0].paragraphs[0]
        rr = lc.add_run(left[i]); _set_run(rr, size=12, bold=True)
        rcp = t.rows[i].cells[1].paragraphs[0]
        rc = rcp.add_run(right[i]); _set_run(rc, size=12, bold=True)
    para(doc, "", space_after=24)

    para(doc, "CHITKARA UNIVERSITY INSTITUTE OF ENGINEERING & TECHNOLOGY",
         size=12, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
    para(doc, "CHITKARA UNIVERSITY, RAJPURA", size=12, bold=True,
         align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
    para(doc, "Dec 2026", size=12, bold=True,
         align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)


def contents_page(doc):
    para(doc, "CONTENTS", size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)
    rows = [
        ["", "Declaration", "i"],
        ["", "Acknowledgement", "ii"],
        ["", "List of Figures", "iii"],
        ["", "List of Tables", "iv"],
        ["", "Abstract", "v"],
        ["1", "Introduction to the Problem Statement", "1"],
        ["2", "Research Methodology", "4"],
        ["3", "System Flow Chart", "6"],
        ["4", "Tools and Technologies Used", "8"],
        ["5", "Solution Implementation", "11"],
        ["6", "Major Findings/Outcomes/Output/Results", "21"],
        ["7", "Conclusion and Future Scope", "31"],
        ["", "References", "34"],
        ["", "Appendices", "36"],
    ]
    make_table(doc, ["S.No.", "Title", "Page No."], rows,
               widths=[Cm(1.6), Cm(11.5), Cm(2.4)])


def declaration_page(doc):
    para(doc, "DECLARATION", size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=14)
    body(doc,
         "We hereby declare that the project work titled, \u201cBiometric-Driven "
         "Contactless Palm Payment Gateway\u201d submitted as part of Bachelor\u2019s "
         "degree in CSE (Artificial Intelligence), at Chitkara University, Punjab, "
         "is an authentic record of our own work carried out under the supervision "
         "of Dr. Manu Midha. The matter embodied in this report has not been "
         "submitted to any other university or institution for the award of any "
         "degree or diploma.")
    para(doc, "", space_after=24)
    para(doc, "Signature(s):", size=12, bold=True, space_after=18)
    para(doc, "Name: <Student Name>", size=12, space_after=4)
    para(doc, "Roll No: <Student Roll Number>", size=12, space_after=4)
    para(doc, "Place: Rajpura, Punjab", size=12, space_after=4)
    para(doc, "Date: ______________", size=12, space_after=4)


def acknowledgement_page(doc):
    para(doc, "ACKNOWLEDGEMENT", size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=14)
    body(doc,
         "We take this opportunity to express our sincere gratitude to everyone "
         "who supported us throughout the course of this Co-Op project (Module-I). "
         "We are deeply thankful to our supervisor, Dr. Manu Midha, Assistant "
         "Professor, CSE-AI, Chitkara University, for the invaluable guidance, "
         "encouragement, and constructive feedback that shaped this work at every "
         "stage.")
    body(doc,
         "We extend our thanks to the Chitkara University Institute of Engineering "
         "& Technology for providing the infrastructure, computing resources, and "
         "an academic environment that made this project possible. We are grateful "
         "to the faculty of the Department of Computer Science and Engineering "
         "(Artificial Intelligence) for their continuous support and for sharing "
         "the knowledge that formed the technical foundation of this gateway.")
    body(doc,
         "Finally, we thank our families and friends for their patience and "
         "motivation during the development and testing of the system.")
    para(doc, "", space_after=24)
    para(doc, "Signature\u2026\u2026\u2026\u2026\u2026..", size=12, space_after=4)
    para(doc, "Name: <Student Name>", size=12, space_after=4)
    para(doc, "Roll No: <Student Roll Number>", size=12, space_after=4)


def list_of_figures(doc):
    para(doc, "LIST OF FIGURES", size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)
    rows = [
        ["Figure 3.1", "End-to-end system flow of the palm payment gateway", "7"],
        ["Figure 3.2", "Payment decision gating sequence", "7"],
        ["Figure 4.1", "High-level technology stack", "9"],
        ["Figure 5.1", "Module interaction and data flow", "12"],
        ["Figure 5.2", "Palm ROI extraction from 21 hand landmarks", "14"],
        ["Figure 5.3", "Three-signal single-frame liveness check", "16"],
        ["Figure 5.4", "MobileNetV3 feature extraction to 128-D embedding", "18"],
        ["Figure 6.1", "Enrollment screen (Streamlit UI)", "22"],
        ["Figure 6.2", "Payment authorization result with liveness and match panel", "24"],
        ["Figure 6.3", "Admin transactions / audit ledger view", "26"],
    ]
    make_table(doc, ["Figure No.", "Caption", "Page No."], rows,
               widths=[Cm(2.6), Cm(10.5), Cm(2.4)])


def list_of_tables(doc):
    para(doc, "LIST OF TABLES", size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)
    rows = [
        ["Table 4.1", "Core libraries and their roles", "9"],
        ["Table 4.2", "Configurable thresholds and operating points", "10"],
        ["Table 5.1", "SQLite database schema", "13"],
        ["Table 5.2", "Payment engine decision table and status codes", "19"],
        ["Table 6.1", "Functional test scenarios and outcomes", "27"],
        ["Table 6.2", "Liveness anti-spoofing signal behaviour", "28"],
    ]
    make_table(doc, ["Table No.", "Caption", "Page No."], rows,
               widths=[Cm(2.6), Cm(10.5), Cm(2.4)])


def abstract_page(doc):
    para(doc, "ABSTRACT", size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=14)
    body(doc,
         "Conventional retail payments depend on physical cards, mobile phones, or "
         "QR codes, all of which can be lost, stolen, or forgotten and all of which "
         "require the customer to carry an external token. This project presents a "
         "Biometric-Driven Contactless Palm Payment Gateway that authenticates a "
         "customer using the unique texture of their palm instead of any external "
         "token. The system captures a live image of the open palm through a "
         "standard RGB webcam and processes it through a four-stage pipeline: palm "
         "detection and region-of-interest extraction, anti-spoofing liveness "
         "verification, deep-feature embedding, and biometric matching against "
         "enrolled templates.")
    body(doc,
         "Palm detection uses the MediaPipe Tasks HandLandmarker to locate 21 hand "
         "keypoints, from which a square palm region is cropped and lighting-"
         "normalized using adaptive histogram equalization. A single-frame liveness "
         "module combines three complementary appearance signals \u2014 Local Binary "
         "Pattern texture entropy, Laplacian sharpness, and colour saturation \u2014 to "
         "reject printed or on-screen presentation attacks. The normalized region "
         "is passed through a MobileNetV3-Large convolutional backbone and projected "
         "to a 128-dimensional L2-normalized embedding, which is matched against "
         "enrolled templates using cosine similarity. A simulated payment engine "
         "then applies a strict decision chain \u2014 liveness, identity match, amount "
         "validity, a hard per-scan transaction ceiling of \u20b92,000, and wallet "
         "balance \u2014 before approving or rejecting the transaction and writing an "
         "immutable audit record.")
    body(doc,
         "The application is delivered as a role-based Streamlit interface for "
         "public enrollment and payment, authenticated user wallet management, and "
         "a single administrator for oversight. All data is persisted in a "
         "lightweight SQLite database. The result is a self-contained, CPU-friendly "
         "prototype that demonstrates how contactless palm biometrics, liveness "
         "detection, and risk controls can be combined into a practical and "
         "privacy-aware payment experience.")
    body(doc,
         "Keywords: Palm biometrics, contactless payment, liveness detection, "
         "anti-spoofing, deep feature embedding, MobileNetV3, cosine similarity, "
         "MediaPipe, Streamlit.")


# ---- Chapters -------------------------------------------------------------

def chapter1(doc):
    heading(doc, "1. Introduction to the Problem Statement")

    subheading(doc, "1.1 Background")
    body(doc,
         "Digital payments have become central to everyday commerce, yet almost "
         "every mainstream method still relies on something the customer must carry "
         "and present: a physical card, a smartphone running a wallet application, "
         "or a printed/dynamic QR code. Each of these tokens introduces friction and "
         "risk. Cards can be cloned or skimmed, phones can run out of battery or be "
         "misplaced, and QR flows depend on network connectivity and careful user "
         "attention. For high-footfall environments such as cafeterias, retail "
         "counters, and transit gates, the time spent retrieving and presenting a "
         "token adds up and degrades the customer experience.")
    body(doc,
         "Biometric authentication offers an alternative in which the customer is "
         "the token. Among biometric modalities, the palm is particularly "
         "attractive for payments: it is contactless, it carries rich and stable "
         "texture (principal lines, wrinkles, and ridges), it is difficult to "
         "capture covertly compared to a face, and presenting an open palm to a "
         "camera is a natural, hygienic gesture. This project explores how an "
         "end-to-end palm payment gateway can be built from commodity hardware "
         "(a standard RGB webcam) and open-source software, with an explicit focus "
         "on anti-spoofing and transaction risk control.")

    subheading(doc, "1.2 Problem Statement")
    body(doc,
         "Design and implement a contactless payment gateway that authenticates a "
         "user solely from a live image of their palm, resists simple presentation "
         "attacks (printed photographs and on-screen replays), and enforces "
         "transaction-level risk controls, all while running on an ordinary CPU "
         "with a standard webcam and without requiring the user to carry any card, "
         "phone, or QR code.")

    subheading(doc, "1.3 Objectives")
    numbered(doc, "To detect an open palm in a live camera frame and extract a "
             "clean, lighting-normalized region of interest for biometric analysis.")
    numbered(doc, "To verify liveness from a single captured frame so that printed "
             "or screen-replayed palms are rejected before any payment is attempted.")
    numbered(doc, "To convert a palm region into a compact 128-dimensional "
             "biometric embedding using a convolutional neural network.")
    numbered(doc, "To match a presented palm against enrolled templates using "
             "cosine similarity at a defined confidence threshold.")
    numbered(doc, "To implement a payment engine that gates every transaction on "
             "liveness, identity, amount validity, a hard \u20b92,000 per-scan cap, "
             "and sufficient wallet balance.")
    numbered(doc, "To provide a role-based interface (public, user, and a single "
             "administrator) and an immutable transaction ledger for auditability.")

    subheading(doc, "1.4 Scope of the Project")
    body(doc,
         "The project is an academic prototype. The payment engine is fully "
         "simulated: wallets hold virtual balances and no real money is moved. The "
         "biometric pipeline is real and runs end to end on CPU. Enrollment, "
         "matching, liveness, and the transaction ledger are all functional. The "
         "scope deliberately excludes production concerns such as near-infrared "
         "vein imaging, hardware secure elements, payment-network integration, and "
         "formal security certification; these are discussed as future work. The "
         "operating match threshold is set to a demo-friendly 90% because the "
         "embedding network is a general-purpose backbone rather than a palmprint-"
         "specific metric model.")

    subheading(doc, "1.5 Organization of the Report")
    body(doc,
         "Chapter 2 describes the research methodology and the staged pipeline "
         "approach. Chapter 3 presents the system flow charts. Chapter 4 lists the "
         "tools and technologies used. Chapter 5 details the solution "
         "implementation module by module. Chapter 6 reports the findings, outputs, "
         "and test results. Chapter 7 concludes the report and outlines future "
         "scope, followed by references and appendices.")


def literature_survey(doc):
    heading(doc, "1A. Literature Survey")

    subheading(doc, "1A.1 Biometric Authentication Modalities")
    body(doc,
         "Biometric authentication identifies an individual from physiological or "
         "behavioural traits rather than from something they know (a password or PIN) "
         "or something they carry (a card or phone). Common physiological traits "
         "include the fingerprint, iris, face, and the palmprint. Each modality "
         "offers a different balance of accuracy, cost, user acceptance, and "
         "resistance to spoofing. Fingerprints are mature and inexpensive but require "
         "contact and are affected by worn or wet skin. Iris recognition is highly "
         "accurate but needs specialized near-infrared cameras and close cooperation "
         "from the user. Face recognition is convenient and contactless but raises "
         "significant privacy concerns because faces can be captured covertly at a "
         "distance and are easily collected from public imagery.")
    body(doc,
         "The palmprint occupies an attractive middle ground for payments. The palm "
         "surface carries a dense set of discriminative features \u2014 principal lines, "
         "wrinkles, and fine ridge texture \u2014 that remain stable over time. "
         "Presenting an open palm is a deliberate, cooperative gesture, which makes "
         "covert capture difficult and improves user trust. Because the palm is "
         "presented contactlessly, it is also hygienic, a property that gained "
         "particular importance after the shift away from shared touch surfaces in "
         "public spaces. These properties motivate the choice of the palm as the "
         "biometric modality for a payment gateway.")

    subheading(doc, "1A.2 Palmprint Recognition Approaches")
    body(doc,
         "Palmprint recognition techniques fall broadly into three families. "
         "Line-based and texture-based methods extract explicit features such as "
         "principal lines, orientation codes (for example PalmCode and Competitive "
         "Code), or Local Binary Pattern histograms. Subspace methods project palm "
         "images into a lower-dimensional space using techniques such as Principal "
         "Component Analysis or Linear Discriminant Analysis. Deep-learning methods, "
         "which dominate recent work, learn a feature embedding directly from data "
         "using convolutional neural networks, often trained with a metric-learning "
         "objective so that embeddings of the same palm are close and embeddings of "
         "different palms are far apart.")
    body(doc,
         "This project adopts a pragmatic deep-learning approach. A convolutional "
         "backbone pretrained on a large natural-image dataset already encodes the "
         "edges, ridges, and texture gradients that distinguish palmprints, so it can "
         "serve as a frozen feature extractor without palmprint-specific training. "
         "The resulting features are compressed to a compact fixed-length embedding "
         "and compared with cosine similarity, mirroring the dominant pattern in "
         "modern face and palm recognition systems while remaining lightweight "
         "enough to run on CPU.")

    subheading(doc, "1A.3 Hand and Palm Detection")
    body(doc,
         "Reliable palm recognition depends on first localizing the hand and "
         "isolating the palm region. Classical approaches used skin-colour "
         "segmentation and contour analysis, which are sensitive to lighting and "
         "background. Modern pipelines use learned keypoint detectors. MediaPipe "
         "Hands, a widely used real-time solution, regresses 21 hand landmarks and "
         "runs efficiently on commodity hardware. Its landmark topology provides a "
         "stable anchor from which a palm region of interest can be cropped "
         "consistently across hand poses, which is why it is used here as the "
         "detection stage.")

    subheading(doc, "1A.4 Presentation Attacks and Liveness Detection")
    body(doc,
         "Any biometric system is vulnerable to presentation (spoofing) attacks, in "
         "which an attacker presents an artefact \u2014 a printed photograph, a digital "
         "replay on a screen, or a physical replica \u2014 instead of a live trait. "
         "Liveness detection, also called presentation-attack detection, aims to "
         "distinguish a genuine living trait from such artefacts. Software-based "
         "liveness methods analyse texture, frequency content, colour, and motion. "
         "Texture descriptors such as Local Binary Patterns are effective against 2D "
         "attacks because printed and displayed surfaces lose the fine micro-texture "
         "of living skin and often introduce tell-tale artefacts such as screen "
         "moire. Hardware-based methods, such as near-infrared or vein imaging, are "
         "more robust but require specialized sensors. This project uses a "
         "lightweight software approach suited to a standard RGB webcam, combining "
         "texture, sharpness, and colour cues.")

    subheading(doc, "1A.5 Contactless and Biometric Payments")
    body(doc,
         "Commercial interest in biometric payments has grown rapidly, with "
         "large-scale deployments of palm-based payment and access systems in retail "
         "and transit. These systems typically pair a biometric with strong liveness "
         "hardware, encrypted template storage, and tokenized links to a funding "
         "source, and they operate under strict regulatory and privacy frameworks. "
         "Academic prototypes, by contrast, focus on demonstrating the core "
         "capture-to-decision pipeline on accessible hardware. This project follows "
         "the latter tradition: it reproduces the essential stages of a biometric "
         "payment \u2014 capture, liveness, matching, and risk-gated settlement \u2014 while "
         "being explicit that the money movement is simulated and that production "
         "deployment would require additional hardware and security controls.")

    subheading(doc, "1A.6 Research Gap Addressed")
    body(doc,
         "Much published work treats palmprint recognition and payment logic as "
         "separate problems. This project integrates them into a single, coherent, "
         "self-contained pipeline in which the biometric decision is explicitly "
         "wrapped in transaction-level risk controls \u2014 a hard per-scan ceiling, an "
         "ordered gating sequence, and an append-only audit ledger \u2014 and in which "
         "every stage is observable to the user. The emphasis on an honest, "
         "CPU-only, open-source implementation with transparent operating thresholds "
         "is the practical contribution of this work.")


def chapter2(doc):
    heading(doc, "2. Research Methodology")

    subheading(doc, "2.1 Overall Approach")
    body(doc,
         "The system was built around a staged biometric pipeline in which each "
         "stage has a single, well-defined responsibility and passes a clean "
         "artifact to the next. This modular design makes each stage independently "
         "testable and allows thresholds to be tuned without disturbing the rest of "
         "the system. The five stages are: (1) palm detection and ROI extraction, "
         "(2) liveness / anti-spoofing, (3) deep-feature embedding, (4) biometric "
         "matching, and (5) gated payment processing.")

    subheading(doc, "2.2 Data Capture and Preprocessing")
    body(doc,
         "Input is captured as discrete frames from the browser camera using "
         "Streamlit\u2019s built-in camera widget, which avoids any additional WebRTC "
         "service. Each frame is converted to the BGR colour convention used by "
         "OpenCV. The MediaPipe Tasks HandLandmarker locates 21 hand keypoints; a "
         "subset of palm landmarks (wrist, thumb CMC, and the four finger MCP "
         "joints) defines a padded square bounding box. The cropped region is "
         "resized to 224\u00d7224 pixels and lighting-normalized with CLAHE (Contrast "
         "Limited Adaptive Histogram Equalization) on the luminance channel so that "
         "palmprint texture remains stable across different ambient lighting.")

    subheading(doc, "2.3 Liveness Strategy")
    body(doc,
         "Because the user takes discrete snapshots rather than a continuous video "
         "stream, cross-frame motion analysis is unreliable. The project therefore "
         "adopts a single-frame liveness strategy that scores three complementary "
         "appearance signals and requires a majority (two of three) to pass: LBP "
         "texture entropy, variance-of-Laplacian sharpness, and HSV saturation. A "
         "flat printout or a screen replay typically fails at least one of these, "
         "while a genuine palm in reasonable lighting passes.")

    subheading(doc, "2.4 Embedding and Matching Strategy")
    body(doc,
         "Rather than training a palmprint network from scratch \u2014 which would "
         "require a labelled palmprint dataset and GPU time \u2014 the methodology reuses "
         "a MobileNetV3-Large backbone pretrained on ImageNet as a frozen feature "
         "extractor. Its 960-dimensional pooled features are projected to a fixed "
         "128-dimensional vector through a deterministic, seeded projection matrix "
         "and L2-normalized. Because the same deterministic network is used for both "
         "enrollment and verification, embeddings remain internally consistent, so "
         "cosine similarity reduces to a dot product and provides a stable match "
         "confidence. During enrollment, several samples are averaged into a single "
         "robust template.")

    subheading(doc, "2.5 Risk-Control Methodology")
    body(doc,
         "Authentication alone is not sufficient for payments. The methodology wraps "
         "the biometric decision in a strict, ordered risk-control chain so that a "
         "transaction is approved only when liveness passes, the identity match "
         "meets the confidence threshold, the amount is positive and within the hard "
         "\u20b92,000 per-scan ceiling, and the wallet balance is sufficient. Every "
         "attempt \u2014 approved or rejected \u2014 is written to an append-only ledger, so "
         "the transaction history doubles as an audit log.")

    subheading(doc, "2.6 Evaluation Methodology")
    body(doc,
         "The system was evaluated functionally through scenario-based testing: "
         "genuine enrollment and payment, rejection of printed/screen spoofs, "
         "rejection of unenrolled palms, enforcement of the transaction cap, and "
         "handling of insufficient balance. A lightweight smoke test exercises the "
         "import graph and core objects to confirm the pipeline wires together "
         "correctly on a fresh environment.")

    subheading(doc, "2.7 Requirement Analysis")
    body(doc,
         "The functional and non-functional requirements were derived directly from "
         "the objectives. Functional requirements include palm enrollment with "
         "multi-sample templating, PIN-based user login, palm-based payment "
         "authorization, wallet top-up, administrative user management, and a "
         "queryable transaction history. Non-functional requirements include running "
         "on CPU with a standard webcam, sub-second per-stage processing for an "
         "interactive feel, deterministic embeddings so a template matches the same "
         "palm later, secure storage of PINs as salted hashes, and resilience to "
         "offline operation (the embedder falls back gracefully when pretrained "
         "weights cannot be downloaded).")

    subheading(doc, "2.8 Feasibility")
    body(doc,
         "Technical feasibility is established by the fact that every component is "
         "available as a mature open-source library and runs on CPU. Economic "
         "feasibility is strong because the only hardware required is a commodity "
         "webcam and the software stack is free. Operational feasibility is "
         "supported by the simple, role-based interface that requires no training to "
         "use at a kiosk. The main risk \u2014 biometric accuracy with a non-specialized "
         "backbone \u2014 is mitigated by the multi-sample enrollment template and an "
         "operating threshold tuned for the chosen backbone.")

    subheading(doc, "2.9 Development Methodology")
    body(doc,
         "Development followed an incremental, module-first methodology. Each stage "
         "of the pipeline was implemented and tested in isolation behind a small, "
         "stable interface (for example, the detector returns a PalmResult, the "
         "liveness module returns a LivenessResult, and the matcher returns a "
         "MatchResult). Only after the individual stages behaved correctly were they "
         "composed in the Streamlit UI. Centralizing every threshold in a single "
         "configuration module meant the system could be tuned and re-evaluated "
         "without touching stage logic, which shortened each iteration.")


def chapter3(doc):
    heading(doc, "3. System Flow Chart")

    subheading(doc, "3.1 End-to-End Pipeline")
    body(doc,
         "Figure 3.1 shows the complete flow from camera capture to payment "
         "settlement. A live RGB frame is passed to the palm detector, which emits a "
         "normalized palm ROI. The ROI is scored for liveness; only live ROIs "
         "continue. A live ROI is embedded into a 128-D vector and matched against "
         "enrolled templates. If the best match meets the threshold, the payment "
         "engine applies its risk checks and either deducts the wallet and issues a "
         "receipt or rejects the transaction with a specific status.")
    code_block(doc,
        "Live RGB camera frame\n"
        "        |\n"
        "        v\n"
        "MediaPipe HandLandmarker  --> 21 hand keypoints\n"
        "        |\n"
        "        v\n"
        "Crop + normalize palm ROI (CLAHE, 224x224)\n"
        "        |\n"
        "        v\n"
        "Liveness check (LBP entropy + sharpness + saturation)\n"
        "        | live?\n"
        "        v\n"
        "MobileNetV3 backbone --> 128-D L2-normalized embedding\n"
        "        |\n"
        "        v\n"
        "Cosine similarity vs. enrolled vectors (SQLite)\n"
        "        | match >= threshold?\n"
        "        v\n"
        "Payment engine: amount > 0, <= Rs.2000, balance ok?\n"
        "        |\n"
        "        v\n"
        "Deduct wallet + log receipt  (APPROVED)")
    caption(doc, "Figure 3.1 \u2014 End-to-end system flow of the palm payment gateway")

    subheading(doc, "3.2 Payment Decision Gating")
    body(doc,
         "Figure 3.2 details the ordered decision gates inside the payment engine. "
         "The gates are evaluated in sequence, and the first failing gate "
         "determines the rejection status. This ordering ensures, for example, that "
         "a spoof is reported as SPOOF_DETECTED rather than leaking information about "
         "whether the palm would otherwise have matched.")
    code_block(doc,
        "START\n"
        "  |\n"
        "  +--> Liveness passed?        -- no --> SPOOF_DETECTED\n"
        "  |            | yes\n"
        "  +--> Match >= threshold?     -- no --> USER_UNRECOGNIZED\n"
        "  |            | yes\n"
        "  +--> Amount > 0?             -- no --> INVALID_AMOUNT\n"
        "  |            | yes\n"
        "  +--> Amount <= Rs.2000?      -- no --> LIMIT_EXCEEDED\n"
        "  |            | yes\n"
        "  +--> Balance >= amount?      -- no --> INSUFFICIENT_FUNDS\n"
        "  |            | yes\n"
        "  v\n"
        "APPROVED  (deduct wallet, log receipt)")
    caption(doc, "Figure 3.2 \u2014 Payment decision gating sequence")


def chapter4(doc):
    heading(doc, "4. Tools and Technologies Used")

    subheading(doc, "4.1 Programming Language and Runtime")
    body(doc,
         "The entire system is implemented in Python, chosen because it offers the "
         "richest and most mature ecosystem for computer vision, image processing, "
         "and rapid application development. Python allows a complete, working "
         "biometric pipeline to be assembled from well-tested open-source libraries "
         "rather than hand-written low-level code, which shortens development time "
         "and keeps the implementation readable and maintainable. The codebase is "
         "compatible with Python versions 3.10 through 3.13, so it runs on current "
         "interpreters without modification.")
    body(doc,
         "A central design constraint is that the whole pipeline must run on an "
         "ordinary CPU with a standard RGB webcam, with no dependency on a dedicated "
         "GPU or any specialized biometric sensor. This constraint shaped every "
         "technology choice: each stage uses algorithms whose cost is modest enough "
         "to complete within an interactive response time on commodity hardware. The "
         "benefit is portability \u2014 the system can be demonstrated on a typical "
         "laptop \u2014 and reproducibility, because there is no reliance on GPU drivers, "
         "CUDA versions, or cloud services. The trade-off is that the recognition "
         "model is a classical, hand-engineered descriptor rather than a large "
         "trained neural network, which is discussed in Section 4.5.")

    subheading(doc, "4.2 Core Libraries")
    body(doc,
         "The application is built on a small, deliberately chosen set of "
         "open-source libraries. Each library is responsible for one well-defined "
         "concern in the pipeline, which keeps the dependency surface small and the "
         "responsibilities clear. Table 4.1 summarizes each library, the version "
         "range the project targets, and its specific role.")
    make_table(doc,
        ["Library", "Version", "Role in the project"],
        [
            ["Streamlit", ">=1.39, <2", "Web UI: enrollment, payment, wallet, admin, and in-browser camera capture"],
            ["OpenCV (opencv-python)", ">=4.10", "Colour conversion, cropping, CLAHE, Gabor filtering, Laplacian sharpness"],
            ["MediaPipe", ">=0.10.31, <0.11", "HandLandmarker (Tasks API) for 21 palm keypoints"],
            ["NumPy", ">=2.0, <3", "Vector math, embedding storage, cosine similarity"],
            ["scikit-image", ">=0.24", "Local Binary Pattern texture features (embedding + liveness)"],
            ["Pillow", ">=10.4", "Decoding captured camera images into arrays"],
            ["pandas", ">=2.2", "Tabular display of users and the transaction ledger"],
            ["SQLite (stdlib sqlite3)", "built-in", "Persistence of users, palm templates, and the ledger"],
            ["PyTorch / torchvision", "optional", "Legacy backbone support; not required by the current embedder"],
        ],
        widths=[Cm(4.2), Cm(3.0), Cm(8.0)])
    caption(doc, "Table 4.1 \u2014 Core libraries and their roles")
    body(doc,
         "Streamlit was selected for the user interface because it turns a plain "
         "Python script into an interactive web application without any front-end "
         "code, and because its built-in camera widget captures webcam frames "
         "directly in the browser. This removes the need for a separate WebRTC "
         "service or JavaScript layer and keeps the entire system in one language. "
         "OpenCV and scikit-image together provide the image-processing primitives "
         "the pipeline depends on, from colour-space conversion to the Gabor and "
         "Local Binary Pattern operators used to describe palm texture. NumPy "
         "underlies all numerical work, including the storage of templates as "
         "compact float arrays and the cosine-similarity comparison at match time. "
         "SQLite, part of the Python standard library, supplies zero-configuration "
         "persistence that needs no separate database server.")

    subheading(doc, "4.3 Palm Detection: MediaPipe Tasks HandLandmarker")
    body(doc,
         "Palm detection is handled by MediaPipe, a widely used, highly optimized "
         "framework for real-time perception. The project uses the modern MediaPipe "
         "Tasks HandLandmarker rather than the legacy mp.solutions.hands module. "
         "This choice is deliberate and necessary: on Apple Silicon macOS the "
         "MediaPipe wheels ship only the Tasks API, and MediaPipe 1.x removed the "
         "mp.solutions package entirely. The Tasks API produces the same 21-landmark "
         "hand topology as the legacy solution, so the downstream region-of-interest "
         "logic is unaffected. The dependency is pinned to the 0.10.x line because "
         "that line ships Python 3.13 wheels, is compatible with NumPy 2.x, and "
         "retains the required HandLandmarker API surface.")
    body(doc,
         "The HandLandmarker is loaded from a pre-trained model asset "
         "(hand_landmarker.task, approximately 7.8 MB) that is fetched once during "
         "setup and cached locally. It is configured for a single hand with "
         "deliberately low detection and tracking confidence thresholds so that an "
         "open palm is picked up easily across a range of angles, distances, and "
         "lighting conditions. Running the detector in single-image mode suits the "
         "snapshot-based capture used by the Streamlit camera widget.")

    subheading(doc, "4.4 Image Processing: OpenCV and scikit-image")
    body(doc,
         "Once a hand is located, OpenCV performs the geometric and photometric "
         "preparation of the palm region. It crops the padded square bounding box "
         "derived from the palm landmarks, resizes it to a fixed 224\u00d7224 pixels, and "
         "applies Contrast Limited Adaptive Histogram Equalization (CLAHE) on the "
         "luminance channel. CLAHE equalizes local contrast so that palm-line and "
         "ridge texture remains stable even when ambient lighting changes between "
         "enrollment and verification, which directly improves recognition "
         "consistency.")
    body(doc,
         "OpenCV also provides the Gabor filter bank used by the embedding stage and "
         "the Laplacian operator used by the liveness stage, while scikit-image "
         "supplies the Local Binary Pattern operator. Keeping these two "
         "complementary libraries lets the project use the best-maintained "
         "implementation of each operator rather than re-implementing them.")

    subheading(doc, "4.5 Feature Embedding: Gabor Filter Bank and Local Binary Patterns")
    body(doc,
         "The recognition core converts a palm region into a fixed-length numeric "
         "template, or embedding, so that two palms can be compared by a single "
         "similarity score. An earlier version of the system used a general-purpose "
         "convolutional neural network (MobileNetV3) pretrained on natural images as "
         "a frozen feature extractor. In testing this proved unsuitable: because the "
         "network was never trained to tell palms apart, different palms produced "
         "very similar embeddings, so enrolling several users caused frequent "
         "collisions and genuine re-captures of the same palm sometimes scored only "
         "around eighty per cent against their own template. The genuine and "
         "impostor score ranges overlapped, so no single acceptance threshold could "
         "separate them.")
    body(doc,
         "The current implementation replaces that network with a palmprint-specific "
         "descriptor built from two classical, training-free, CPU-only families of "
         "features. The first is a Gabor filter bank of six orientations and three "
         "spatial scales. Gabor energy is the foundation of classic palmprint coding "
         "schemes such as PalmCode and Competitive Code because it responds directly "
         "to the orientation and frequency of principal lines and wrinkles, which "
         "are highly distinctive between individuals and stable for the same palm. "
         "The second is a set of multi-scale uniform Local Binary Pattern histograms "
         "at radii one, two, and three, which capture the fine ridge and pore "
         "micro-texture that complements the Gabor line response.")
    body(doc,
         "Both feature families are computed on the CLAHE-normalized grayscale "
         "region, standardized to a comparable numerical scale, concatenated, and "
         "projected through a fixed, seeded projection matrix to a 128-dimensional "
         "vector that is finally L2-normalized. Because every step is deterministic, "
         "the same palm reliably reproduces its template at a later verification, "
         "which is the essential property for recognition. This descriptor needs no "
         "training data, no GPU, and no downloaded weights, so PyTorch and "
         "torchvision are no longer required for recognition; they are retained only "
         "as optional legacy support. The practical effect of the change is a clear "
         "separation between genuine and impostor scores, which is what allows the "
         "system to work correctly once more than one user is enrolled.")

    subheading(doc, "4.6 Matching: NumPy Cosine Similarity")
    body(doc,
         "Because every template is L2-normalized, the cosine similarity between two "
         "templates reduces to a simple dot product, which NumPy computes "
         "efficiently. At verification the query template is compared against every "
         "enrolled template in a linear scan, the best score is selected and clamped "
         "to the range zero to one, and an identity is accepted only if that best "
         "score meets the configured threshold. A linear scan is more than fast "
         "enough at prototype scale; the design notes that a dedicated vector index "
         "would be introduced only for very large enrollment populations.")

    subheading(doc, "4.7 Persistence: SQLite")
    body(doc,
         "All state is stored in a single SQLite database file created automatically "
         "at runtime. SQLite was chosen because it requires no separate server "
         "process, stores the whole database in one portable file, and is part of "
         "the Python standard library, so there is nothing extra to install or "
         "administer. The database holds three tables: enrolled users with their "
         "wallet balances and salted PIN hashes, one 128-dimensional palm template "
         "per user stored as a compact binary blob, and an append-only ledger of "
         "every transaction attempt. The schema is created and migrated "
         "idempotently on start-up, and the application re-creates the schema "
         "automatically if the database file is reset between runs.")

    subheading(doc, "4.8 User Interface and Delivery: Streamlit")
    body(doc,
         "The complete application is delivered as a single Streamlit program that "
         "presents a role-based interface: public enrollment and payment, an "
         "authenticated user area for viewing transactions and topping up a wallet, "
         "and a single administrator area for managing users and auditing the "
         "ledger. Expensive resources \u2014 the hand detector, the embedder, and the "
         "database connection \u2014 are created once and cached for the session so that "
         "interactions remain responsive. Streamlit\u2019s caching and automatic "
         "re-execution model keeps the code simple while still behaving like a "
         "stateful web application.")

    subheading(doc, "4.9 Configurable Thresholds")
    body(doc,
         "All tunable parameters are centralized in a single configuration module so "
         "that behaviour is consistent across the user interface and the backend and "
         "so that the system can be re-tuned without touching stage logic. Table 4.2 "
         "lists the key operating points and their purpose.")
    make_table(doc,
        ["Parameter", "Value", "Purpose"],
        [
            ["EMBEDDING_DIM", "128", "Dimensionality of the palm template vector"],
            ["ROI_SIZE", "224", "Square palm ROI size used for feature extraction"],
            ["MATCH_THRESHOLD", "0.80 (80%)", "Minimum cosine similarity to accept an identity"],
            ["ENROLL_SAMPLES", "5", "Palm samples averaged into one template"],
            ["GABOR orientations x scales", "6 x 3", "Line-response filters in the embedding descriptor"],
            ["LBP radii", "1, 2, 3", "Multi-scale texture histograms in the embedding"],
            ["LBP_ENTROPY_MIN", "2.2", "Minimum texture entropy to pass liveness"],
            ["SHARPNESS_MIN", "15.0", "Minimum Laplacian variance (focus) for liveness"],
            ["SATURATION_MIN/MAX", "8.0 / 230.0", "Plausible skin saturation band for liveness"],
            ["LIVENESS_SIGNALS_REQUIRED", "2 of 3", "Majority of signals needed to be judged live"],
            ["TRANSACTION_CAP", "\u20b92,000", "Hard per-scan payment ceiling"],
            ["DEFAULT_WALLET_BALANCE", "\u20b95,000", "Seed balance for a new enrollee"],
        ],
        widths=[Cm(4.6), Cm(2.8), Cm(7.8)])
    caption(doc, "Table 4.2 \u2014 Configurable thresholds and operating points")
    body(doc,
         "The match threshold deserves particular note. It was lowered from an "
         "earlier value of 0.90 to 0.80 when the embedding was changed to the Gabor "
         "and Local Binary Pattern descriptor. With the new descriptor the same palm "
         "scores well above this value while different palms fall well below it, so "
         "0.80 sits in the clear gap between the genuine and impostor score "
         "distributions. Centralizing this and every other parameter in one place "
         "means the operating point can be re-calibrated quickly as the system is "
         "tested with more users.")

    subheading(doc, "4.10 Development and Testing Tools")
    body(doc,
         "Development used a standard Python virtual environment to isolate the "
         "project\u2019s dependencies, with the exact version ranges in Table 4.1 pinned "
         "in a requirements file for reproducible installation. A self-contained "
         "smoke test exercises the full import graph and the core objects \u2014 "
         "embedder determinism, database enrollment, self-matching, the payment "
         "gating logic, and authentication \u2014 without needing a camera or the user "
         "interface, so the pipeline can be validated quickly on any machine. "
         "Together these tools make the system straightforward to install, run, and "
         "verify on commodity hardware.")


def chapter5(doc):
    heading(doc, "5. Solution Implementation")

    subheading(doc, "5.1 Implementation Overview")
    body(doc,
         "The solution is implemented as a staged biometric pipeline wrapped in a "
         "role-based web application. Each stage of the pipeline performs one "
         "well-defined transformation and hands a clean, typed artifact to the next "
         "stage: the detector returns a palm region, the liveness module returns a "
         "verdict, the embedder returns a template, the matcher returns an identity "
         "decision, and the payment engine returns a transaction outcome. This "
         "separation of concerns is the central implementation idea of the project. "
         "It makes every stage independently testable, allows the operating "
         "thresholds to be tuned in one place without disturbing the surrounding "
         "logic, and keeps the data that flows between stages explicit and easy to "
         "reason about.")
    body(doc,
         "This chapter walks through the implementation in the order data flows "
         "through the system: the project structure, configuration, palm detection "
         "and region-of-interest extraction, liveness verification, feature "
         "embedding, biometric matching, the persistence layer, the payment engine, "
         "authentication, and finally the user interface that ties everything "
         "together. Representative code is included for the parts of the system where "
         "the implementation detail matters to correctness.")

    subheading(doc, "5.2 Project Structure")
    body(doc,
         "The codebase is organized as a thin Streamlit presentation layer (app.py) "
         "over a package of backend modules, with a single configuration module and "
         "a runtime data directory for the SQLite database. Each backend module owns "
         "exactly one responsibility, so the dependency graph is shallow and the code "
         "is easy to navigate.")
    code_block(doc,
        "palmpay/\n"
        "  app.py               # Streamlit UI (enroll / pay / history / admin)\n"
        "  config.py            # thresholds, paths, limits\n"
        "  requirements.txt\n"
        "  palmpay/\n"
        "     palm_detector.py  # MediaPipe hands + ROI crop & normalization\n"
        "     liveness.py       # LBP texture + sharpness + colour anti-spoofing\n"
        "     embedder.py       # Gabor + multi-scale LBP -> 128-D embedding\n"
        "     matcher.py        # cosine similarity matching\n"
        "     database.py       # SQLite: users, embeddings, wallet, transactions\n"
        "     payment.py        # payment engine (threshold + Rs.2000 cap)\n"
        "     auth.py           # single admin + per-user PIN login\n"
        "  data/                # SQLite DB (created at runtime)")
    caption(doc, "Figure 5.1 \u2014 Module interaction and data flow")
    body(doc,
         "The presentation layer never performs image processing or database access "
         "directly; it delegates to the backend modules and is responsible only for "
         "capturing input, invoking the pipeline, and rendering results. This keeps "
         "the business logic independent of the user interface and means the same "
         "backend can be driven by the automated smoke test with no camera or "
         "browser involved.")

    subheading(doc, "5.3 Configuration Module")
    body(doc,
         "All tunable behaviour is concentrated in config.py. It defines filesystem "
         "paths (the data directory, the SQLite database file, and the hand "
         "landmarker model), the biometric parameters (embedding dimensionality and "
         "region size), the match threshold, the number of enrollment samples, the "
         "liveness thresholds, and the payment limits. The data and model "
         "directories are created at import time so the application never fails on a "
         "missing folder. Centralizing these values means a reviewer can see the "
         "entire operating envelope of the system at a glance, and the system can be "
         "re-tuned by editing one file.")
    code_block(doc,
        "EMBEDDING_DIM   = 128        # palm template length\n"
        "ROI_SIZE        = 224        # square palm region\n"
        "MATCH_THRESHOLD = 0.80       # min cosine similarity to accept\n"
        "ENROLL_SAMPLES  = 5          # samples averaged per template\n"
        "TRANSACTION_CAP = 2000.0     # hard per-scan ceiling (INR)\n"
        "DEFAULT_WALLET_BALANCE = 5000.0")

    subheading(doc, "5.4 Palm Detection and ROI Extraction")
    body(doc,
         "The PalmDetector class wraps the MediaPipe Tasks HandLandmarker. It is "
         "configured for a single hand with deliberately low detection and tracking "
         "confidence so that an open palm is picked up easily across varied angles, "
         "distances, and lighting. For each frame the detector returns a PalmResult "
         "object containing a boolean found flag, the normalized region of interest, "
         "the twenty-one pixel-space landmarks, the palm bounding box, and an "
         "annotated copy of the frame with the hand skeleton drawn for display.")
    body(doc,
         "The palm bounding box is derived from a stable subset of the landmarks \u2014 "
         "the wrist, the thumb carpometacarpal joint, and the four finger "
         "metacarpophalangeal joints \u2014 rather than from the fingertips, which move "
         "the most. The spread of these points is padded by a factor of 1.6, "
         "squared, and clamped to the frame boundary. The resulting crop is resized "
         "to 224\u00d7224 pixels and lighting-normalized. This landmark-anchored cropping "
         "is what makes the region consistent between enrollment and a later "
         "verification of the same palm.")
    code_block(doc,
        "_PALM_LANDMARKS = (0, 1, 5, 9, 13, 17)   # wrist, thumb CMC, finger MCPs\n"
        "\n"
        "def _extract_roi(frame_bgr, bbox):\n"
        "    x1, y1, x2, y2 = bbox\n"
        "    crop = frame_bgr[y1:y2, x1:x2]\n"
        "    roi  = cv2.resize(crop, (ROI_SIZE, ROI_SIZE), cv2.INTER_AREA)\n"
        "    return _normalize_lighting(roi)       # CLAHE on L channel")
    caption(doc, "Figure 5.2 \u2014 Palm ROI extraction from 21 hand landmarks")
    body(doc,
         "Lighting normalization applies Contrast Limited Adaptive Histogram "
         "Equalization to the luminance channel of the region in LAB colour space. "
         "Unlike global histogram equalization, CLAHE equalizes contrast locally and "
         "clips the amplification of noise, which preserves palm-line and ridge "
         "structure while suppressing the effect of uneven ambient lighting. The "
         "colour channels are left untouched so that the liveness stage can still "
         "inspect saturation.")

    subheading(doc, "5.5 Liveness / Anti-Spoofing")
    body(doc,
         "The liveness module scores a single captured region on three complementary "
         "appearance signals and requires a majority to pass. The design uses a "
         "single frame rather than cross-frame motion because the Streamlit camera "
         "widget captures discrete snapshots, which makes motion analysis "
         "unreliable. Each signal targets a different weakness of a two-dimensional "
         "presentation attack.")
    bullet(doc, "Texture entropy from the uniform Local Binary Pattern histogram: "
           "living skin carries rich high-frequency micro-texture, whereas a print "
           "or screen loses that detail and yields a lower-entropy histogram.")
    bullet(doc, "Sharpness as the variance of the Laplacian: a genuine palm held to "
           "the camera is reasonably sharp, while many spoofs are out of focus or "
           "show screen moire that depresses genuine edge energy.")
    bullet(doc, "Colour sanity as mean HSV saturation: live skin sits in a plausible "
           "saturation band, while grayscale printouts are near-zero and some screen "
           "images are unnaturally saturated.")
    code_block(doc,
        "texture_ok   = entropy    >= LBP_ENTROPY_MIN      # 2.2\n"
        "sharpness_ok = sharpness  >= SHARPNESS_MIN        # 15.0\n"
        "colour_ok    = SAT_MIN <= saturation <= SAT_MAX   # 8..230\n"
        "passed  = texture_ok + sharpness_ok + colour_ok\n"
        "is_live = passed >= LIVENESS_SIGNALS_REQUIRED      # 2 of 3")
    caption(doc, "Figure 5.3 \u2014 Three-signal single-frame liveness check")
    body(doc,
         "The module returns a LivenessResult that exposes each individual signal "
         "value, whether it passed, the count of passing signals, and a "
         "human-readable reason. The user interface surfaces all of this during "
         "payment so the liveness decision is transparent rather than a black box. "
         "The same check is reused during enrollment so that only genuine palm "
         "samples are ever stored in a template.")

    subheading(doc, "5.6 Feature Embedding")
    body(doc,
         "The embedding stage converts a palm region into a fixed-length 128-"
         "dimensional template so that two palms can be compared with a single "
         "similarity score. The implementation of this stage was revised during the "
         "project. The first version used a MobileNetV3 convolutional network, "
         "pretrained on natural images, as a frozen feature extractor whose output "
         "was projected to 128 dimensions. Testing showed this was not "
         "discriminative between palms: because the network had never been trained "
         "to separate palmprints, different palms produced very similar templates, "
         "so a genuine palm sometimes matched itself at only around eighty per cent "
         "while different palms also scored highly. Enrolling several users caused "
         "frequent collisions, and no single acceptance threshold could separate "
         "genuine from impostor.")
    body(doc,
         "The current PalmEmbedder replaces that network with a palmprint-specific "
         "descriptor built from two classical, deterministic, CPU-only feature "
         "families. A Gabor filter bank of six orientations and three scales captures "
         "the orientation and frequency of principal palm lines \u2014 the same cue used "
         "by classic palmprint coding schemes \u2014 and its response is pooled over a "
         "4\u00d74 spatial grid to retain coarse layout while tolerating small shifts. "
         "Multi-scale uniform Local Binary Pattern histograms at radii one, two, and "
         "three capture the fine ridge micro-texture. The two families are "
         "standardized to a comparable scale, concatenated, projected through a "
         "fixed seeded matrix to 128 dimensions, and L2-normalized.")
    code_block(doc,
        "gray  = CLAHE(gray_resize(roi))              # normalized grayscale\n"
        "gabor = gabor_bank(gray)   # 6 orientations x 3 scales, 4x4 pooled\n"
        "lbp   = multiscale_lbp(gray)                 # radii 1, 2, 3\n"
        "raw   = concat(zscore(gabor), zscore(lbp))\n"
        "emb   = raw @ projection                     # -> 128-D, seeded\n"
        "emb   = emb / np.linalg.norm(emb)            # L2-normalize")
    caption(doc, "Figure 5.4 \u2014 Gabor + multi-scale LBP feature extraction to 128-D embedding")
    body(doc,
         "Because every operation is deterministic and uses no downloaded weights, "
         "the same palm reproduces its template reliably at a later verification, and "
         "the system runs fully offline. During enrollment, embed_batch_mean averages "
         "the embeddings of the five captured samples and re-normalizes the mean, "
         "producing a single robust template per user that is less sensitive to the "
         "variation in any one capture.")

    subheading(doc, "5.7 Biometric Matching")
    body(doc,
         "The matcher computes cosine similarity between the query template and every "
         "enrolled template. Because templates are L2-normalized, cosine similarity "
         "is simply their dot product and lies between minus one and one; the matcher "
         "selects the best score, clamps it to the range zero to one for a clean "
         "confidence reading, and declares a match only if the best score meets the "
         "configured threshold of 0.80. The MatchResult carries the matched user id, "
         "the name, the raw score, and a confidence percentage. Reporting the "
         "confidence next to the required threshold makes each decision auditable "
         "rather than an opaque accept or reject.")
    code_block(doc,
        "def cosine_similarity(a, b):\n"
        "    na, nb = norm(a), norm(b)\n"
        "    return 0.0 if na == 0 or nb == 0 else dot(a, b) / (na * nb)\n"
        "\n"
        "best = max(cosine_similarity(query, e) for _, _, e in enrolled)\n"
        "matched = best >= MATCH_THRESHOLD            # 0.80")

    subheading(doc, "5.8 Persistence Layer")
    body(doc,
         "The Database class manages three tables in SQLite and exposes a small, "
         "typed API for the rest of the system. User PINs are stored as salted "
         "SHA-256 hashes, with the per-user salt and the digest stored together, and "
         "are never kept in plaintext. Palm templates are stored as raw float32 "
         "binary blobs alongside their dimensionality, so they can be reconstructed "
         "exactly. A linear scan with cosine similarity is more than fast enough at "
         "prototype scale; the design notes that introducing a dedicated vector "
         "index later would touch only the enrollment write path and the embedding "
         "read path. The schema is created idempotently on start-up, a lightweight "
         "migration adds columns introduced after the first release, and an "
         "ensure_schema recovery step rebuilds missing tables if the database file is "
         "reset between runs.")
    make_table(doc,
        ["Table", "Key columns", "Purpose"],
        [
            ["users", "id, name, wallet_balance, pin_hash, created_at", "Enrolled identities and wallet balance"],
            ["embeddings", "user_id, dim, vector (blob), created_at", "One 128-D palm template per user"],
            ["transactions", "id, user_id, name, amount, status, confidence, reason, created_at", "Append-only ledger / audit log"],
        ],
        widths=[Cm(2.8), Cm(6.6), Cm(5.8)])
    caption(doc, "Table 5.1 \u2014 SQLite database schema")
    body(doc,
         "Wallet operations go through a single adjust_balance method that applies a "
         "signed delta and returns the new balance, so both debits (payments) and "
         "credits (top-ups) share one code path. Transaction logging is a separate, "
         "append-only operation, which is why the ledger retains rejected attempts "
         "as well as successful ones.")

    subheading(doc, "5.9 Payment Engine")
    body(doc,
         "The PaymentEngine implements the ordered decision chain that gates every "
         "transaction and logs every attempt, successful or not. The gates are "
         "evaluated in a fixed sequence, and the first failing gate determines the "
         "outcome, which means a spoof is reported as a spoof rather than leaking "
         "whether the palm would otherwise have matched. On approval the wallet is "
         "debited and a receipt record is written in the same operation.")
    make_table(doc,
        ["Order", "Gate", "Status if it fails"],
        [
            ["1", "Liveness must pass", "SPOOF_DETECTED"],
            ["2", "Match >= 80% threshold", "USER_UNRECOGNIZED"],
            ["3", "Amount > 0", "INVALID_AMOUNT"],
            ["4", "Amount <= \u20b92,000", "LIMIT_EXCEEDED"],
            ["5", "Wallet balance sufficient", "INSUFFICIENT_FUNDS"],
            ["6", "All gates pass", "APPROVED (deduct + receipt)"],
        ],
        widths=[Cm(1.6), Cm(7.0), Cm(6.6)])
    caption(doc, "Table 5.2 \u2014 Payment engine decision table and status codes")
    body(doc,
         "Each outcome is represented by a PaymentStatus enumeration value and a "
         "PaymentResult object carrying the amount, a human-readable message, the "
         "identified user when applicable, the confidence, the new balance, and the "
         "ledger transaction id. Because every attempt is logged, the transaction "
         "history doubles as a complete audit trail.")

    subheading(doc, "5.10 Authentication")
    body(doc,
         "Authentication is intentionally simple and is split into two paths. There "
         "is exactly one administrator identity whose credentials are fixed for the "
         "application and compared in constant time to reduce timing side-channels; "
         "the username and password default to a known pair but can be overridden "
         "through environment variables so that no secret need be hard-coded for a "
         "real deployment. Ordinary users authenticate with the name they enrolled "
         "under and the PIN they set at enrollment, and PIN verification is delegated "
         "to the salted-hash check in the persistence layer so there is a single "
         "source of truth for credential handling.")

    subheading(doc, "5.11 Enrollment Workflow in Detail")
    body(doc,
         "Enrollment is multi-sample by design in order to build a robust template. "
         "The operator enters a name and a four-to-six digit numeric PIN, then "
         "captures five palm shots. Each shot is independently run through detection "
         "and the single-frame liveness check, and only accepted regions are "
         "retained; a progress indicator shows how many of the required samples have "
         "been collected and a reset control clears them. When five valid samples are "
         "present and the chosen name is unique, the embedder averages their "
         "embeddings into one template, the user is created with a seed wallet of "
         "\u20b95,000, and the PIN is stored as a salted hash. The name-uniqueness check "
         "prevents accidental duplicate identities.")

    subheading(doc, "5.12 User Interface and Access Model")
    body(doc,
         "The Streamlit application defines three roles. Public users at the kiosk "
         "can enroll a palm and make a payment without logging in. An authenticated "
         "user, logging in with their enrolled name and PIN, can view their own "
         "transaction history and top up their wallet. The single administrator can "
         "list and remove enrolled users and inspect the full transaction ledger. "
         "The sidebar adapts its menu to the current role, and a session-state object "
         "tracks the role and the signed-in user across reruns.")
    body(doc,
         "Expensive resources \u2014 the hand detector, the embedder, and the database "
         "connection \u2014 are created once and cached for the session using Streamlit\u2019s "
         "resource cache, so they are not rebuilt on every interaction. Captured "
         "frames are converted between the browser\u2019s RGB convention and the BGR "
         "convention used by OpenCV at the boundary of the pipeline, keeping the "
         "colour handling consistent throughout the backend.")

    subheading(doc, "5.13 Computational Considerations")
    body(doc,
         "Each stage is deliberately inexpensive on CPU. Detection runs a single "
         "hand through the optimized MediaPipe model. Liveness is a small number of "
         "per-pixel operations over a 224\u00d7224 region. Embedding convolves the region "
         "with the Gabor bank, computes the Local Binary Pattern histograms, and "
         "performs one matrix multiply for the projection, all of which complete "
         "quickly without a GPU. Matching is a linear scan whose cost grows linearly "
         "with the number of enrolled users and is negligible at prototype scale. The "
         "shared cached instances ensure the one-time setup cost of the detector and "
         "embedder is paid once per session rather than per request.")

    subheading(doc, "5.14 Security Considerations in the Prototype")
    body(doc,
         "Although the payment is simulated, several security practices are already "
         "applied. PINs are hashed with SHA-256 over a per-user random salt, and "
         "verification recomputes the salted hash rather than comparing plaintext. "
         "The administrator credential is compared in constant time and is "
         "environment-overridable. The transaction ledger is append-only, so a "
         "complete history of every attempt is retained for audit. These measures are "
         "deliberately modest for an academic prototype and are extended in the "
         "future-scope recommendations, which include encrypting biometric templates "
         "at rest, introducing a secure element or key-management service, and "
         "conducting a formal security review before any real-money use.")

    subheading(doc, "5.15 Data Flow Through a Single Transaction")
    body(doc,
         "It is useful to trace a single payment end to end to see how the modules "
         "cooperate. The user interface captures a frame from the browser camera and "
         "converts it from RGB to the BGR convention used internally. The frame is "
         "passed to the detector, which returns a PalmResult; if no palm is found the "
         "interface stops and asks the user to retry. If a palm is found, its region "
         "is passed to the liveness module, which returns a LivenessResult with the "
         "three signal values and a verdict. The same region is passed to the "
         "embedder, which returns a 128-dimensional template. The matcher compares "
         "that template against every enrolled template fetched from the database and "
         "returns a MatchResult with the best identity and confidence. Finally the "
         "payment engine receives the amount, the match, and the liveness verdict, "
         "applies its ordered gates, writes a ledger entry, and returns a "
         "PaymentResult, which the interface renders as either a receipt or a "
         "specific rejection message. Every object that crosses a module boundary is "
         "a small, explicit data structure, which is what keeps the flow easy to "
         "follow and to test.")

    subheading(doc, "5.16 Error Handling and Edge Cases")
    body(doc,
         "The implementation handles the edge cases that occur in real use rather "
         "than assuming ideal input. An empty or zero-size region passed to the "
         "liveness module or the embedder is rejected explicitly instead of raising "
         "a low-level array error. A detection pass that finds no hand returns a "
         "result with its found flag set to false, so the interface can show a "
         "helpful retry prompt. The matcher guards against zero-norm vectors so that "
         "a degenerate template cannot cause a division error, and it clamps the best "
         "score into a clean range before reporting it. The payment engine validates "
         "the amount before touching the wallet, and it reports a specific status for "
         "a user whose record cannot be found rather than failing silently. These "
         "guards make the system behave predictably when the camera, the lighting, or "
         "the user does something unexpected.")

    subheading(doc, "5.17 Determinism and Reproducibility")
    body(doc,
         "A recognition system is only useful if an enrolled template matches the "
         "same palm at a later time, which requires the whole embedding path to be "
         "deterministic. Three implementation choices guarantee this. The feature "
         "extraction uses fixed Gabor kernels and fixed Local Binary Pattern "
         "parameters, so the same region always yields the same raw descriptor. The "
         "projection to 128 dimensions uses a matrix seeded with a fixed value, so it "
         "is identical on every run and every machine. And the preprocessing \u2014 "
         "grayscale conversion, resizing, and CLAHE \u2014 is applied identically during "
         "enrollment and verification. The automated smoke test explicitly checks "
         "this property by embedding the same region twice and confirming the two "
         "templates are essentially identical, because a loss of determinism here "
         "would silently break recognition.")

    subheading(doc, "5.18 Why Classical Features Over a Learned Model Here")
    body(doc,
         "The decision to use a classical Gabor and Local Binary Pattern descriptor "
         "rather than a learned network is worth stating plainly, because it runs "
         "against the common assumption that a neural network is always the stronger "
         "choice. A learned embedding is indeed superior when it is trained on the "
         "target domain with an objective that pulls same-identity samples together "
         "and pushes different identities apart. Without such training \u2014 and without "
         "a labelled palmprint dataset and the time to train on it \u2014 a borrowed "
         "network offers no guarantee of separating palms, as the project found in "
         "practice. The Gabor and Local Binary Pattern descriptor, by contrast, is "
         "engineered specifically to respond to the line orientation and ridge "
         "texture that distinguish palms, needs no training data, runs on CPU, and is "
         "fully deterministic. For a self-contained prototype these properties "
         "outweigh the theoretical ceiling of a trained model, and the trained model "
         "remains the clear next step for production, as noted in the future scope.")

    subheading(doc, "5.19 Detector Internals")
    body(doc,
         "The detector is constructed once from the hand landmarker model asset and "
         "then reused for every frame. Construction fails fast with a clear message "
         "if either the MediaPipe package or the model file is missing, which turns "
         "a confusing runtime crash into an actionable setup error. During a "
         "detection pass the frame is converted to RGB and wrapped in a MediaPipe "
         "image, the landmarker is run in single-image mode, and the first detected "
         "hand\u2019s landmarks are converted from normalized coordinates back into pixel "
         "coordinates using the frame width and height. The drawing routine renders "
         "the hand skeleton by connecting the standard landmark pairs and marking "
         "each keypoint, which is purely for display and does not affect the region "
         "that is fed to the pipeline. Keeping the annotated frame separate from the "
         "region used for recognition avoids any risk that the drawn overlay could "
         "contaminate the biometric features.")

    subheading(doc, "5.20 Gabor Filter Bank Construction")
    body(doc,
         "The Gabor bank is built once at start-up and cached, because recomputing "
         "the kernels per frame would be wasteful. For each of six orientations "
         "spaced evenly over a half turn, and for each of three wavelengths, a Gabor "
         "kernel is generated with a fixed envelope size, standard deviation, and "
         "aspect ratio. Each kernel has its mean subtracted so that it responds to "
         "local structure rather than to flat brightness, which makes the response "
         "robust to overall lighting level. At feature-extraction time each kernel is "
         "convolved with the normalized grayscale region, the absolute response is "
         "taken, and that response is average-pooled over a four-by-four spatial "
         "grid. The grid pooling is a deliberate compromise: it preserves the coarse "
         "spatial arrangement of the palm lines, which is discriminative, while "
         "tolerating the small translations and rotations that occur between "
         "captures, which would otherwise reduce genuine similarity.")

    subheading(doc, "5.21 Local Binary Pattern Computation")
    body(doc,
         "The Local Binary Pattern features complement the Gabor response by "
         "capturing fine texture at the scale of individual ridges and creases. For "
         "each of three radii the uniform Local Binary Pattern is computed over the "
         "normalized grayscale region, and a normalized histogram of the resulting "
         "codes is taken. The uniform variant groups the many possible patterns into "
         "a compact set of perceptually meaningful ones, which keeps the histogram "
         "short and stable. Using three radii captures texture at three scales, so "
         "the descriptor is not tied to one particular ridge spacing. The histograms "
         "from the three radii are concatenated with the pooled Gabor response to "
         "form the raw descriptor, after each family has been standardized so that "
         "neither dominates the subsequent projection purely because of its numeric "
         "range.")

    subheading(doc, "5.22 Database API Surface")
    body(doc,
         "The persistence layer exposes a deliberately small set of operations so "
         "that the rest of the system never writes raw SQL. Enrollment inserts a user "
         "and their template in one logical operation. Lookups are provided by id and "
         "by name, with name comparison done case-insensitively so that minor "
         "capitalization differences do not create duplicate identities. A single "
         "method returns all enrolled templates for the matcher. Wallet changes go "
         "through one signed-delta method shared by payments and top-ups. Transaction "
         "logging and per-user or global transaction listing complete the surface. "
         "Each method opens a short-lived connection with foreign keys enabled and "
         "returns plain data objects rather than database cursors, which keeps the "
         "database an implementation detail that the rest of the system does not "
         "depend on directly. This narrow surface is also what makes it realistic to "
         "swap SQLite for another store in future without disturbing the pipeline.")

    subheading(doc, "5.23 Streamlit Caching and Session Model")
    body(doc,
         "The interface relies on two Streamlit facilities to behave like a stateful "
         "application despite its script-rerun execution model. Resource caching "
         "ensures that the detector, embedder, and database are created once and "
         "reused, because recreating them on every interaction would make the "
         "application unusably slow. Session state holds the current role and the "
         "signed-in user across reruns, so a login persists until the user logs out. "
         "The capture widgets are keyed so that the enrollment camera and the payment "
         "camera do not interfere, and captured samples during enrollment are held in "
         "session state until the user either enrolls or resets. Understanding this "
         "model was also central to resolving the database-reset issue, because a "
         "cached database object survives a script rerun and therefore had to be made "
         "to self-heal when its underlying file changed.")

    subheading(doc, "5.24 Payment Engine Implementation Detail")
    body(doc,
         "The payment engine is implemented as a class that holds a reference to the "
         "database and exposes a single process method. That method receives the "
         "amount, the match result, and the liveness verdict, and it returns a rich "
         "result object. Internally it evaluates the gates in order and, at the first "
         "failure, calls a private rejection helper that logs the attempt with the "
         "appropriate status and returns a result marked as not approved. Only if "
         "every gate passes does it debit the wallet, log an approved transaction, "
         "and return a result marked approved with the new balance and the receipt "
         "identifier. Because both the approval and the rejection paths log to the "
         "ledger through the same database, the audit trail is complete by "
         "construction rather than as an afterthought. The statuses are defined as an "
         "enumeration so that the interface and the ledger use a single, consistent "
         "vocabulary for outcomes.")
    code_block(doc,
        "if not is_live:            return reject(SPOOF_DETECTED, ...)\n"
        "if not match.matched:      return reject(USER_UNRECOGNIZED, ...)\n"
        "if amount <= 0:            return reject(INVALID_AMOUNT, ...)\n"
        "if amount > CAP:           return reject(LIMIT_EXCEEDED, ...)\n"
        "if amount > balance:       return reject(INSUFFICIENT_FUNDS, ...)\n"
        "new_balance = db.adjust_balance(user_id, -amount)   # APPROVED")

    subheading(doc, "5.25 Authentication Module Detail")
    body(doc,
         "The authentication module is small by design and concentrates all "
         "credential handling in one place. The administrator check reads the "
         "expected username and password from environment variables, falling back to "
         "defaults, and compares the supplied values using a constant-time comparison "
         "so that the time taken to reject a wrong credential does not leak how much "
         "of it was correct. The user check simply forwards the supplied name and PIN "
         "to the database\u2019s salted-hash verification. Keeping these two checks behind "
         "one module means the interface has a single, auditable entry point for "
         "authentication and no credential logic is scattered through the user "
         "interface code.")

    subheading(doc, "5.26 Paths, Model Assets, and First-Run Behaviour")
    body(doc,
         "The configuration module also centralizes the filesystem layout. It "
         "computes the project base directory, the data directory, the database "
         "path, and the models directory relative to the source so that the "
         "application runs correctly regardless of the working directory from which "
         "it is launched. The data and model directories are created at import time "
         "if they do not exist. The hand landmarker model asset is expected under "
         "the models directory and is fetched once during setup; the detector raises "
         "a clear error if it is absent. This explicit handling of paths and assets "
         "is what allows a fresh checkout to run with only the documented setup steps "
         "and no hidden assumptions about the environment.")


def chapter6(doc):
    heading(doc, "6. Major Findings / Outcomes / Output / Results")

    subheading(doc, "6.1 Delivered System")
    body(doc,
         "The project delivers a working, self-contained palm payment prototype. The "
         "complete pipeline \u2014 detection, liveness, embedding, matching, and gated "
         "payment \u2014 runs on an ordinary CPU with a standard webcam and persists all "
         "state in a single SQLite file. Every major function described in the "
         "objectives is operational through the Streamlit interface: a palm can be "
         "enrolled, a user can log in with a PIN, a payment can be authorized by "
         "palm scan, a wallet can be topped up, and an administrator can manage users "
         "and audit the full transaction ledger. The remainder of this chapter "
         "reports the concrete outputs of each function, the investigation and "
         "resolution of the main technical problem encountered during development, "
         "the results of functional testing, and an honest assessment of the "
         "system\u2019s limitations.")

    subheading(doc, "6.2 Enrollment Outcome")
    body(doc,
         "Enrollment produces a single robust template per user. The operator "
         "captures five palm shots; each shot is run through detection and the "
         "single-frame liveness check before it is accepted, and the five accepted "
         "embeddings are averaged and re-normalized into one 128-dimensional "
         "template. A new enrollee is seeded with a \u20b95,000 virtual wallet so that "
         "payments can be demonstrated immediately. The system refuses duplicate "
         "names and requires a four-to-six digit numeric PIN, which is stored only "
         "as a salted hash. The on-screen progress indicator and per-sample liveness "
         "feedback make it clear to the operator when enough good samples have been "
         "captured.")
    caption(doc, "Figure 6.1 \u2014 Enrollment screen (Streamlit UI)")

    subheading(doc, "6.3 Payment Outcome")
    body(doc,
         "At payment time the interface presents a transparent breakdown rather than "
         "a bare accept or reject. It shows the detected palm with the hand skeleton "
         "drawn, the liveness verdict together with each individual signal value "
         "(texture entropy, sharpness, and saturation) and how many of the three "
         "passed, and the best match confidence against the required threshold. When "
         "a transaction is approved the user sees the updated wallet balance and a "
         "receipt that records the receipt number, the payer, the amount, the "
         "confidence, the status, and the resulting balance. When it is rejected the "
         "interface reports the specific reason returned by the payment engine.")
    caption(doc, "Figure 6.2 \u2014 Payment authorization result with liveness and match panel")
    body(doc,
         "A representative approved result observed during testing showed liveness "
         "passing on all three signals \u2014 for example a texture entropy of 3.71 "
         "against a minimum of 2.2, a sharpness of 914.6 against a minimum of 15.0, "
         "and a saturation of 90.2 inside the plausible band \u2014 with the match "
         "confidence comfortably above the acceptance threshold. The same transparent "
         "panel is what made it possible to diagnose the matching problem described "
         "in Section 6.5, because the genuine match confidence was visible on screen.")

    subheading(doc, "6.4 Administration and Audit Oversight")
    body(doc,
         "Every attempt \u2014 approved, rejected, or a wallet top-up \u2014 is written to the "
         "transaction ledger, so the history view doubles as an audit log. The "
         "administrator view summarizes the total number of attempts, the number "
         "approved, and the approved volume, and lists each transaction with its "
         "timestamp, user, amount, status, confidence, and detail. The administrator "
         "can also list every enrolled user with their wallet balance and enrollment "
         "date and can remove a user, which cascades to delete that user\u2019s template. "
         "This oversight capability is what pairs the convenience of biometric "
         "payment with operational accountability.")
    caption(doc, "Figure 6.3 \u2014 Admin transactions / audit ledger view")

    subheading(doc, "6.5 Key Finding: Diagnosing and Fixing the Matching Problem")
    body(doc,
         "The most significant technical finding of the project concerned the "
         "recognition core. During multi-user testing a clear symptom emerged: a palm "
         "would match reliably immediately after it was enrolled, but once two or "
         "three further users had been enrolled the same palm would be reported as "
         "unrecognized or would match the wrong person. A representative on-screen "
         "reading showed liveness passing on all three signals while the best match "
         "confidence for a genuinely enrolled palm was only 82.11 per cent, below the "
         "acceptance threshold in force at the time.")
    body(doc,
         "Investigation traced the cause to the embedding stage, not to detection or "
         "liveness, both of which were working. The original embedder used a "
         "general-purpose convolutional network pretrained on natural images. Such a "
         "network describes generic image content, not the specific line and ridge "
         "structure that distinguishes one palm from another, so its templates for "
         "different palms were clustered close together. With only one user enrolled "
         "the nearest template is trivially the correct one, so the problem was "
         "invisible; with several users enrolled the clusters overlapped and the "
         "nearest template was frequently the wrong user.")
    body(doc,
         "This was quantified with a controlled measurement that compared genuine "
         "pairs (two captures of the same palm) against impostor pairs (captures of "
         "different palms). The results, summarized in Table 6.3, showed that the "
         "original embedder produced genuine and impostor score ranges that "
         "overlapped: a genuine re-capture could score as low as the high seventies "
         "while a pair of different palms could score close to ninety per cent. When "
         "the two distributions overlap, no single acceptance threshold can separate "
         "them \u2014 raising the threshold rejects real users, and lowering it accepts "
         "impostors \u2014 which is precisely the behaviour that was observed.")
    make_table(doc,
        ["Embedder", "Genuine (same palm)", "Impostor (different palms)", "Separation"],
        [
            ["Original CNN (MobileNetV3 + projection)", "min ~80%, mean ~93%", "max ~89%", "overlap (unusable)"],
            ["Gabor + multi-scale LBP descriptor", "min ~82%, mean ~94%", "max ~65%", "clear gap (~17 pts)"],
        ],
        widths=[Cm(5.0), Cm(3.6), Cm(3.6), Cm(2.6)])
    caption(doc, "Table 6.3 \u2014 Genuine vs impostor separation, before and after the embedder change")
    body(doc,
         "The fix was to replace the generic network with the palmprint-specific "
         "Gabor and Local Binary Pattern descriptor described in Chapter 5. With the "
         "new descriptor, genuine re-captures of the same palm continued to score "
         "high (a mean around ninety-four per cent) while different palms fell to a "
         "maximum in the mid-sixties, opening a clear separation gap of roughly "
         "seventeen points. The acceptance threshold was then re-calibrated from 0.90 "
         "to 0.80 to sit squarely inside that gap. After the change, an enrolled palm "
         "matched itself dependably and different palms no longer collided, which "
         "resolved the reported symptom. This finding is a concrete illustration of "
         "a general biometric principle: the quality of a recognition system is "
         "determined less by any single accept decision than by how well its genuine "
         "and impostor score distributions are separated.")

    subheading(doc, "6.6 Functional Test Results")
    body(doc,
         "The system was validated against the scenarios in Table 6.4, which "
         "exercise every gate of the payment engine in order. Each scenario produced "
         "the expected status, confirming that the ordered decision chain behaves as "
         "designed and that a failing gate is reported specifically rather than "
         "generically.")
    make_table(doc,
        ["#", "Scenario", "Expected result"],
        [
            ["1", "Enrolled user, live palm, amount \u20b9500, sufficient balance", "APPROVED, wallet debited"],
            ["2", "Printed photo of a palm presented", "SPOOF_DETECTED"],
            ["3", "On-screen replay of a palm", "SPOOF_DETECTED"],
            ["4", "Live palm of an unenrolled person", "USER_UNRECOGNIZED"],
            ["5", "Enrolled user, amount \u20b92,500 (over cap)", "LIMIT_EXCEEDED"],
            ["6", "Enrolled user, amount greater than balance", "INSUFFICIENT_FUNDS"],
            ["7", "Enrolled user, amount set to 0", "INVALID_AMOUNT"],
            ["8", "No palm present in the frame", "No palm detected, retry prompt"],
        ],
        widths=[Cm(1.0), Cm(8.6), Cm(5.6)])
    caption(doc, "Table 6.4 \u2014 Functional test scenarios and outcomes")
    body(doc,
         "Beyond the interactive scenarios, an automated smoke test exercises the "
         "pipeline end to end without a camera or the user interface. It confirms "
         "that embeddings are the correct dimensionality and are L2-normalized, that "
         "the embedder is deterministic (the same region produces the same template "
         "on repeated calls), that a user can be enrolled and then self-matched, that "
         "the payment engine approves a valid transaction and rejects over-cap, "
         "spoofed, and unrecognized ones, that the wallet balance is unchanged after "
         "rejected attempts, and that per-user transaction scoping does not leak "
         "other users\u2019 records. The smoke test passes in full against the current "
         "implementation, which gives confidence that refactoring has not broken the "
         "core behaviour.")

    subheading(doc, "6.7 Liveness Behaviour")
    body(doc,
         "The anti-spoofing behaviour was examined by presenting genuine palms and "
         "representative two-dimensional spoofs. Table 6.5 summarizes how each signal "
         "responds. The majority rule \u2014 two of three signals must pass \u2014 keeps the "
         "check robust to ordinary lighting variation while still rejecting obvious "
         "flat spoofs, because a print or screen typically fails at least one of the "
         "texture, sharpness, or colour tests.")
    make_table(doc,
        ["Presentation", "Texture entropy", "Sharpness", "Saturation", "Verdict"],
        [
            ["Live palm, good light", "High (pass)", "Pass", "In band", "LIVE"],
            ["Grayscale printout", "Low (fail)", "Varies", "Near zero (fail)", "SPOOF"],
            ["Phone-screen replay", "Low/med (fail)", "Moire (fail)", "Over-saturated", "SPOOF"],
            ["Blurry capture", "Varies", "Fail", "Varies", "Often SPOOF"],
        ],
        widths=[Cm(3.4), Cm(3.0), Cm(2.4), Cm(2.8), Cm(2.2)])
    caption(doc, "Table 6.5 \u2014 Liveness anti-spoofing signal behaviour")
    body(doc,
         "The transparent reporting of each signal value proved valuable in "
         "practice. Because the interface shows the measured entropy, sharpness, and "
         "saturation next to their thresholds, it is immediately clear why a "
         "particular presentation was accepted or rejected, which makes the liveness "
         "stage easy to tune and to explain.")

    subheading(doc, "6.8 Database Reset Finding")
    body(doc,
         "A secondary operational finding arose when the stored templates had to be "
         "cleared after the embedder change, because templates created by the old "
         "embedder are meaningless to the new one and every user has to re-enroll. "
         "Clearing the database file while the application still held a cached "
         "database object produced a missing-table error on the next action, because "
         "a fresh empty file had been created without its schema. This led to two "
         "robustness improvements: the schema initialization now commits explicitly, "
         "and an ensure_schema recovery step rebuilds any missing tables when the "
         "application starts, so a reset of enrollments no longer leaves the system "
         "in a broken state. The finding is a reminder that cached resources and "
         "external files must be kept consistent.")

    subheading(doc, "6.9 Observations and Limitations")
    body(doc,
         "The system meets its objectives as an academic prototype, but several "
         "limitations are stated honestly so that the results are not overclaimed.")
    bullet(doc, "The recognition core is a strong classical descriptor, not a "
           "trained palmprint network. It separates genuine from impostor well "
           "enough for a small enrollment, but a network fine-tuned with a "
           "metric-learning objective on a palmprint dataset would support a higher "
           "threshold and larger populations with lower error rates.")
    bullet(doc, "Single-frame liveness defends against simple two-dimensional print "
           "and screen attacks but not against sophisticated three-dimensional or "
           "high-fidelity replay attacks, which require hardware such as "
           "near-infrared or vein imaging.")
    bullet(doc, "Matching is a linear scan, which is fast at prototype scale but "
           "would need an approximate nearest-neighbour index for large populations.")
    bullet(doc, "Lighting still influences the region despite CLAHE normalization; "
           "very poor or very uneven lighting degrades both liveness and match "
           "confidence, so consistent presentation at enrollment and payment matters.")
    bullet(doc, "The payment engine is fully simulated and moves no real money, and "
           "the security measures, while sensible, fall short of what a production "
           "payment system and its regulatory environment would require.")
    body(doc,
         "None of these limitations undermines the central result: a complete, "
         "honest, CPU-only palm payment pipeline that captures, verifies liveness, "
         "recognizes, and settles a transaction, and whose main recognition weakness "
         "was identified, measured, and resolved during the project.")

    subheading(doc, "6.10 Per-Stage Output Analysis")
    body(doc,
         "Examining the output of each stage individually clarifies what the system "
         "produces and where its confidence comes from. The detection stage outputs "
         "twenty-one landmarks and a square region; in practice an open palm filling "
         "the frame is detected reliably across a range of hand orientations because "
         "the detector is configured with low confidence thresholds. The "
         "normalization stage outputs a 224\u00d7224 region whose local contrast is "
         "equalized; comparing the raw crop with the normalized region shows that "
         "palm lines become more uniform in appearance under changing light, which is "
         "the property that stabilizes the downstream template. The liveness stage "
         "outputs three numeric signals, and in testing a genuine palm in reasonable "
         "light passed all three comfortably, with texture entropy well above its "
         "minimum, sharpness in the hundreds against a minimum of fifteen, and "
         "saturation inside the plausible band.")
    body(doc,
         "The embedding stage outputs a unit-length 128-dimensional vector, and the "
         "matching stage outputs a single confidence percentage. The value of "
         "reporting that percentage, rather than only an accept or reject, is that it "
         "exposes the margin of each decision. A genuine palm now typically clears "
         "the threshold with a visible margin, whereas before the embedder change the "
         "margin was negative for genuine palms once several users were enrolled. The "
         "payment stage outputs a status and, on success, a receipt; the ledger "
         "accumulates these outputs into the history that the user and administrator "
         "views read back.")

    subheading(doc, "6.11 Behaviour as the Number of Enrolled Users Grows")
    body(doc,
         "The reported symptom was fundamentally about scale: correctness depended on "
         "how many users were enrolled. This behaviour is now understood precisely. "
         "With a single enrolled user, any live palm\u2019s nearest template is that one "
         "user, so even a poorly separated embedding appears to work. As users are "
         "added, each query is compared against more templates, and the probability "
         "that some wrong template scores higher than the correct one rises sharply "
         "if the embedding does not separate palms. The original embedder failed this "
         "test between the second and fourth enrolled user, exactly as reported. The "
         "Gabor and Local Binary Pattern descriptor keeps impostor scores far below "
         "genuine scores, so adding users does not erode the margin in the same way, "
         "and correctness no longer depends on the size of the enrollment. This is "
         "the single most important behavioural result of the project.")

    subheading(doc, "6.12 Robustness and Repeatability")
    body(doc,
         "Repeatability was assessed by re-capturing the same palm several times "
         "under slightly different positions and lighting and observing the match "
         "confidence. Because the template is the average of five enrollment samples "
         "and the embedding path is deterministic, genuine confidence stayed above "
         "the acceptance threshold across these re-captures, provided the palm was "
         "presented in the same general manner as at enrollment \u2014 centered, filling "
         "the frame, and reasonably lit. The main source of variation was gross "
         "difference in presentation, such as a very different distance or strong "
         "shadowing, which argues for brief user guidance at the kiosk rather than "
         "for any change to the algorithm. The automated smoke test complements this "
         "by guaranteeing the deterministic core does not drift as the code evolves.")

    subheading(doc, "6.13 Testing Methodology")
    body(doc,
         "Testing combined two complementary approaches. Interactive testing "
         "exercised the full capture-to-settlement path through the user interface "
         "with a real camera, which is the only way to validate detection, lighting "
         "normalization, and liveness on genuine input and realistic spoofs. "
         "Automated testing exercised the backend logic without a camera, which is "
         "fast, repeatable, and able to assert exact numeric properties that are hard "
         "to judge by eye. The two together cover both the perceptual front of the "
         "pipeline and the deterministic logic behind it. The interactive scenarios "
         "were chosen to drive every branch of the payment engine at least once, and "
         "the automated test was written to fail loudly if any core invariant \u2014 "
         "embedding dimensionality, normalization, determinism, self-match, gating, "
         "or per-user scoping \u2014 were violated.")

    subheading(doc, "6.14 Walkthrough of Representative Test Cases")
    body(doc,
         "A few of the scenarios in Table 6.4 are worth describing in detail because "
         "they show how a single input difference changes the outcome through the "
         "ordered gates. In the approved case a genuine enrolled palm is presented "
         "with an amount of five hundred rupees; liveness passes, the match clears "
         "the threshold, the amount is positive and within the cap, and the balance "
         "is sufficient, so the wallet is debited and a receipt is issued. In the "
         "over-cap case the only change is an amount above two thousand rupees; the "
         "liveness and identity gates still pass, but the fourth gate rejects the "
         "transaction with a limit-exceeded status and the wallet is left untouched. "
         "In the spoof case a printed or on-screen palm is presented; the very first "
         "gate rejects it, which is important because it means the system never even "
         "reveals whether the spoofed image would have matched an identity.")
    body(doc,
         "The unrecognized case uses a live palm that was never enrolled; liveness "
         "passes but the best match falls below the threshold, so the second gate "
         "rejects it. The insufficient-funds case uses a genuine enrolled palm and a "
         "valid amount that nonetheless exceeds the wallet balance; the first four "
         "gates pass and the fifth rejects it. Each rejection is written to the "
         "ledger with its specific reason, so the audit trail distinguishes a spoof "
         "from an unrecognized palm from a limit breach, which is exactly the "
         "granularity an operator would need to understand why a payment did not go "
         "through.")

    subheading(doc, "6.15 Score Calibration and Threshold Selection")
    body(doc,
         "Choosing the acceptance threshold is a calibration decision, and the "
         "project made it from measured data rather than by guesswork. The guiding "
         "principle is that the threshold should sit in the gap between the lowest "
         "genuine score and the highest impostor score, so that genuine palms are "
         "accepted and impostors are rejected with margin on both sides. With the "
         "original embedder there was no such gap, which is why no threshold worked. "
         "With the Gabor and Local Binary Pattern descriptor the measured gap was "
         "wide, and a threshold of 0.80 was chosen to sit comfortably inside it while "
         "leaving headroom for the extra variation that real captures introduce "
         "beyond the controlled measurement. Because the threshold lives in the "
         "central configuration module, it can be re-calibrated quickly as more users "
         "enroll and more genuine and impostor scores are observed in practice.")

    subheading(doc, "6.16 Threat and Failure Analysis")
    body(doc,
         "It is useful to state what the system defends against and what it does "
         "not. It defends against the use of a lost or stolen token, because there is "
         "no token to steal; against casual impostor attempts, because a different "
         "palm scores well below the threshold; and against simple two-dimensional "
         "presentation attacks, because the liveness check rejects flat prints and "
         "screens. It does not defend against a determined attacker with a high-"
         "fidelity three-dimensional replica or specialized replay hardware, which "
         "would require sensing beyond a single RGB frame. It also assumes the kiosk "
         "and its software are trusted; a compromised endpoint could bypass the "
         "application logic entirely. On the failure side, the dominant failure mode "
         "before the fix was a false reject or false accept caused by poor embedding "
         "separation; after the fix the dominant residual failure mode is a genuine "
         "palm presented very differently from enrollment, which is a usability issue "
         "addressed by brief guidance rather than an algorithmic flaw. Stating these "
         "boundaries honestly is itself a result of the project.")

    subheading(doc, "6.17 Interpreting the Separation Metric")
    body(doc,
         "The separation between genuine and impostor scores is the single most "
         "informative metric for this system, and it is worth interpreting what the "
         "numbers in Table 6.3 mean in practice. The genuine mean reflects how "
         "strongly the system recognizes the same palm across captures; a high value "
         "means re-captures are consistent. The impostor maximum reflects the "
         "worst-case confusion between two different palms; a low value means even "
         "the most similar-looking pair of different palms is still clearly "
         "distinguished. The gap between the lowest genuine score and the highest "
         "impostor score is the usable operating window: any threshold inside it "
         "accepts all genuine palms and rejects all impostors in the sample. With the "
         "original embedder this window was negative, meaning some genuine scores "
         "were lower than some impostor scores, so there was literally no safe "
         "threshold. With the new descriptor the window is wide and positive, which "
         "is why a single fixed threshold now works. In production this analysis "
         "would be formalized as false-accept and false-reject rates across a large "
         "population, but the principle is identical.")

    subheading(doc, "6.18 User Experience Findings")
    body(doc,
         "Interactive use surfaced several user-experience findings that are "
         "independent of the recognition algorithm. The transparency of the result "
         "panel was consistently helpful: showing the measured liveness signals and "
         "the match confidence let a user understand immediately why a scan "
         "succeeded or failed, which is unusual for a biometric system and valuable "
         "for a demonstration. Capture quality dominated the experience: a palm that "
         "filled the frame in even light behaved predictably, while a palm that was "
         "small in the frame, strongly shadowed, or tilted produced lower confidence. "
         "This argues for simple on-screen guidance \u2014 a target outline and a lighting "
         "hint \u2014 rather than any change to the pipeline. The multi-sample enrollment, "
         "with its per-sample acceptance and progress indicator, made it easy to "
         "build a good template without the user needing to understand what a "
         "template is.")

    subheading(doc, "6.19 Maintainability and Code Quality Outcomes")
    body(doc,
         "A less visible but real outcome is the maintainability of the resulting "
         "code. The strict separation of stages behind small typed interfaces meant "
         "that the most invasive change of the project \u2014 replacing the entire "
         "embedding model \u2014 touched only one module and required no change to the "
         "detector, matcher, database, payment engine, or interface, because the "
         "public shape of the embedder was preserved. The centralized configuration "
         "meant the threshold recalibration was a one-line change. The automated "
         "smoke test meant that both changes could be validated in seconds without a "
         "camera. These properties are the practical pay-off of the architecture "
         "described in Chapter 5, and they are what allowed the project to recover "
         "from a fundamental problem late in development without destabilizing the "
         "rest of the system.")

    subheading(doc, "6.20 Comparison With the Project Objectives")
    body(doc,
         "Measured against the objectives set out at the start, the results are "
         "positive on every count. The system detects palms, verifies liveness, "
         "produces discriminative embeddings, matches at a calibrated threshold, "
         "enforces the full risk-control chain including the per-scan cap, and "
         "exposes role-based access with an auditable ledger. The one objective that "
         "required the most work \u2014 producing an embedding that actually distinguishes "
         "palms \u2014 is now met in a measurable way, where the first implementation only "
         "appeared to meet it. The gap between appearing to work and actually working "
         "is the core lesson carried into the conclusion.")

    subheading(doc, "6.21 Performance and Responsiveness")
    body(doc,
         "Responsiveness was assessed qualitatively during interactive use, since "
         "the goal was an interactive kiosk feel rather than a benchmarked "
         "throughput figure. After the one-time cost of loading the detector and "
         "building the Gabor bank at session start, each payment felt immediate: a "
         "single captured frame flows through detection, normalization, liveness, "
         "embedding, and a linear-scan match quickly enough that the result panel "
         "appears without a perceptible wait at the small enrollment sizes used in "
         "testing. The dominant one-time cost is the model and resource load, which "
         "is why those resources are cached for the session. The per-transaction cost "
         "is dominated by the convolutions in the Gabor stage, which are still modest "
         "on CPU for a single 224\u00d7224 region. Because matching is a linear scan, its "
         "cost grows with the number of enrolled users; at prototype scale this is "
         "negligible, and the future-scope vector index addresses it for large "
         "populations. The important finding is that none of the recognition quality "
         "gains came at the expense of interactivity.")
    make_table(doc,
        ["Pipeline stage", "Cost character", "Scaling behaviour"],
        [
            ["Model/resource load", "One-time per session (cached)", "Constant"],
            ["Palm detection", "Single hand, optimized model", "Constant per frame"],
            ["Lighting normalization", "Per-pixel over the region", "Constant per frame"],
            ["Liveness check", "A few per-pixel passes", "Constant per frame"],
            ["Feature embedding", "Gabor convolutions + LBP + projection", "Constant per frame"],
            ["Matching", "Cosine vs every template", "Linear in enrolled users"],
        ],
        widths=[Cm(4.4), Cm(5.6), Cm(4.6)])
    caption(doc, "Table 6.6 \u2014 Per-stage computational cost and scaling")

    subheading(doc, "6.22 Deployment-Readiness Assessment")
    body(doc,
         "It is useful to state candidly how close the prototype is to something that "
         "could be deployed, so the results are not overstated. The capture, "
         "liveness, recognition, and audit elements are functionally complete for a "
         "demonstration and for small-scale pilot use with cooperative users. What is "
         "not yet present for a real deployment is a trained palmprint model to push "
         "accuracy higher across a large and diverse population, hardware-assisted "
         "liveness to resist determined attacks, encryption and key management for "
         "the stored templates, integration with a genuine funding source behind a "
         "secure backend, and a formal security and privacy review. The gap is "
         "therefore not in the pipeline\u2019s shape, which already mirrors a real "
         "system, but in the hardening of each stage. This is an encouraging "
         "position for an academic prototype: the architecture is sound and the "
         "remaining work is well understood and enumerated in the future scope.")

    subheading(doc, "6.23 Summary of Outcomes")
    body(doc,
         "In summary, the project produced a functioning palm payment gateway that "
         "meets every stated objective, a transparent interface that exposes the "
         "basis of each decision, a transaction ledger that provides a full audit "
         "trail, and \u2014 most significantly \u2014 a measured, corrected recognition core "
         "whose genuine and impostor score distributions are now clearly separated. "
         "The problems that arose during development, the matching collision and the "
         "database reset, were not hidden but diagnosed, quantified, and fixed, and "
         "the fixes were verified by the automated test. The outcome is a prototype "
         "that is honest about what it does and does not do, and that behaves "
         "correctly within its stated scope.")


def chapter7(doc):
    heading(doc, "7. Conclusion and Future Scope")

    subheading(doc, "7.1 Conclusion")
    body(doc,
         "This project set out to build a contactless payment gateway that "
         "authenticates a customer from a live image of their palm, resists simple "
         "presentation attacks, and enforces transaction-level risk controls on "
         "commodity hardware. These objectives were met in a working prototype. The "
         "staged pipeline \u2014 MediaPipe palm detection, CLAHE lighting normalization, "
         "a three-signal liveness check, a palmprint-specific Gabor and Local Binary "
         "Pattern embedding, cosine-similarity matching, and a gated payment engine "
         "\u2014 demonstrates that a usable, privacy-aware palm payment experience can be "
         "assembled entirely from open-source components running on an ordinary CPU "
         "with a standard webcam. The role-based interface and the append-only ledger "
         "show how the convenience of biometric payment can be paired with "
         "operational oversight and a complete audit trail.")
    body(doc,
         "Equally important to the final artifact is what the project demonstrated "
         "about the engineering process. The recognition core did not work correctly "
         "in its first form, and the central contribution of the work was to "
         "diagnose why, to measure the problem objectively in terms of genuine "
         "versus impostor separation, and to replace the generic feature extractor "
         "with a palmprint-specific descriptor that opened a clear separation gap. "
         "That cycle of observing a symptom, forming a hypothesis, measuring it, and "
         "correcting the design is the real substance of the project.")

    subheading(doc, "7.2 Assessment Against the Objectives")
    body(doc,
         "Each objective stated in Chapter 1 can be assessed directly against the "
         "delivered system.")
    bullet(doc, "Detecting an open palm and extracting a clean region: achieved "
           "using the MediaPipe HandLandmarker and landmark-anchored, CLAHE-"
           "normalized cropping.")
    bullet(doc, "Verifying liveness from a single frame: achieved with the three-"
           "signal texture, sharpness, and colour check and a majority-pass rule.")
    bullet(doc, "Producing a compact biometric embedding: achieved with the "
           "deterministic 128-dimensional Gabor and Local Binary Pattern descriptor, "
           "which, unlike the original generic network, separates palms reliably.")
    bullet(doc, "Matching against enrolled templates at a defined confidence: "
           "achieved with cosine similarity and a calibrated 0.80 threshold that "
           "sits in the gap between genuine and impostor scores.")
    bullet(doc, "Enforcing transaction risk controls: achieved with the ordered "
           "payment gate that checks liveness, identity, amount validity, the "
           "\u20b92,000 per-scan cap, and wallet balance.")
    bullet(doc, "Providing role-based access and an auditable ledger: achieved with "
           "the public, user, and administrator roles and the append-only "
           "transaction log.")

    subheading(doc, "7.3 Lessons Learned")
    body(doc,
         "Several lessons emerged that generalize beyond this particular system. The "
         "first is that a biometric system must be evaluated on the separation "
         "between genuine and impostor score distributions, not on whether a single "
         "enrolled sample happens to match; a system that appears to work with one "
         "user can fail completely once several are enrolled. The second is that "
         "borrowing a model trained for one task does not guarantee useful features "
         "for another: a network trained to recognize natural-image categories does "
         "not necessarily distinguish palmprints, and a well-chosen classical "
         "descriptor can outperform it for a specific texture problem. The third is "
         "that cached resources and external state must be kept consistent, as the "
         "database-reset issue showed, and that defensive recovery such as automatic "
         "schema repair makes a system far more pleasant to operate. The fourth is "
         "that transparency pays for itself: because the interface displayed every "
         "liveness signal and the match confidence, the recognition problem was "
         "diagnosable from what was already on screen.")

    subheading(doc, "7.4 Future Scope")
    body(doc,
         "The prototype provides a clear foundation for a series of enhancements, "
         "ordered roughly from the highest impact on recognition quality to the "
         "broader production concerns.")
    numbered(doc, "Train a palmprint-specific embedding network with a metric-"
             "learning objective such as ArcFace or a triplet loss on a dedicated "
             "palmprint dataset, which would widen the genuine-impostor gap further, "
             "support a higher acceptance threshold, and scale to large populations "
             "with low false-accept and false-reject rates.")
    numbered(doc, "Add hardware-assisted liveness using near-infrared or palm-vein "
             "imaging to defeat high-fidelity three-dimensional and replay attacks "
             "that a single RGB frame cannot catch.")
    numbered(doc, "Replace the linear-scan matcher with an approximate nearest-"
             "neighbour vector index such as FAISS or Qdrant so that matching time "
             "stays low as the number of enrolled users grows.")
    numbered(doc, "Integrate with a real payment network or wallet provider behind a "
             "secure backend, replacing the simulated engine while keeping the same "
             "ordered risk-control chain and audit ledger.")
    numbered(doc, "Encrypt biometric templates at rest and manage keys through a "
             "secure element or a dedicated key-management service, so that a "
             "database compromise does not expose usable templates.")
    numbered(doc, "Add continuous, multi-frame liveness and optional challenge-"
             "response gestures for higher-value transactions, raising the bar for "
             "presentation attacks.")
    numbered(doc, "Conduct a formal security review and a larger-scale accuracy "
             "evaluation reporting standard metrics such as the false-accept rate, "
             "false-reject rate, and the receiver operating characteristic curve, "
             "before the system is considered for any real-money use.")

    subheading(doc, "7.5 Potential Applications")
    body(doc,
         "Although built as a prototype, the design points to several realistic "
         "applications once the production hardening of the future scope is in "
         "place. A natural fit is high-footfall, low-value retail such as campus "
         "cafeterias, canteens, and convenience counters, where the per-scan cap "
         "matches typical transaction sizes and the contactless gesture speeds up "
         "queues. Transit and access control is another fit, where a palm could both "
         "authorize a fare and open a gate without a card. Loyalty and membership "
         "systems could use the same enrollment and matching core without the payment "
         "gate. In each case the same architecture applies \u2014 capture, liveness, "
         "embed, match, and a gated action \u2014 with only the final action and the risk "
         "controls changing. The clean separation between the biometric pipeline and "
         "the payment logic is what makes the core reusable across these settings.")

    subheading(doc, "7.6 Ethical and Privacy Considerations")
    body(doc,
         "Any biometric system raises ethical and privacy questions that an honest "
         "report must acknowledge. A palm template is personal data, and even though "
         "the template in this prototype is a derived descriptor rather than a raw "
         "image, it must be protected: encryption at rest, strict access control, "
         "and a clear retention and deletion policy are prerequisites for any real "
         "use. Enrollment should be consensual and informed, users should be able to "
         "remove their biometric data, and the system should collect no more than it "
         "needs. The prototype already supports deletion of a user and their "
         "template, and it stores a derived descriptor rather than the palm image, "
         "which are small steps in the right direction, but a production deployment "
         "would need a formal privacy assessment and compliance with the applicable "
         "data-protection regulations. These considerations are not optional "
         "extras; they are part of building biometric technology responsibly.")

    subheading(doc, "7.7 Reflection")
    body(doc,
         "The most valuable part of the project was not the first working version "
         "but the correction that followed it. A system that appeared to function "
         "with one enrolled user turned out to be fundamentally limited, and only "
         "deliberate measurement revealed why. Replacing a fashionable but "
         "ill-suited component with a simpler, purpose-built one improved the result "
         "markedly, which is a lesson that generalizes well beyond biometrics. The "
         "experience reinforced the habit of validating a system against the "
         "conditions it will actually meet \u2014 here, many enrolled users rather than "
         "one \u2014 and of preferring transparent, measurable behaviour over opaque "
         "components, because transparency is what made the problem solvable.")

    subheading(doc, "7.8 Closing Remark")
    body(doc,
         "The gateway is an academic prototype in which no real money is moved, but "
         "it provides a complete and honest reference implementation of the "
         "capture-to-settlement path for palm-based payments, together with a "
         "documented account of the one significant problem it encountered and how "
         "that problem was measured and solved. It stands both as a demonstration of "
         "contactless biometric payment on accessible hardware and as a clear roadmap "
         "for the work required to harden such a system toward production. The "
         "combination of a working pipeline, a transparent interface, an auditable "
         "ledger, and a corrected, measurable recognition core is a sound foundation "
         "on which the production enhancements identified in this chapter can be "
         "built.")


def references(doc):
    heading(doc, "References")
    refs = [
        "F. Zhang, V. Bazarevsky, A. Vakunov, et al., \u201cMediaPipe Hands: On-device "
        "Real-time Hand Tracking,\u201d arXiv:2006.10214, 2020.",
        "Google, \u201cMediaPipe Hand Landmarker \u2014 Tasks Vision Documentation,\u201d "
        "https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker.",
        "A. Howard, M. Sandler, G. Chu, et al., \u201cSearching for MobileNetV3,\u201d "
        "Proc. IEEE/CVF ICCV, 2019, pp. 1314\u20131324.",
        "T. Ojala, M. Pietik\u00e4inen, and T. M\u00e4enp\u00e4\u00e4, \u201cMultiresolution Gray-Scale "
        "and Rotation Invariant Texture Classification with Local Binary Patterns,\u201d "
        "IEEE Trans. PAMI, vol. 24, no. 7, pp. 971\u2013987, 2002.",
        "J. Deng, J. Guo, N. Xue, and S. Zafeiriou, \u201cArcFace: Additive Angular "
        "Margin Loss for Deep Face Recognition,\u201d Proc. IEEE/CVF CVPR, 2019.",
        "A. Paszke, S. Gross, F. Massa, et al., \u201cPyTorch: An Imperative Style, "
        "High-Performance Deep Learning Library,\u201d Proc. NeurIPS, 2019.",
        "G. Bradski, \u201cThe OpenCV Library,\u201d Dr. Dobb\u2019s Journal of Software Tools, 2000.",
        "S. van der Walt, J. L. Sch\u00f6nberger, et al., \u201cscikit-image: Image "
        "processing in Python,\u201d PeerJ, vol. 2, e453, 2014.",
        "Streamlit Inc., \u201cStreamlit Documentation,\u201d https://docs.streamlit.io.",
        "SQLite Consortium, \u201cSQLite Documentation,\u201d https://www.sqlite.org/docs.html.",
    ]
    for i, r in enumerate(refs, 1):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.line_spacing = 1.5
        pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
        pf.space_after = Pt(6)
        pf.left_indent = Cm(0.8)
        pf.first_line_indent = Cm(-0.8)
        run = p.add_run(f"[{i}] {r}")
        _set_run(run, size=12)


def appendices(doc):
    heading(doc, "Appendices")

    subheading(doc, "Appendix A \u2014 Setup and Run Instructions")
    code_block(doc,
        "python -m venv .venv\n"
        "source .venv/bin/activate      # Windows: .venv\\Scripts\\activate\n"
        "pip install -r requirements.txt\n"
        "# download the hand landmarker model into models/hand_landmarker.task\n"
        "streamlit run app.py")

    subheading(doc, "Appendix B \u2014 Configuration Reference (config.py)")
    body(doc,
         "All thresholds listed in Table 4.2 live in config.py and can be adjusted "
         "without changing any pipeline code. Paths for the data directory, SQLite "
         "database, and the hand landmarker model are also defined there, and the "
         "data and model directories are created automatically at import time.")

    subheading(doc, "Appendix C \u2014 Payment Status Codes")
    make_table(doc,
        ["Status", "Meaning"],
        [
            ["APPROVED", "All gates passed; wallet debited and receipt logged"],
            ["SPOOF_DETECTED", "Liveness check failed (likely print/screen attack)"],
            ["USER_UNRECOGNIZED", "No enrolled palm met the match threshold"],
            ["INVALID_AMOUNT", "Requested amount was zero or negative"],
            ["LIMIT_EXCEEDED", "Amount exceeded the \u20b92,000 per-scan cap"],
            ["INSUFFICIENT_FUNDS", "Wallet balance could not cover the amount"],
            ["TOPUP", "Wallet top-up ledger entry (not a payment)"],
        ],
        widths=[Cm(4.6), Cm(10.2)])

    subheading(doc, "Appendix D \u2014 Disclaimer")
    body(doc,
         "This is an academic prototype. The payment engine is fully simulated and "
         "no real money is involved. Palmprint biometrics in production require "
         "liveness hardware (for example near-infrared / vein imaging) and formal "
         "security review before deployment.")


if __name__ == "__main__":
    build()
