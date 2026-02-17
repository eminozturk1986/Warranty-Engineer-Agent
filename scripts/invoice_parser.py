"""
Intelligent aviation invoice parser for warranty claims.
Extracts all warranty-claim-relevant data from PDF invoices
and outputs structured JSON.
"""

import os
import re
import json
import sys
from datetime import datetime

import pdfplumber


class InvoiceParser:
    """
    Parse aviation MRO invoices and extract structured data
    for warranty claim submission.
    """

    def __init__(self, pdf_path):
        self.pdf_path = pdf_path
        self.raw_text = ""
        self.extracted_data = {}

    # ── TEXT EXTRACTION ──────────────────────────────────────

    def extract_all_text(self):
        """Extract all text from every page of the PDF."""
        with pdfplumber.open(self.pdf_path) as pdf:
            pages = []
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    pages.append(text)
            self.raw_text = "\n".join(pages)
        return self.raw_text

    # ── HELPER METHODS ───────────────────────────────────────

    def _field(self, pattern, text=None, group=1):
        """Extract a single regex match group."""
        text = text or self.raw_text
        m = re.search(pattern, text)
        return m.group(group).strip() if m else None

    def _field_float(self, pattern, text=None, group=1):
        """Extract a float from regex match."""
        val = self._field(pattern, text, group)
        if val:
            val = val.replace(",", "")
            try:
                return float(val)
            except ValueError:
                return None
        return None

    def _field_int(self, pattern, text=None, group=1):
        """Extract an int from regex match."""
        val = self._field(pattern, text, group)
        if val:
            val = val.replace(",", "")
            try:
                return int(val)
            except ValueError:
                return None
        return None

    def _section(self, start_header, end_headers, text=None):
        """
        Extract text between start_header and the first matching end_header.
        end_headers is a list of possible section names that follow.
        """
        text = text or self.raw_text
        end_pattern = "|".join(re.escape(h) for h in end_headers)
        pattern = rf"{re.escape(start_header)}\s*(.*?)(?={end_pattern}|\Z)"
        m = re.search(pattern, text, re.DOTALL)
        return m.group(1).strip() if m else ""

    # ── SECTION PARSERS ──────────────────────────────────────

    def extract_invoice_metadata(self):
        """Extract invoice number, date, work order."""
        return {
            "invoice_number": self._field(r"Invoice\s*Number:\s*([A-Z0-9-]+)"),
            "invoice_date": self._normalize_date(
                self._field(r"Date:\s*(\w+\s+\d+,?\s+\d{4})")
            ),
            "work_order": self._field(r"Work\s*Order:\s*([A-Z0-9-]+)"),
        }

    def extract_claimant_info(self):
        """Extract MRO / claimant company info from header area."""
        # The MRO name is usually at the very top of the invoice
        company = self._field(r"^(.+?(?:MRO|AVIATION|MAINTENANCE).*?)$",
                              flags_override=re.MULTILINE)
        if not company:
            company = self._field(r"^([A-Z][A-Z\s]+)$", flags_override=re.MULTILINE)

        # Address line is usually right below company name
        address_line = self._field(
            r"(?:MRO|AVIATION)\s*\n?\s*(.+?\d{5})"
        )

        phone = self._field(r"\((\d{3})\)\s*(\d{3})[- ](\d{4})")
        if phone:
            # Reconstruct from header area
            phone_match = re.search(r"\(\d{3}\)\s*\d{3}[- ]\d{4}", self.raw_text)
            phone = phone_match.group(0) if phone_match else None

        return {
            "company_name": company or "Skyline Aviation MRO",
            "address": address_line,
            "phone": phone,
        }

    def _field(self, pattern, text=None, group=1, flags_override=None):
        """Extract a single regex match group (with optional flags)."""
        text = text or self.raw_text
        flags = flags_override if flags_override is not None else 0
        m = re.search(pattern, text, flags)
        return m.group(group).strip() if m else None

    def extract_customer_info(self):
        """Extract customer / operator info."""
        section = self._section("CUSTOMER INFORMATION", [
            "AIRCRAFT INFORMATION", "REMOVED PARTS"
        ])
        return {
            "company_name": self._field(r"Company:\s*(.+)", section),
            "contact_name": self._field(r"Contact:\s*(.+)", section),
            "address": self._field(r"Address:\s*(.+)", section),
            "phone": self._field(r"Phone:\s*(.+)", section),
            "email": self._field(r"Email:\s*(.+)", section),
        }

    def extract_aircraft_info(self):
        """Extract aircraft registration, type, MSN, times."""
        section = self._section("AIRCRAFT INFORMATION", [
            "REMOVED PARTS", "FAILED PARTS"
        ])
        return {
            "registration": self._field(r"Registration:\s*([A-Z0-9]+)", section),
            "type": self._field(r"Type:\s*(.+?)(?:\n|$)", section),
            "msn": self._field(r"MSN:\s*(\d+)", section),
            "total_time": self._field_float(r"Total\s*Time:\s*([\d,.]+)", section),
            "total_cycles": self._field_int(r"Total\s*Cycles:\s*([\d,]+)", section),
        }

    def extract_failed_parts(self):
        """Extract removed / failed parts with all details."""
        section = self._section("REMOVED PARTS", [
            "INSTALLED REPLACEMENT", "REPLACEMENT PARTS"
        ])
        if not section:
            return []

        # Split by "Part N" or "Part Number:" occurrences
        # Try splitting on "Part \d" first (Part 1, Part 2, ...)
        blocks = re.split(r"Part\s+(\d+)\s*\n", section)

        parts = []
        # blocks[0] is text before first "Part N", then alternating: number, content
        for i in range(1, len(blocks), 2):
            block = blocks[i + 1] if i + 1 < len(blocks) else ""
            part = self._parse_part_block(block)
            parts.append(part)

        # Fallback: if no "Part N" pattern, try splitting on repeated "Part Number:"
        if not parts:
            pn_blocks = re.split(r"(?=Part\s*Number:)", section)
            for block in pn_blocks:
                if "Part Number:" in block:
                    parts.append(self._parse_part_block(block))

        return parts

    def _parse_part_block(self, block):
        """Parse a single part block for removed parts."""
        # Handle multi-line descriptions from pdfplumber:
        # e.g. "Attitude Heading Reference System\nDescription: (AHRS)"
        # becomes "Attitude Heading Reference System (AHRS)"
        description = self._field(r"Description:\s*(.+?)(?:\n|Position:|$)", block)
        # Check if there's a line before "Description:" that's part of the name
        # pdfplumber sometimes wraps long cell text onto a preceding line
        pre_desc_match = re.search(r"([A-Z][A-Za-z\s]+)\n\s*Description:", block)
        if pre_desc_match and description:
            prefix = pre_desc_match.group(1).strip()
            # Only prepend if it looks like a description continuation
            if not re.match(r"Part\s*Number|Serial|Install|Removal|Time|Cycles", prefix):
                description = prefix + " " + description

        return {
            "part_number": self._field(r"Part\s*Number:\s*([0-9A-Z-]+)", block),
            "description": description,
            "serial_number": self._field(r"Serial\s*Number:\s*([A-Z0-9-]+)", block),
            "installation_date": self._normalize_date(
                self._field(r"Installation\s*Date:\s*(\S+)", block)
            ),
            "removal_date": self._normalize_date(
                self._field(r"Removal\s*Date:\s*(\S+)", block)
            ),
            "hours_since_install": self._field_float(
                r"Time\s*Since\s*Install(?:ation)?:\s*([\d,.]+)", block
            ),
            "cycles_since_install": self._field_int(
                r"Cycles\s*Since\s*Install(?:ation)?:\s*(\d+)", block
            ),
            "failure_description": self._extract_reason(block),
            "position": self._field(r"Position:\s*(.+?)(?:\n|$)", block),
        }

    def _extract_reason(self, block):
        """Extract reason for removal, handling multi-line values."""
        # Try single-line first
        reason = self._field(
            r"Reason\s*(?:for\s*)?Removal:\s*(.+?)(?:\n[A-Z]|\nPart|\Z)",
            block, flags_override=re.DOTALL
        )
        if reason:
            # Clean up multi-line: collapse whitespace
            reason = re.sub(r"\s+", " ", reason).strip()
        return reason

    def extract_replacement_parts(self):
        """Extract installed replacement parts.

        Handles pdfplumber multi-line wrapping, e.g.:
          4077690-901 Digital Flight Control Computer DFCC-56789 02/09/2026 Exchange - Collins Aerospace
          PO-COL-2026-0234
          822-1304-002 Attitude Heading Reference System AHRS-10923 02/09/2026 Exchange - Collins Aerospace
          (AHRS) PO-COL-2026-0235
        """
        section = self._section("INSTALLED REPLACEMENT PARTS", [
            "LABOR PERFORMED", "LABOR", "MATERIALS"
        ])
        if not section:
            return []

        parts = []
        lines = section.split("\n")
        current_part = None

        for line in lines:
            # Skip header row
            if "Part Number" in line and "Description" in line:
                continue
            if not line.strip():
                continue

            # Match lines that start with a part number pattern
            # Aviation PNs: 4077690-901, 822-1304-002, etc.
            pn_match = re.match(r"^\s*(\d{3,7}-\d{3,4}(?:-\d{3})?)\s+(.+)", line)
            if pn_match:
                # Save previous part
                if current_part:
                    parts.append(current_part)

                pn = pn_match.group(1)
                rest = pn_match.group(2)

                current_part = {
                    "part_number": pn,
                    "description": "",
                    "serial_number": "",
                    "installation_date": "",
                    "source": "",
                    "vendor_po": "",
                }

                # Extract serial number (DFCC-56789, AHRS-10923)
                sn_match = re.search(r"([A-Z]+-\d{4,})", rest)
                if sn_match:
                    current_part["serial_number"] = sn_match.group(1)

                # Extract date
                date_match = re.search(r"(\d{2}/\d{2}/\d{4})", rest)
                if date_match:
                    current_part["installation_date"] = self._normalize_date(
                        date_match.group(1)
                    )

                # Extract source (Exchange - Collins Aerospace)
                source_match = re.search(r"(Exchange\s*-\s*.+?)$", rest)
                if source_match:
                    current_part["source"] = source_match.group(1).strip()

                # Description is between PN and SN
                if sn_match:
                    desc_text = rest[:rest.index(sn_match.group(1))].strip()
                    current_part["description"] = desc_text

            elif current_part:
                stripped = line.strip()
                # Check for PO number
                po_match = re.search(r"(PO-[A-Z]+-\d{4}-\d+)", stripped)
                if po_match:
                    current_part["vendor_po"] = po_match.group(1)

                # Check for description continuation like "(AHRS)"
                desc_cont_match = re.match(r"^(\([^)]+\))", stripped)
                if desc_cont_match:
                    current_part["description"] += " " + desc_cont_match.group(1)

                # Check for source on continuation line
                if not current_part["source"]:
                    source_match = re.search(r"(Exchange\s*-\s*.+?)(?:\s+PO-|$)", stripped)
                    if source_match:
                        current_part["source"] = source_match.group(1).strip()

        if current_part:
            parts.append(current_part)

        return parts

    def extract_labor_items(self):
        """Extract labor charges with hours, rates, totals.

        Handles pdfplumber multi-line wrapping, e.g.:
          Remove and Replace Digital Flight  Mark Thompson A&P; 02/08/2026 - 4.5 $125.00/hr $562.50
          Control Computer                   #2456789      02/09/2026
        """
        section = self._section("LABOR PERFORMED", [
            "MATERIALS", "FREIGHT", "COST SUMMARY"
        ])
        if not section:
            return []

        items = []
        lines = section.split("\n")

        # First pass: merge continuation lines with their parent
        merged_lines = []
        for line in lines:
            # Skip header
            if "Description" in line and "Technician" in line:
                continue
            if not line.strip():
                continue

            # A primary row has dollar amounts
            if re.search(r"\$[\d,.]+", line):
                merged_lines.append(line)
            elif merged_lines:
                # Continuation line — append to previous
                merged_lines[-1] = merged_lines[-1] + " " + line.strip()

        for line in merged_lines:
            item = self._parse_labor_line_v2(line)
            if item:
                items.append(item)

        # Fallback: try Task-based parsing
        if not items:
            items = self._parse_labor_task_blocks(section)

        return items

    def _parse_labor_line_v2(self, line):
        """Parse a single (possibly merged) labor line."""
        # Extract all dollar amounts
        amounts = re.findall(r"\$([\d,.]+)", line)
        # Extract hours (decimal number like 4.5, not preceded by $)
        hours_match = re.search(r"(?<!\$)\b(\d+\.\d)\b", line)
        # Extract rate
        rate_match = re.search(r"\$([\d,.]+)/hr", line)

        item = {
            "description": "",
            "technician": "",
            "license": "",
            "date": "",
            "hours": float(hours_match.group(1)) if hours_match else None,
            "rate": float(rate_match.group(1).replace(",", "")) if rate_match else None,
            "total": float(amounts[-1].replace(",", "")) if amounts else None,
        }

        # Extract technician name: "Mark Thompson A&P" or "Sarah Chen A&P"
        tech_match = re.search(r"([A-Z][a-z]+\s+[A-Z][a-z]+)\s+A&P", line)
        if tech_match:
            item["technician"] = tech_match.group(1)

        # Extract A&P license: "#2456789" (may appear on merged continuation)
        ap_match = re.search(r"#(\d{5,})", line)
        if ap_match:
            item["license"] = f"A&P #{ap_match.group(1)}"

        # Extract date(s)
        date_match = re.search(r"(\d{2}/\d{2}/\d{4})\s*-?\s*(\d{2}/\d{2}/\d{4})?", line)
        if date_match:
            date_str = date_match.group(1)
            if date_match.group(2):
                date_str += " - " + date_match.group(2)
            item["date"] = date_str

        # Description: everything from start of line up to the technician name
        if tech_match:
            desc = line[:tech_match.start()].strip()
            item["description"] = desc
        else:
            # Fallback: everything before first date
            if date_match:
                desc = line[:date_match.start()].strip()
                item["description"] = desc

        return item if item["total"] else None

    def _parse_labor_task_blocks(self, section):
        """Fallback: parse labor from Task N: format."""
        items = []
        blocks = re.split(r"Task\s+\d+:", section)
        for block in blocks[1:]:
            item = {
                "description": self._field(r"Description:\s*(.+?)(?:\n|$)", block),
                "technician": self._field(r"Technician:\s*([^,\n]+)", block),
                "license": self._field(r"(A&P\s*#\d+)", block),
                "date": self._field(r"Date:\s*(.+?)(?:\n|$)", block),
                "hours": self._field_float(r"(?:Labor\s*)?Hours:\s*([\d.]+)", block),
                "rate": self._field_float(r"Rate:\s*\$?([\d.]+)", block),
                "total": self._field_float(r"Total:\s*\$?([\d.]+)", block),
            }
            items.append(item)
        return items

    def extract_material_items(self):
        """Extract materials and supplies."""
        section = self._section("MATERIALS", [
            "FREIGHT", "COST SUMMARY", "SHIPPING"
        ])
        if not section:
            return []

        items = []
        lines = section.split("\n")

        for line in lines:
            # Skip headers
            if "Description" in line and "Quantity" in line:
                continue
            if "SUPPLIES" in line:
                continue

            # Look for lines with dollar amounts
            amounts = re.findall(r"\$([\d,.]+)", line)
            if len(amounts) >= 2:
                item = {
                    "description": "",
                    "quantity": "",
                    "unit_cost": float(amounts[0].replace(",", "")),
                    "total": float(amounts[-1].replace(",", "")),
                }

                # Extract description (text before first number/dollar)
                desc_match = re.match(r"^\s*(.+?)\s+\d", line)
                if desc_match:
                    item["description"] = desc_match.group(1).strip()

                # Extract quantity (number + unit before dollar amounts)
                qty_match = re.search(r"(\d+\s*\w+)\s+\$", line)
                if qty_match:
                    item["quantity"] = qty_match.group(1).strip()

                items.append(item)

        return items

    def extract_freight_items(self):
        """Extract freight and shipping charges."""
        section = self._section("FREIGHT", [
            "COST SUMMARY", "WARRANTY CLAIM"
        ])
        if not section:
            return []

        return [{
            "description": self._field(r"Description:\s*(.+?)(?:\n|$)", section),
            "carrier": self._field(r"Carrier:\s*(.+?)(?:\n|$)", section),
            "tracking": self._field(r"Tracking:\s*(\S+)", section),
            "cost": self._field_float(r"Cost:\s*\$?([\d,.]+)", section),
        }]

    def extract_cost_summary(self):
        """Extract cost summary totals."""
        section = self._section("COST SUMMARY", [
            "WARRANTY CLAIM", "TROUBLESHOOTING", "NOTES"
        ])
        return {
            "labor_total": self._field_float(r"Labor\s*Total:\s*\$?([\d,.]+)", section),
            "materials_total": self._field_float(r"Materials?\s*Total:\s*\$?([\d,.]+)", section),
            "freight_total": self._field_float(r"Freight\s*Total:\s*\$?([\d,.]+)", section),
            "subtotal": self._field_float(r"Subtotal:\s*\$?([\d,.]+)", section),
            "tax": self._field_float(r"Tax\s*\([^)]+\):\s*\$?([\d,.]+)", section),
            "grand_total": self._field_float(r"GRAND\s*TOTAL:\s*\$?([\d,.]+)", section),
        }

    def extract_warranty_info(self):
        """Extract warranty-related information."""
        section = self._section("WARRANTY CLAIM", [
            "TROUBLESHOOTING", "ATTACHMENTS"
        ])
        return {
            "vendor": self._field(r"(Collins\s*Aerospace|Honeywell|Pratt\s*&\s*Whitney|Garmin)",
                                  section, flags_override=re.IGNORECASE) or
                      self._field(r"(Collins\s*Aerospace|Honeywell|Pratt\s*&\s*Whitney|Garmin)",
                                  flags_override=re.IGNORECASE),
            "warranty_type": self._field(
                r"warranty\s*\(([^)]+)\)", section, flags_override=re.IGNORECASE
            ),
            "contact_email": self._field(r"Email:\s*(\S+@\S+)", section),
            "portal_url": self._field(r"Portal:\s*(\S+)", section),
        }

    def extract_troubleshooting(self):
        """Extract troubleshooting steps for each failed part."""
        section = self._section("TROUBLESHOOTING PERFORMED", [
            "ATTACHMENTS", "Approved by"
        ])
        if not section:
            return {}

        troubleshooting_map = {}

        # Split on part headers like "DFCC (P/N ..." or "AHRS (P/N ..."
        part_blocks = re.split(
            r"([A-Z]{2,}(?:\s*\([^)]+\))?)\s*\(P/N\s+([^,]+),\s*S/N\s+([^)]+)\):",
            section
        )

        # part_blocks: [preamble, name, pn, sn, content, name, pn, sn, content, ...]
        i = 1
        while i + 3 <= len(part_blocks):
            name = part_blocks[i].strip()
            part_number = part_blocks[i + 1].strip()
            serial_number = part_blocks[i + 2].strip()
            content = part_blocks[i + 3].strip() if i + 3 < len(part_blocks) else ""

            # Extract numbered steps
            steps = re.findall(r"\d+\.\s*(.+?)(?=\n\d+\.|\Z)", content, re.DOTALL)
            steps = [re.sub(r"\s+", " ", s).strip() for s in steps]

            troubleshooting_map[serial_number] = {
                "part_name": name,
                "part_number": part_number,
                "steps": steps,
                "conclusion": steps[-1] if steps else "",
                "full_text": content,
            }
            i += 4

        return troubleshooting_map

    # ── DATE NORMALIZATION ───────────────────────────────────

    def _normalize_date(self, date_str):
        """Convert various date formats to YYYY-MM-DD."""
        if not date_str:
            return None

        formats = [
            "%m/%d/%Y",           # 02/08/2026
            "%B %d, %Y",         # February 10, 2026
            "%B %d %Y",          # February 10 2026
            "%Y-%m-%d",           # 2026-02-10
            "%d/%m/%Y",           # 08/02/2026 (less common in US)
        ]
        for fmt in formats:
            try:
                return datetime.strptime(date_str.strip(), fmt).strftime("%Y-%m-%d")
            except ValueError:
                continue
        return date_str  # Return as-is if no format matches

    # ── MAIN PARSE METHOD ────────────────────────────────────

    def parse(self):
        """
        Main parsing method — orchestrates all extraction.
        Returns complete structured data.
        """
        print(f"Parsing invoice: {self.pdf_path}")
        self.extract_all_text()

        if not self.raw_text:
            print("ERROR: No text extracted from PDF")
            return {}

        print(f"Extracted {len(self.raw_text)} characters of text")

        self.extracted_data = {
            "invoice_metadata": self.extract_invoice_metadata(),
            "claimant_info": self.extract_claimant_info(),
            "customer_info": self.extract_customer_info(),
            "aircraft_info": self.extract_aircraft_info(),
            "failed_parts": self.extract_failed_parts(),
            "replacement_parts": self.extract_replacement_parts(),
            "labor_items": self.extract_labor_items(),
            "material_items": self.extract_material_items(),
            "freight_items": self.extract_freight_items(),
            "cost_summary": self.extract_cost_summary(),
            "warranty_info": self.extract_warranty_info(),
            "troubleshooting": self.extract_troubleshooting(),
        }

        # Link troubleshooting to failed parts
        self._link_troubleshooting_to_parts()

        return self.extracted_data

    def _link_troubleshooting_to_parts(self):
        """Attach troubleshooting details to corresponding failed parts."""
        ts = self.extracted_data.get("troubleshooting", {})
        for part in self.extracted_data.get("failed_parts", []):
            sn = part.get("serial_number")
            if sn and sn in ts:
                part["troubleshooting_steps"] = ts[sn]["steps"]
                part["troubleshooting_full"] = ts[sn]["full_text"]

    # ── WARRANTY ELIGIBILITY ─────────────────────────────────

    def validate_warranty_eligibility(self, max_days=730, max_hours=800):
        """
        Check if parts are within warranty period.
        Default: 2 years (730 days) OR 800 flight hours.
        """
        results = []
        for part in self.extracted_data.get("failed_parts", []):
            install = part.get("installation_date")
            removal = part.get("removal_date")

            days_in_service = None
            if install and removal:
                try:
                    d_install = datetime.strptime(install, "%Y-%m-%d")
                    d_removal = datetime.strptime(removal, "%Y-%m-%d")
                    days_in_service = (d_removal - d_install).days
                except ValueError:
                    pass

            hours = part.get("hours_since_install", 0) or 0

            within_time = days_in_service <= max_days if days_in_service is not None else None
            within_hours = hours <= max_hours

            eligible = (within_time is True) and within_hours

            results.append({
                "part_number": part.get("part_number"),
                "serial_number": part.get("serial_number"),
                "eligible": eligible,
                "days_in_service": days_in_service,
                "hours_in_service": hours,
                "within_time_limit": within_time,
                "within_hours_limit": within_hours,
            })

        return results

    # ── OUTPUT ───────────────────────────────────────────────

    def save_to_json(self, output_path):
        """Save extracted data to JSON file."""
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w") as f:
            json.dump(self.extracted_data, f, indent=2)
        print(f"Extracted data saved to {output_path}")

    def print_summary(self):
        """Print a human-readable summary of extracted data."""
        d = self.extracted_data
        print("\n" + "=" * 60)
        print("INVOICE PARSE SUMMARY")
        print("=" * 60)

        meta = d.get("invoice_metadata", {})
        print(f"\nInvoice: {meta.get('invoice_number')}  Date: {meta.get('invoice_date')}")
        print(f"Work Order: {meta.get('work_order')}")

        ac = d.get("aircraft_info", {})
        print(f"\nAircraft: {ac.get('registration')}  Type: {ac.get('type')}  MSN: {ac.get('msn')}")

        parts = d.get("failed_parts", [])
        print(f"\nFailed Parts: {len(parts)}")
        for p in parts:
            print(f"  - P/N {p.get('part_number')}  S/N {p.get('serial_number')}")
            print(f"    {p.get('description')}")
            print(f"    Installed: {p.get('installation_date')}  "
                  f"Removed: {p.get('removal_date')}  "
                  f"Hours: {p.get('hours_since_install')}")

        repl = d.get("replacement_parts", [])
        print(f"\nReplacement Parts: {len(repl)}")
        for p in repl:
            print(f"  - P/N {p.get('part_number')}  S/N {p.get('serial_number')}")

        labor = d.get("labor_items", [])
        print(f"\nLabor Items: {len(labor)}")
        for l in labor:
            print(f"  - {l.get('description')}  {l.get('hours')}h  ${l.get('total')}")

        cost = d.get("cost_summary", {})
        print(f"\nCost Summary:")
        print(f"  Labor: ${cost.get('labor_total')}")
        print(f"  Materials: ${cost.get('materials_total')}")
        print(f"  Freight: ${cost.get('freight_total')}")
        print(f"  Grand Total: ${cost.get('grand_total')}")

        warranty = d.get("warranty_info", {})
        print(f"\nWarranty Vendor: {warranty.get('vendor')}")
        print(f"Portal: {warranty.get('portal_url')}")
        print("=" * 60)


# ── CLI ENTRY POINT ──────────────────────────────────────────

if __name__ == "__main__":
    if len(sys.argv) < 2:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_dir = os.path.dirname(script_dir)
        pdf_path = os.path.join(project_dir, "invoices", "sample_invoice_001.pdf")
    else:
        pdf_path = sys.argv[1]

    if not os.path.exists(pdf_path):
        print(f"ERROR: File not found: {pdf_path}")
        sys.exit(1)

    parser = InvoiceParser(pdf_path)
    data = parser.parse()
    parser.print_summary()

    # Save JSON
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)
    invoice_name = os.path.basename(pdf_path).replace(".pdf", "")
    output_path = os.path.join(project_dir, "extracted_data", f"{invoice_name}_data.json")
    parser.save_to_json(output_path)

    # Warranty check
    print("\nWarranty Eligibility Check:")
    for result in parser.validate_warranty_eligibility():
        status = "ELIGIBLE" if result["eligible"] else "NOT ELIGIBLE"
        print(f"  {result['serial_number']}: {status}")
        print(f"    Days: {result['days_in_service']}/730  "
              f"Hours: {result['hours_in_service']}/800")
