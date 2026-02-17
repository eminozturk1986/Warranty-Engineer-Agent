"""
Aviation Warranty Claim Automation Agent — Main Orchestrator.

Automates the full workflow:
  1. Parse PDF invoice
  2. Navigate to Collins warranty portal
  3. Fill warranty claim form
  4. Upload supporting documents
  5. Validate and submit

Usage:
  python main.py <invoice.pdf> [--headless]
"""

import argparse
import os
import sys
import json
from datetime import datetime

# Add scripts directory to path for sibling imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from invoice_parser import InvoiceParser
from portal_navigator import CollinsPortalNavigator
from form_filler import WarrantyFormFiller


class WarrantyClaimAgent:
    """
    Main orchestrator for warranty claim automation.
    Coordinates parsing, navigation, form filling, and submission.
    """

    def __init__(self, invoice_pdf_path, headless=False):
        self.invoice_pdf_path = os.path.abspath(invoice_pdf_path)
        self.headless = headless
        self.project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.invoice_data_path = None
        self.navigator = None
        self.invoice_data = None
        self.start_time = None

    # ── STEP 1: PARSE INVOICE ────────────────────────────────

    def step1_parse_invoice(self):
        """Extract data from PDF invoice."""
        self._step_header("STEP 1: Parsing Invoice PDF")

        parser = InvoiceParser(self.invoice_pdf_path)
        self.invoice_data = parser.parse()

        if not self.invoice_data:
            print("ERROR: Failed to parse invoice")
            return False

        # Save extracted data
        invoice_name = os.path.basename(self.invoice_pdf_path).replace(".pdf", "")
        self.invoice_data_path = os.path.join(
            self.project_dir, "extracted_data", f"{invoice_name}_data.json"
        )
        parser.save_to_json(self.invoice_data_path)

        # Print summary
        parser.print_summary()

        # Validate warranty eligibility
        print("\n--- Warranty Eligibility Check ---")
        warranty_results = parser.validate_warranty_eligibility()

        all_eligible = True
        for result in warranty_results:
            status = "ELIGIBLE" if result["eligible"] else "NOT ELIGIBLE"
            print(f"  {result['serial_number']}: {status}")
            print(f"    Days: {result['days_in_service']}/730  "
                  f"Hours: {result['hours_in_service']}/800")
            if not result["eligible"]:
                all_eligible = False

        if not all_eligible:
            print("\n  WARNING: Some parts may not be eligible for warranty")
            response = input("  Continue anyway? (y/n): ").strip().lower()
            if response != "y":
                print("  Aborted by user")
                return False

        print("\n  Step 1 complete")
        return True

    # ── STEP 2: NAVIGATE TO PORTAL ───────────────────────────

    def step2_navigate_to_portal(self):
        """Navigate to warranty portal and handle login."""
        self._step_header("STEP 2: Navigating to Collins Warranty Portal")

        self.navigator = CollinsPortalNavigator(headless=self.headless)
        self.navigator.navigate_to_warranty_portal()

        # Check if login required
        if self.navigator.check_login_required():
            print("\n  Login required to access warranty form")
            print("\n  Options:")
            print("    1. Enter credentials now")
            print("    2. Login manually in browser (agent will wait)")
            print("    3. Exit")

            choice = input("\n  Select (1/2/3): ").strip()

            if choice == "1":
                username = input("  Username: ")
                password = input("  Password: ")
                if not self.navigator.login(username, password):
                    print("  Login failed")
                    return False
            elif choice == "2":
                self.navigator.wait_for_manual_login()
            else:
                print("  Exiting. Register at portal.rockwellcollins.com")
                return False

        # Select claim type
        print("\n  Selecting claim type: Business and Regional")
        self.navigator.select_claim_type("business_regional")

        # Take screenshot for reference
        self.navigator.take_screenshot()

        print("\n  Step 2 complete")
        return True

    # ── STEP 3: FILL WARRANTY FORM ───────────────────────────

    def step3_fill_warranty_form(self):
        """Auto-fill warranty claim form."""
        self._step_header("STEP 3: Auto-Filling Warranty Form")

        field_mapping_path = os.path.join(
            self.project_dir, "config", "field_mappings.json"
        )

        filler = WarrantyFormFiller(
            invoice_data_path=self.invoice_data_path,
            field_mapping_path=field_mapping_path,
            navigator=self.navigator,
        )

        success = filler.fill_all_sections()

        # Save fill report
        report_path = os.path.join(
            self.project_dir, "extracted_data", "fill_report.json"
        )
        filler.save_fill_report(report_path)

        if not success:
            print("\n  Form filling completed with errors")
            print("  Review errors above and continue manually if needed")

        print("\n  Step 3 complete")
        return success

    # ── STEP 4: UPLOAD DOCUMENTS ─────────────────────────────

    def step4_upload_documents(self):
        """Upload supporting documents."""
        self._step_header("STEP 4: Uploading Supporting Documents")

        # Upload the original invoice PDF
        print("  Uploading invoice PDF...")
        success = self.navigator.upload_file(
            "invoice_upload", self.invoice_pdf_path
        )
        if success:
            print("    Invoice uploaded")
        else:
            print("    Invoice upload skipped (field may not exist on form)")

        print("\n  Step 4 complete")
        return True

    # ── STEP 5: VALIDATE AND SUBMIT ──────────────────────────

    def step5_validate_and_submit(self):
        """Validate form and optionally submit."""
        self._step_header("STEP 5: Final Validation and Submission")

        # Take final screenshot
        self.navigator.take_screenshot()

        # Ask for confirmation
        print("\n  Form is ready for submission.")
        print("  What would you like to do?")
        print("    1. Submit the claim now")
        print("    2. Leave form open for manual review")
        print("    3. Cancel")

        choice = input("\n  Select (1/2/3): ").strip()

        if choice == "1":
            print("\n  Submitting warranty claim...")
            if self.navigator.click_submit():
                print("  Claim submitted successfully!")

                # Try to capture confirmation
                import time
                time.sleep(3)
                self.navigator.take_screenshot()
            else:
                print("  Auto-submit failed. Please submit manually.")

        elif choice == "2":
            print("\n  Form left open for manual review.")
            print("  Submit when ready in the browser window.")

        else:
            print("\n  Cancelled.")

        print("\n  Step 5 complete")
        return True

    # ── RUN FULL WORKFLOW ────────────────────────────────────

    def run(self):
        """Execute complete warranty claim automation workflow."""
        self.start_time = datetime.now()

        print("\n" + "=" * 60)
        print("  AVIATION WARRANTY CLAIM AUTOMATION AGENT")
        print("=" * 60)
        print(f"  Invoice:  {self.invoice_pdf_path}")
        print(f"  Started:  {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)

        try:
            # Step 1: Parse invoice
            if not self.step1_parse_invoice():
                return False

            # Step 2: Navigate to portal
            if not self.step2_navigate_to_portal():
                return False

            # Step 3: Fill form
            self.step3_fill_warranty_form()

            # Step 4: Upload documents
            self.step4_upload_documents()

            # Step 5: Validate and submit
            self.step5_validate_and_submit()

            # Final metrics
            self._print_metrics()
            return True

        except KeyboardInterrupt:
            print("\n\n  Workflow interrupted by user")
            return False
        except Exception as e:
            print(f"\n  ERROR: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            if self.navigator:
                input("\n  Press Enter to close browser...")
                self.navigator.close()

    def run_parse_only(self):
        """Run only the invoice parsing step (no browser needed)."""
        self.start_time = datetime.now()

        print("\n" + "=" * 60)
        print("  INVOICE PARSE MODE (No Browser)")
        print("=" * 60)
        print(f"  Invoice: {self.invoice_pdf_path}")
        print("=" * 60)

        return self.step1_parse_invoice()

    # ── HELPERS ──────────────────────────────────────────────

    def _step_header(self, title):
        """Print a step header."""
        print(f"\n{'=' * 60}")
        print(f"  {title}")
        print(f"{'=' * 60}")

    def _print_metrics(self):
        """Print workflow timing metrics."""
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds()
        manual_estimate = 3600  # 60 minutes manual process
        time_saved = manual_estimate - duration

        print("\n" + "=" * 60)
        print("  WORKFLOW COMPLETE")
        print("=" * 60)
        print(f"  Duration:    {duration:.1f} seconds ({duration / 60:.1f} minutes)")
        print(f"  Time saved:  {time_saved / 60:.1f} minutes vs manual process")
        print(f"  Efficiency:  {(time_saved / manual_estimate) * 100:.1f}% faster")
        print("=" * 60)


# ── CLI ──────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Aviation Warranty Claim Automation Agent"
    )
    parser.add_argument(
        "invoice_pdf",
        help="Path to invoice PDF file",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run browser in headless mode (no GUI)",
    )
    parser.add_argument(
        "--parse-only",
        action="store_true",
        help="Only parse the invoice (no browser / portal interaction)",
    )

    args = parser.parse_args()

    # Validate input file
    if not os.path.exists(args.invoice_pdf):
        print(f"ERROR: File not found: {args.invoice_pdf}")
        sys.exit(1)

    # Run agent
    agent = WarrantyClaimAgent(
        invoice_pdf_path=args.invoice_pdf,
        headless=args.headless,
    )

    if args.parse_only:
        success = agent.run_parse_only()
    else:
        success = agent.run()

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
