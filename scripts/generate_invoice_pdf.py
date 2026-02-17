"""
Generate a realistic aviation MRO invoice PDF for warranty claim testing.
Uses ReportLab to create a professional-looking maintenance invoice.
"""

import os
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, black, white
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT


# --- Color Palette ---
NAVY = HexColor("#1a2744")
DARK_BLUE = HexColor("#2c3e6b")
ACCENT_BLUE = HexColor("#3a7bd5")
LIGHT_GRAY = HexColor("#f4f4f6")
MEDIUM_GRAY = HexColor("#e0e0e0")
DARK_GRAY = HexColor("#333333")
SECTION_BG = HexColor("#eaf0fb")


def build_styles():
    """Create custom paragraph styles for the invoice."""
    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="CompanyName",
        fontName="Helvetica-Bold",
        fontSize=18,
        textColor=white,
        alignment=TA_CENTER,
        spaceAfter=2,
    ))
    styles.add(ParagraphStyle(
        name="CompanyAddress",
        fontName="Helvetica",
        fontSize=9,
        textColor=HexColor("#c0cce0"),
        alignment=TA_CENTER,
        spaceAfter=1,
    ))
    styles.add(ParagraphStyle(
        name="InvoiceTitle",
        fontName="Helvetica-Bold",
        fontSize=14,
        textColor=NAVY,
        alignment=TA_CENTER,
        spaceBefore=6,
        spaceAfter=10,
    ))
    styles.add(ParagraphStyle(
        name="SectionHeader",
        fontName="Helvetica-Bold",
        fontSize=10,
        textColor=white,
        leftIndent=6,
        spaceBefore=10,
        spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        name="FieldLabel",
        fontName="Helvetica-Bold",
        fontSize=8,
        textColor=DARK_GRAY,
    ))
    styles.add(ParagraphStyle(
        name="FieldValue",
        fontName="Helvetica",
        fontSize=8,
        textColor=black,
    ))
    styles.add(ParagraphStyle(
        name="SmallText",
        fontName="Helvetica",
        fontSize=7.5,
        textColor=DARK_GRAY,
        leading=10,
    ))
    styles.add(ParagraphStyle(
        name="TotalLabel",
        fontName="Helvetica-Bold",
        fontSize=9,
        textColor=NAVY,
        alignment=TA_RIGHT,
    ))
    styles.add(ParagraphStyle(
        name="GrandTotal",
        fontName="Helvetica-Bold",
        fontSize=11,
        textColor=NAVY,
        alignment=TA_RIGHT,
    ))
    styles.add(ParagraphStyle(
        name="WarrantyNote",
        fontName="Helvetica",
        fontSize=8,
        textColor=HexColor("#2d6b2d"),
        leading=11,
    ))
    return styles


