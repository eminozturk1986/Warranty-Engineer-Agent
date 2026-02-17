"""
Intelligent form filler that maps extracted invoice data
to warranty portal form fields using configurable field mappings.
"""

import os
import json
import re
from datetime import datetime


class WarrantyFormFiller:
    """
    Maps extracted invoice data to warranty portal form fields
    and fills them using the portal navigator.
    """

    def __init__(self, invoice_data_path, field_mapping_path, navigator):
        """
        Args:
            invoice_data_path: Path to extracted invoice JSON
            field_mapping_path: Path to field mapping configuration
            navigator: CollinsPortalNavigator instance
        """
        with open(invoice_data_path, "r") as f:
            self.invoice_data = json.load(f)

        with open(field_mapping_path, "r") as f:
            self.field_mappings = json.load(f)

        self.navigator = navigator
        self.filled_fields = []
        self.skipped_fields = []
        self.errors = []

    # ── DATA ACCESS ──────────────────────────────────────────

    def get_nested_value(self, data, path):
        """
        Extract value from nested dictionary using dot notation.
        Example: 'claimant_info.company_name' -> data['claimant_info']['company_name']
        Handles array notation: 'failed_parts[]' returns the array itself.
        """
        keys = path.split(".")
        value = data

        for key in keys:
            # Strip array notation
            clean_key = key.replace("[]", "")

            if isinstance(value, dict) and clean_key in value:
                value = value[clean_key]
            else:
                return None

        return value

    # ── VALUE FORMATTING ─────────────────────────────────────

    def format_value(self, value, format_type):
        """Format value according to format specification."""
        if value is None:
            return None

        if format_type == "phone_number":
            digits = re.sub(r"\D", "", str(value))
            if len(digits) == 10:
                return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
            return str(value)

        elif format_type == "currency":
            try:
                return f"${float(value):,.2f}"
            except (ValueError, TypeError):
                return str(value)

        elif format_type == "decimal_1":
            try:
                return f"{float(value):.1f}"
            except (ValueError, TypeError):
                return str(value)

        elif format_type == "MM/DD/YYYY":
            if isinstance(value, str):
                try:
                    date_obj = datetime.strptime(value, "%Y-%m-%d")
                    return date_obj.strftime("%m/%d/%Y")
                except ValueError:
                    return value

        return str(value)

    # ── STATIC SECTIONS ──────────────────────────────────────

    def fill_static_sections(self):
        """Fill non-dynamic form sections (claimant, aircraft info, etc.)."""
        mappings = self.field_mappings["field_mappings"]

        for section_name, section_fields in mappings.items():
            # Skip dynamic sections
            if isinstance(section_fields, dict) and section_fields.get("is_dynamic"):
                continue

            print(f"\n  Filling section: {section_name}")

            for field_name, field_config in section_fields.items():
                source_path = field_config["source"]
                format_type = field_config.get("format")

                # Get value from invoice data
                value = self.get_nested_value(self.invoice_data, source_path)

                if value is None:
                    if field_config.get("required"):
                        self.errors.append(
                            f"Missing required field: {section_name}.{field_name}"
                        )
                    else:
                        self.skipped_fields.append(f"{section_name}.{field_name}")
                    continue

                # Format value if needed
                if format_type:
                    value = self.format_value(value, format_type)

                # Determine target field identifier
                target_name = field_config.get("target_field_name")
                target_id = field_config.get("target_field_id")

                # Fill the field
                success = False
                if target_name:
                    success = self.navigator.fill_field_by_name(target_name, value)
                if not success and target_id:
                    success = self.navigator.fill_field_by_id(target_id, value)

                if success:
                    self.filled_fields.append({
                        "section": section_name,
                        "field": field_name,
                        "value": value,
                    })
                    print(f"    {field_name}: {value}")
                else:
                    self.errors.append(
                        f"Failed to fill: {section_name}.{field_name} = {value}"
                    )

    # ── DYNAMIC SECTIONS ─────────────────────────────────────

    def fill_dynamic_sections(self):
        """Fill all dynamic sections (parts, labor, materials, freight)."""
        mappings = self.field_mappings["field_mappings"]

        for section_name, section_config in mappings.items():
            if not isinstance(section_config, dict):
                continue
            if not section_config.get("is_dynamic"):
                continue

            self._fill_dynamic_section(section_name, section_config)

    def _fill_dynamic_section(self, section_name, section_config):
        """Fill a single dynamic section with multiple rows."""
        print(f"\n  Filling dynamic section: {section_name}")

        row_template = section_config.get("row_template", {})
        if not row_template:
            return

        # Determine the source array name from the first field's source
        first_field = next(iter(row_template.values()))
        source_path = first_field["source"]
        array_name = source_path.split("[")[0]

        # Get the array data
        array_data = self.get_nested_value(self.invoice_data, array_name)
        if not array_data or not isinstance(array_data, list):
            print(f"    No data found for {array_name}")
            return

        add_button = section_config.get("add_row_button", "Add Row")

        print(f"    Found {len(array_data)} items to fill")

        # Fill first row (usually pre-existing in form)
        if array_data:
            self._fill_dynamic_row(
                section_name, row_template, array_data[0], row_index=0
            )

        # Add and fill additional rows
        for i, row_data in enumerate(array_data[1:], start=1):
            # Click "Add Row" button to create new row
            self.navigator.click_add_row_button(add_button)
            self._fill_dynamic_row(
                section_name, row_template, row_data, row_index=i
            )

    def _fill_dynamic_row(self, section_name, row_template, row_data, row_index):
        """Fill a single row in a dynamic section."""
        for field_name, field_config in row_template.items():
            # Skip calculated fields
            if field_config.get("calculated"):
                continue

            # Get source key: "failed_parts[].part_number" -> "part_number"
            source_key = field_config["source"].split("[].")[-1]
            value = row_data.get(source_key)

            if value is None:
                continue

            # Format value
            format_type = field_config.get("format")
            if format_type:
                value = self.format_value(value, format_type)

            # Respect max_length
            max_length = field_config.get("max_length")
            if max_length and isinstance(value, str) and len(value) > max_length:
                value = value[:max_length]

            # Build target field name with row index
            target_field = field_config["target_field_name"].format(row_index)

            # Fill field
            success = self.navigator.fill_field_by_name(target_field, value)

            if success:
                self.filled_fields.append({
                    "section": section_name,
                    "row": row_index,
                    "field": field_name,
                    "value": str(value)[:50],  # Truncate for display
                })
                print(f"    [{row_index}] {field_name}: {str(value)[:60]}")
            else:
                self.errors.append(
                    f"Failed: {section_name}[{row_index}].{field_name}"
                )

    # ── MAIN FILL METHOD ─────────────────────────────────────

    def fill_all_sections(self):
        """
        Main method: Fill entire warranty form.
        Returns True if all required fields were filled successfully.
        """
        print("=" * 60)
        print("Starting Warranty Form Auto-Fill")
        print("=" * 60)

        # Fill static sections first
        self.fill_static_sections()

        # Fill dynamic sections
        self.fill_dynamic_sections()

        # Print summary
        self._print_summary()

        return len(self.errors) == 0

    def _print_summary(self):
        """Print fill operation summary."""
        print("\n" + "=" * 60)
        print("Form Fill Summary")
        print("=" * 60)
        print(f"  Filled:  {len(self.filled_fields)} fields")
        print(f"  Skipped: {len(self.skipped_fields)} optional fields")

        if self.errors:
            print(f"  Errors:  {len(self.errors)}")
            for error in self.errors:
                print(f"    - {error}")
        else:
            print("  Errors:  0")

    # ── VALIDATION ───────────────────────────────────────────

    def validate_before_submit(self):
        """Validate all required fields are filled before submission."""
        print("\nValidating form before submission...")
        validation_errors = []

        rules = self.field_mappings.get("validation_rules", {})
        mappings = self.field_mappings["field_mappings"]

        # Check required fields in static sections
        for section_name, section_fields in mappings.items():
            if isinstance(section_fields, dict) and section_fields.get("is_dynamic"):
                continue

            for field_name, field_config in section_fields.items():
                if field_config.get("required"):
                    filled = any(
                        f["field"] == field_name and f["section"] == section_name
                        for f in self.filled_fields
                    )
                    if not filled:
                        validation_errors.append(
                            f"Required field not filled: {section_name}.{field_name}"
                        )

        # Check required fields in dynamic sections
        for section_name, section_config in mappings.items():
            if not isinstance(section_config, dict):
                continue
            if not section_config.get("is_dynamic"):
                continue

            row_template = section_config.get("row_template", {})
            for field_name, field_config in row_template.items():
                if field_config.get("required"):
                    filled = any(
                        f["field"] == field_name and f["section"] == section_name
                        for f in self.filled_fields
                    )
                    if not filled:
                        validation_errors.append(
                            f"Required dynamic field not filled: "
                            f"{section_name}.{field_name}"
                        )

        # Validate formats
        for field_record in self.filled_fields:
            value = str(field_record.get("value", ""))

            # Check part number format
            if "part_number" in field_record.get("field", ""):
                pn_pattern = rules.get("part_number_format")
                if pn_pattern and not re.match(pn_pattern, value):
                    validation_errors.append(
                        f"Invalid part number format: {value}"
                    )

            # Check email format
            if "email" in field_record.get("field", ""):
                email_pattern = rules.get("email_format")
                if email_pattern and not re.match(email_pattern, value):
                    validation_errors.append(
                        f"Invalid email format: {value}"
                    )

        if validation_errors:
            print(f"  Validation failed: {len(validation_errors)} issues")
            for error in validation_errors:
                print(f"    - {error}")
            return False

        print("  All validations passed")
        return True

    # ── REPORT ───────────────────────────────────────────────

    def generate_fill_report(self):
        """Generate a detailed report of all filled fields."""
        report = {
            "timestamp": datetime.now().isoformat(),
            "invoice": self.invoice_data.get("invoice_metadata", {}),
            "total_fields_filled": len(self.filled_fields),
            "total_errors": len(self.errors),
            "filled_fields": self.filled_fields,
            "skipped_fields": self.skipped_fields,
            "errors": self.errors,
        }
        return report

    def save_fill_report(self, output_path):
        """Save fill report to JSON."""
        report = self.generate_fill_report()
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w") as f:
            json.dump(report, f, indent=2)
        print(f"Fill report saved to {output_path}")


# ── CLI ENTRY POINT ──────────────────────────────────────────

if __name__ == "__main__":
    import sys

    print("Warranty Form Filler")
    print("=" * 50)
    print("This module requires a running browser session.")
    print("Use main.py to run the full workflow.")
    print()
    print("Usage:")
    print("  python main.py invoices/sample_invoice_001.pdf")