def section_header_table(title):
    """Create a colored section header bar."""
    t = Table([[Paragraph(title, ParagraphStyle(
        name="_sh", fontName="Helvetica-Bold", fontSize=9,
        textColor=white, leftIndent=4
    ))]], colWidths=[7.3 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    return t


def field_pair(label, value, styles):
    """Return a two-cell list [label, value] for info tables."""
    return [
        Paragraph(f"<b>{label}:</b>", styles["FieldLabel"]),
        Paragraph(str(value), styles["FieldValue"]),
    ]


def build_invoice(output_path):
    """Generate the full invoice PDF."""
    styles = build_styles()

    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
    )

    elements = []

    # ── HEADER ──────────────────────────────────────────────
    header_data = [[
        Paragraph("SKYLINE AVIATION MRO", styles["CompanyName"]),
    ], [
        Paragraph("123 Airport Road, Hangar 5 | Phoenix, AZ 85034 | (602) 555-0123", styles["CompanyAddress"]),
    ]]
    header_table = Table(header_data, colWidths=[7.3 * inch])
    header_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("TOPPADDING", (0, 0), (0, 0), 14),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 10),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 8))

    # ── INVOICE TITLE & METADATA ────────────────────────────
    elements.append(Paragraph("MAINTENANCE INVOICE", styles["InvoiceTitle"]))

    meta_data = [
        [Paragraph("<b>Invoice Number:</b>", styles["FieldLabel"]),
         Paragraph("INV-2026-001234", styles["FieldValue"]),
         Paragraph("<b>Date:</b>", styles["FieldLabel"]),
         Paragraph("February 10, 2026", styles["FieldValue"])],
        [Paragraph("<b>Work Order:</b>", styles["FieldLabel"]),
         Paragraph("WO-2026-0456", styles["FieldValue"]),
         Paragraph("", styles["FieldLabel"]),
         Paragraph("", styles["FieldValue"])],
    ]
    meta_table = Table(meta_data, colWidths=[1.2 * inch, 2.2 * inch, 0.8 * inch, 2.2 * inch])
    meta_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_GRAY),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(meta_table)
    elements.append(Spacer(1, 6))

    # ── CUSTOMER INFORMATION ────────────────────────────────
    elements.append(section_header_table("CUSTOMER INFORMATION"))
    cust_data = [
        field_pair("Company", "Regional Air Services LLC", styles),
        field_pair("Contact", "John Martinez, Maintenance Manager", styles),
        field_pair("Address", "789 Aviation Blvd, Denver, CO 80202", styles),
        field_pair("Phone", "(303) 555-7890", styles),
        field_pair("Email", "j.martinez@regionalair.com", styles),
    ]
    cust_table = Table(cust_data, colWidths=[1.2 * inch, 5.5 * inch])
    cust_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), SECTION_BG),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    elements.append(cust_table)
    elements.append(Spacer(1, 4))

    # ── AIRCRAFT INFORMATION ────────────────────────────────
    elements.append(section_header_table("AIRCRAFT INFORMATION"))
    ac_data = [
        [Paragraph("<b>Registration:</b>", styles["FieldLabel"]),
         Paragraph("N12345", styles["FieldValue"]),
         Paragraph("<b>Type:</b>", styles["FieldLabel"]),
         Paragraph("PC-12/47E", styles["FieldValue"])],
        [Paragraph("<b>MSN:</b>", styles["FieldLabel"]),
         Paragraph("1845", styles["FieldValue"]),
         Paragraph("<b>Total Time:</b>", styles["FieldLabel"]),
         Paragraph("3,456.2 hours", styles["FieldValue"])],
        [Paragraph("<b>Total Cycles:</b>", styles["FieldLabel"]),
         Paragraph("2,103", styles["FieldValue"]),
         Paragraph("", styles["FieldLabel"]),
         Paragraph("", styles["FieldValue"])],
    ]
    ac_table = Table(ac_data, colWidths=[1.2 * inch, 2.2 * inch, 1.0 * inch, 2.2 * inch])
    ac_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), SECTION_BG),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    elements.append(ac_table)
    elements.append(Spacer(1, 4))

    # ── REMOVED PARTS (UNDER WARRANTY) ──────────────────────
    elements.append(section_header_table("REMOVED PARTS (UNDER WARRANTY)"))

    removed_parts = [
        {
            "part_number": "4077690-901",
            "description": "Digital Flight Control Computer",
            "serial_number": "DFCC-45678",
            "installation_date": "08/15/2024",
            "removal_date": "02/08/2026",
            "tsi": "487.5 hours",
            "csi": "234",
            "reason": "Intermittent autopilot disconnect warnings during climb phase. Fault code 0x4523.",
            "position": "Avionics Bay, Rack 2, Slot 3",
        },
        {
            "part_number": "822-1304-002",
            "description": "Attitude Heading Reference System (AHRS)",
            "serial_number": "AHRS-98234",
            "installation_date": "11/22/2024",
            "removal_date": "02/08/2026",
            "tsi": "198.3 hours",
            "csi": "87",
            "reason": "Erratic heading indications. Ground test showed alignment drift >5\u00b0 during taxi.",
            "position": "Avionics Bay, Rack 1, Slot 2",
        },
    ]

    for idx, part in enumerate(removed_parts, 1):
        part_rows = [
            [Paragraph(f"<b>Part {idx}</b>", styles["FieldLabel"]), Paragraph("", styles["FieldValue"]),
             Paragraph("", styles["FieldLabel"]), Paragraph("", styles["FieldValue"])],
            [Paragraph("<b>Part Number:</b>", styles["FieldLabel"]),
             Paragraph(part["part_number"], styles["FieldValue"]),
             Paragraph("<b>Serial Number:</b>", styles["FieldLabel"]),
             Paragraph(part["serial_number"], styles["FieldValue"])],
            [Paragraph("<b>Description:</b>", styles["FieldLabel"]),
             Paragraph(part["description"], styles["FieldValue"]),
             Paragraph("<b>Position:</b>", styles["FieldLabel"]),
             Paragraph(part["position"], styles["FieldValue"])],
            [Paragraph("<b>Installation Date:</b>", styles["FieldLabel"]),
             Paragraph(part["installation_date"], styles["FieldValue"]),
             Paragraph("<b>Removal Date:</b>", styles["FieldLabel"]),
             Paragraph(part["removal_date"], styles["FieldValue"])],
            [Paragraph("<b>Time Since Install:</b>", styles["FieldLabel"]),
             Paragraph(part["tsi"], styles["FieldValue"]),
             Paragraph("<b>Cycles Since Install:</b>", styles["FieldLabel"]),
             Paragraph(part["csi"], styles["FieldValue"])],
            [Paragraph("<b>Reason for Removal:</b>", styles["FieldLabel"]),
             Paragraph(part["reason"], styles["SmallText"]),
             Paragraph("", styles["FieldLabel"]),
             Paragraph("", styles["FieldValue"])],
        ]
        pt = Table(part_rows, colWidths=[1.3 * inch, 2.1 * inch, 1.3 * inch, 2.0 * inch])
        pt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), SECTION_BG),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("SPAN", (1, 5), (3, 5)),  # reason spans across
            ("LINEBELOW", (0, -1), (-1, -1), 0.5, MEDIUM_GRAY),
        ]))
        elements.append(pt)
        elements.append(Spacer(1, 2))

    elements.append(Spacer(1, 4))

    # ── INSTALLED REPLACEMENT PARTS ─────────────────────────
    elements.append(section_header_table("INSTALLED REPLACEMENT PARTS"))
    repl_header = [
        Paragraph("<b>Part Number</b>", styles["FieldLabel"]),
        Paragraph("<b>Description</b>", styles["FieldLabel"]),
        Paragraph("<b>Serial Number</b>", styles["FieldLabel"]),
        Paragraph("<b>Install Date</b>", styles["FieldLabel"]),
        Paragraph("<b>Source / Vendor PO</b>", styles["FieldLabel"]),
    ]
    repl_rows = [repl_header,
        [Paragraph("4077690-901", styles["FieldValue"]),
         Paragraph("Digital Flight Control Computer", styles["SmallText"]),
         Paragraph("DFCC-56789", styles["FieldValue"]),
         Paragraph("02/09/2026", styles["FieldValue"]),
         Paragraph("Exchange - Collins Aerospace\nPO-COL-2026-0234", styles["SmallText"])],
        [Paragraph("822-1304-002", styles["FieldValue"]),
         Paragraph("Attitude Heading Reference System (AHRS)", styles["SmallText"]),
         Paragraph("AHRS-10923", styles["FieldValue"]),
         Paragraph("02/09/2026", styles["FieldValue"]),
         Paragraph("Exchange - Collins Aerospace\nPO-COL-2026-0235", styles["SmallText"])],
    ]
    repl_table = Table(repl_rows, colWidths=[1.1 * inch, 1.8 * inch, 1.0 * inch, 0.9 * inch, 1.9 * inch])
    repl_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), DARK_BLUE),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("BACKGROUND", (0, 1), (-1, -1), SECTION_BG),
        ("GRID", (0, 0), (-1, -1), 0.5, MEDIUM_GRAY),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    elements.append(repl_table)
    elements.append(Spacer(1, 4))

    # ── LABOR PERFORMED ─────────────────────────────────────
    elements.append(section_header_table("LABOR PERFORMED"))
    labor_header = [
        Paragraph("<b>Description</b>", styles["FieldLabel"]),
        Paragraph("<b>Technician</b>", styles["FieldLabel"]),
        Paragraph("<b>Date</b>", styles["FieldLabel"]),
        Paragraph("<b>Hours</b>", styles["FieldLabel"]),
        Paragraph("<b>Rate</b>", styles["FieldLabel"]),
        Paragraph("<b>Total</b>", styles["FieldLabel"]),
    ]
    labor_rows = [labor_header,
        [Paragraph("Remove and Replace Digital Flight Control Computer", styles["SmallText"]),
         Paragraph("Mark Thompson\nA&P #2456789", styles["SmallText"]),
         Paragraph("02/08/2026 -\n02/09/2026", styles["SmallText"]),
         Paragraph("4.5", styles["FieldValue"]),
         Paragraph("$125.00/hr", styles["FieldValue"]),
         Paragraph("$562.50", styles["FieldValue"])],
        [Paragraph("Remove and Replace AHRS", styles["SmallText"]),
         Paragraph("Sarah Chen\nA&P #3567890", styles["SmallText"]),
         Paragraph("02/08/2026 -\n02/09/2026", styles["SmallText"]),
         Paragraph("2.5", styles["FieldValue"]),
         Paragraph("$125.00/hr", styles["FieldValue"]),
         Paragraph("$312.50", styles["FieldValue"])],
        [Paragraph("System functional test and ground run", styles["SmallText"]),
         Paragraph("Mark Thompson\nA&P #2456789", styles["SmallText"]),
         Paragraph("02/09/2026", styles["SmallText"]),
         Paragraph("1.5", styles["FieldValue"]),
         Paragraph("$125.00/hr", styles["FieldValue"]),
         Paragraph("$187.50", styles["FieldValue"])],
    ]
    labor_table = Table(labor_rows, colWidths=[2.0 * inch, 1.2 * inch, 0.9 * inch, 0.6 * inch, 0.9 * inch, 0.8 * inch])
    labor_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), DARK_BLUE),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("BACKGROUND", (0, 1), (-1, -1), SECTION_BG),
        ("GRID", (0, 0), (-1, -1), 0.5, MEDIUM_GRAY),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (3, 1), (-1, -1), "RIGHT"),
    ]))
    elements.append(labor_table)
    elements.append(Spacer(1, 4))

    # ── MATERIALS & SUPPLIES ────────────────────────────────
    elements.append(section_header_table("MATERIALS & SUPPLIES"))
    mat_header = [
        Paragraph("<b>Description</b>", styles["FieldLabel"]),
        Paragraph("<b>Quantity</b>", styles["FieldLabel"]),
        Paragraph("<b>Unit Cost</b>", styles["FieldLabel"]),
        Paragraph("<b>Total</b>", styles["FieldLabel"]),
    ]
    mat_rows = [mat_header,
        [Paragraph('Safety wire (0.032")', styles["FieldValue"]),
         Paragraph("1 spool", styles["FieldValue"]),
         Paragraph("$12.50", styles["FieldValue"]),
         Paragraph("$12.50", styles["FieldValue"])],
        [Paragraph("Cannon plug backshells (size 16)", styles["FieldValue"]),
         Paragraph("4 units", styles["FieldValue"]),
         Paragraph("$8.75", styles["FieldValue"]),
         Paragraph("$35.00", styles["FieldValue"])],
        [Paragraph("Torque seal", styles["FieldValue"]),
         Paragraph("1 bottle", styles["FieldValue"]),
         Paragraph("$15.00", styles["FieldValue"]),
         Paragraph("$15.00", styles["FieldValue"])],
    ]
    mat_table = Table(mat_rows, colWidths=[3.0 * inch, 1.2 * inch, 1.0 * inch, 1.0 * inch])
    mat_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), DARK_BLUE),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("BACKGROUND", (0, 1), (-1, -1), SECTION_BG),
        ("GRID", (0, 0), (-1, -1), 0.5, MEDIUM_GRAY),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
    ]))
    elements.append(mat_table)
    elements.append(Spacer(1, 4))

    # ── FREIGHT & SHIPPING ──────────────────────────────────
    elements.append(section_header_table("FREIGHT & SHIPPING"))
    freight_data = [
        field_pair("Description", "Expedited shipping - Replacement units from Collins", styles),
        field_pair("Carrier", "FedEx Priority Overnight", styles),
        field_pair("Tracking", "1Z999AA10123456784", styles),
        field_pair("Cost", "$156.00", styles),
    ]
    freight_table = Table(freight_data, colWidths=[1.2 * inch, 5.5 * inch])
    freight_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), SECTION_BG),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    elements.append(freight_table)
    elements.append(Spacer(1, 6))

    # ── COST SUMMARY ────────────────────────────────────────
    elements.append(section_header_table("COST SUMMARY"))
    cost_rows = [
        [Paragraph("Labor Total:", styles["TotalLabel"]), Paragraph("$1,062.50", styles["FieldValue"])],
        [Paragraph("Materials Total:", styles["TotalLabel"]), Paragraph("$62.50", styles["FieldValue"])],
        [Paragraph("Freight Total:", styles["TotalLabel"]), Paragraph("$156.00", styles["FieldValue"])],
        [Paragraph("Subtotal:", styles["TotalLabel"]), Paragraph("$1,281.00", styles["FieldValue"])],
        [Paragraph("Tax (8.6%):", styles["TotalLabel"]), Paragraph("$110.17", styles["FieldValue"])],
        [Paragraph("GRAND TOTAL:", styles["GrandTotal"]), Paragraph("$1,391.17", styles["GrandTotal"])],
    ]
    cost_table = Table(cost_rows, colWidths=[5.3 * inch, 1.4 * inch])
    cost_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), SECTION_BG),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("LINEABOVE", (0, 3), (-1, 3), 0.5, MEDIUM_GRAY),
        ("LINEABOVE", (0, 5), (-1, 5), 1.0, NAVY),
        ("BACKGROUND", (0, 5), (-1, 5), HexColor("#d6e4f7")),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("RIGHTPADDING", (1, 0), (1, -1), 12),
    ]))
    elements.append(cost_table)
    elements.append(Spacer(1, 6))

    # ── WARRANTY CLAIM NOTES ────────────────────────────────
    elements.append(section_header_table("WARRANTY CLAIM NOTES"))
    warranty_text = (
        "Both removed parts are under Collins Aerospace manufacturer warranty "
        "(2-year / 800 flight hour coverage). Installation dates and operating hours "
        "are within warranty period.<br/><br/>"
        "Failed Part 1 (DFCC): 487.5 hours &lt; 800 hour limit &#x2713; &nbsp;&nbsp; "
        "167 days &lt; 730 day limit &#x2713;<br/>"
        "Failed Part 2 (AHRS): 198.3 hours &lt; 800 hour limit &#x2713; &nbsp;&nbsp; "
        "78 days &lt; 730 day limit &#x2713;<br/><br/>"
        "Warranty claim to be submitted to:<br/>"
        "Collins Aerospace - Commercial Aviation Warranty<br/>"
        "Email: avionicswarranty@collins.com<br/>"
        "Portal: portal.rockwellcollins.com"
    )
    elements.append(Paragraph(warranty_text, styles["WarrantyNote"]))
    elements.append(Spacer(1, 6))

    # ── TROUBLESHOOTING PERFORMED ───────────────────────────
    elements.append(section_header_table("TROUBLESHOOTING PERFORMED"))

    ts1_text = (
        "<b>DFCC (P/N 4077690-901, S/N DFCC-45678):</b><br/>"
        "1. Downloaded and analyzed fault logs - 23 autopilot disconnect events over 3 flight cycles<br/>"
        "2. Checked all cannon plug connections - torque verified<br/>"
        "3. Performed bite test - unit failed self-test code 0x4523<br/>"
        "4. Swapped with known good unit - problem resolved<br/>"
        "5. Conclusion: Internal processor fault"
    )
    elements.append(Paragraph(ts1_text, styles["SmallText"]))
    elements.append(Spacer(1, 4))

    ts2_text = (
        "<b>AHRS (P/N 822-1304-002, S/N AHRS-98234):</b><br/>"
        "1. Alignment test on ground - drift observed at 0.8\u00b0/min<br/>"
        "2. Checked mounting hardware - within tolerance<br/>"
        "3. Verified power supply voltage - 28.2V nominal<br/>"
        "4. Performed calibration procedure per AMM 34-11-00<br/>"
        "5. Retest showed continued drift &gt;5\u00b0 during 10-min taxi<br/>"
        "6. Conclusion: Internal gyro drift out of tolerance"
    )
    elements.append(Paragraph(ts2_text, styles["SmallText"]))
    elements.append(Spacer(1, 6))

    # ── ATTACHMENTS ─────────────────────────────────────────
    elements.append(section_header_table("ATTACHMENTS"))
    att_text = (
        "\u2022 Fault log download (DFCC-45678-faults.pdf)<br/>"
        "\u2022 Ground test results (AHRS-98234-test.pdf)<br/>"
        "\u2022 Removal tags (both parts)<br/>"
        "\u2022 Photos of failed units"
    )
    elements.append(Paragraph(att_text, styles["SmallText"]))
    elements.append(Spacer(1, 10))

    # ── SIGNATURE ───────────────────────────────────────────
    sig_data = [
        [Paragraph("<b>Approved by:</b>  Mike Johnson, Director of Maintenance", styles["FieldValue"]),
         Paragraph("<b>Date:</b>  February 10, 2026", styles["FieldValue"])],
        [Paragraph("<b>Signature:</b>  _______________________", styles["FieldValue"]),
         Paragraph("", styles["FieldValue"])],
    ]
    sig_table = Table(sig_data, colWidths=[4.0 * inch, 2.5 * inch])
    sig_table.setStyle(TableStyle([
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LINEABOVE", (0, 0), (-1, 0), 1, NAVY),
    ]))
    elements.append(sig_table)

    # Build PDF
    doc.build(elements)
    print(f"Invoice PDF generated: {output_path}")


if __name__ == "__main__":
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)
    output = os.path.join(project_dir, "invoices", "sample_invoice_001.pdf")
    build_invoice(output)
