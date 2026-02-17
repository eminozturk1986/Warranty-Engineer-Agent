"""
DEMO: Aviation Warranty Claim Agent — Collins Aerospace Portal

Opens the real Collins warranty portal, analyzes the form structure,
and auto-fills with parsed invoice data. Designed for LinkedIn demo recording.

Usage:
  python demo_collins_portal.py
"""

import os
import sys
import json
import time
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains


# ── CONFIGURATION ────────────────────────────────────────────

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INVOICE_DATA = os.path.join(PROJECT_DIR, "extracted_data", "sample_invoice_001_data.json")
SCREENSHOTS_DIR = os.path.join(PROJECT_DIR, "screenshots")

PORTAL_URL = "https://portal.rockwellcollins.com/web/support-self-service/warranty"
CLAIM_FORM_URL = "https://portal.rockwellcollins.com/web/support-self-service/warranty/-/warranty_claim/business-regional"

# Typing speed: delay between characters (seconds) — for visual effect
TYPING_DELAY = 0.03
FIELD_DELAY = 0.4  # Pause between fields
SECTION_DELAY = 1.5  # Pause between sections


# ── HELPER FUNCTIONS ─────────────────────────────────────────

def slow_type(element, text, delay=TYPING_DELAY):
    """Type text character by character for visual demo effect."""
    for char in str(text):
        element.send_keys(char)
        time.sleep(delay)


def highlight_element(driver, element, color="#ff6b35", duration=0.5):
    """Flash-highlight an element before filling it."""
    original_style = element.get_attribute("style") or ""
    driver.execute_script(
        f"arguments[0].style.cssText = arguments[0].style.cssText + "
        f"'; border: 3px solid {color} !important; "
        f"box-shadow: 0 0 15px {color} !important; "
        f"transition: all 0.3s ease !important;'",
        element
    )
    time.sleep(duration)
    # Keep the highlight while typing, remove after
    return original_style


def remove_highlight(driver, element, original_style):
    """Remove highlight after filling."""
    driver.execute_script(
        f"arguments[0].setAttribute('style', arguments[1])",
        element, original_style
    )


def scroll_to_element(driver, element):
    """Smoothly scroll element into view."""
    driver.execute_script(
        "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
        element
    )
    time.sleep(0.3)


def add_status_overlay(driver, text, color="#1a2744"):
    """Add a floating status overlay for the demo."""
    driver.execute_script(f"""
        let overlay = document.getElementById('demo-overlay');
        if (!overlay) {{
            overlay = document.createElement('div');
            overlay.id = 'demo-overlay';
            overlay.style.cssText = `
                position: fixed;
                top: 15px;
                right: 15px;
                padding: 12px 24px;
                background: {color};
                color: white;
                font-family: 'Segoe UI', system-ui, sans-serif;
                font-size: 14px;
                font-weight: 600;
                border-radius: 8px;
                z-index: 99999;
                box-shadow: 0 4px 20px rgba(0,0,0,0.3);
                transition: all 0.3s ease;
                max-width: 400px;
            `;
            document.body.appendChild(overlay);
        }}
        overlay.textContent = '{text}';
        overlay.style.background = '{color}';
    """)


def add_agent_banner(driver):
    """Add the agent branding banner at the top."""
    driver.execute_script("""
        let banner = document.getElementById('agent-banner');
        if (!banner) {
            banner = document.createElement('div');
            banner.id = 'agent-banner';
            banner.style.cssText = `
                position: fixed;
                top: 0;
                left: 0;
                right: 0;
                padding: 8px 20px;
                background: linear-gradient(135deg, #1a2744, #3a7bd5);
                color: white;
                font-family: 'Segoe UI', system-ui, sans-serif;
                font-size: 13px;
                z-index: 99998;
                display: flex;
                justify-content: space-between;
                align-items: center;
                box-shadow: 0 2px 10px rgba(0,0,0,0.2);
            `;
            banner.innerHTML = `
                <span>🤖 <b>Warranty Claim Agent</b> — Automated Form Filling Demo</span>
                <span style="opacity:0.8">Collins Aerospace Portal</span>
            `;
            document.body.appendChild(banner);
            document.body.style.marginTop = '40px';
        }
    """)


# ── FORM FIELD DISCOVERY ─────────────────────────────────────

def discover_form_fields(driver):
    """
    Discover all form fields on the current page.
    Returns structured info about every fillable element.
    """
    print("\n  Discovering form fields...")

    fields = {
        "inputs": [],
        "selects": [],
        "textareas": [],
        "file_inputs": [],
        "buttons": [],
    }

    # All input fields
    for inp in driver.find_elements(By.TAG_NAME, "input"):
        inp_type = inp.get_attribute("type") or "text"
        if inp_type in ("hidden", "submit", "button"):
            continue
        name = inp.get_attribute("name") or ""
        inp_id = inp.get_attribute("id") or ""
        label_text = ""

        # Try to find associated label
        if inp_id:
            try:
                label = driver.find_element(By.XPATH, f"//label[@for='{inp_id}']")
                label_text = label.text.strip()
            except Exception:
                pass

        # Try parent label
        if not label_text:
            try:
                label = inp.find_element(By.XPATH, "./ancestor::label")
                label_text = label.text.strip()
            except Exception:
                pass

        fields["inputs"].append({
            "type": inp_type,
            "name": name,
            "id": inp_id,
            "label": label_text,
            "placeholder": inp.get_attribute("placeholder") or "",
            "visible": inp.is_displayed(),
            "element": inp,
        })

    # Select dropdowns
    for sel in driver.find_elements(By.TAG_NAME, "select"):
        name = sel.get_attribute("name") or ""
        sel_id = sel.get_attribute("id") or ""
        try:
            select_obj = Select(sel)
            options = [opt.text for opt in select_obj.options]
        except Exception:
            options = []

        fields["selects"].append({
            "name": name,
            "id": sel_id,
            "options": options,
            "visible": sel.is_displayed(),
            "element": sel,
        })

    # Textareas
    for ta in driver.find_elements(By.TAG_NAME, "textarea"):
        fields["textareas"].append({
            "name": ta.get_attribute("name") or "",
            "id": ta.get_attribute("id") or "",
            "visible": ta.is_displayed(),
            "element": ta,
        })

    # File inputs
    for fi in driver.find_elements(By.XPATH, "//input[@type='file']"):
        fields["file_inputs"].append({
            "name": fi.get_attribute("name") or "",
            "id": fi.get_attribute("id") or "",
            "element": fi,
        })

    # Buttons
    for btn in driver.find_elements(By.TAG_NAME, "button"):
        if btn.text.strip():
            fields["buttons"].append({
                "text": btn.text.strip(),
                "id": btn.get_attribute("id") or "",
                "element": btn,
            })

    visible_inputs = sum(1 for f in fields["inputs"] if f["visible"])
    visible_selects = sum(1 for f in fields["selects"] if f["visible"])
    visible_ta = sum(1 for f in fields["textareas"] if f["visible"])

    print(f"    Inputs: {visible_inputs} visible / {len(fields['inputs'])} total")
    print(f"    Dropdowns: {visible_selects} visible / {len(fields['selects'])} total")
    print(f"    Textareas: {visible_ta} visible / {len(fields['textareas'])} total")
    print(f"    File uploads: {len(fields['file_inputs'])}")
    print(f"    Buttons: {len(fields['buttons'])}")

    return fields


def find_field_by_label_or_name(fields, *search_terms):
    """
    Find a form field by checking labels, names, IDs, placeholders
    against multiple search terms.
    """
    search_lower = [t.lower() for t in search_terms]

    # Check all field types
    for field_type in ["inputs", "selects", "textareas"]:
        for field in fields.get(field_type, []):
            searchable = " ".join([
                field.get("label", ""),
                field.get("name", ""),
                field.get("id", ""),
                field.get("placeholder", ""),
            ]).lower()

            for term in search_lower:
                if term in searchable:
                    if field.get("visible", True):
                        return field

    return None


# ── INTELLIGENT FORM FILLER ──────────────────────────────────

def fill_field_animated(driver, field, value, status_text=""):
    """Fill a field with animation and highlighting."""
    element = field["element"]

    try:
        scroll_to_element(driver, element)

        if status_text:
            add_status_overlay(driver, status_text)

        original_style = highlight_element(driver, element)
        time.sleep(0.2)

        # Clear and type
        element.click()
        element.clear()
        slow_type(element, value)

        time.sleep(FIELD_DELAY)
        remove_highlight(driver, element, original_style)

        field_id = field.get("name") or field.get("id") or field.get("label") or "?"
        print(f"    Filled [{field_id}]: {str(value)[:60]}")
        return True

    except Exception as e:
        print(f"    Error filling field: {e}")
        return False


def select_dropdown_animated(driver, field, option_text, status_text=""):
    """Select dropdown option with animation."""
    element = field["element"]

    try:
        scroll_to_element(driver, element)

        if status_text:
            add_status_overlay(driver, status_text)

        original_style = highlight_element(driver, element)

        select = Select(element)

        # Try exact match first, then partial
        matched = False
        for opt in select.options:
            if option_text.lower() in opt.text.lower():
                select.select_by_visible_text(opt.text)
                matched = True
                break

        if not matched:
            select.select_by_index(1)  # Select first non-empty option

        time.sleep(FIELD_DELAY)
        remove_highlight(driver, element, original_style)

        print(f"    Selected [{field.get('name', '?')}]: {option_text}")
        return True

    except Exception as e:
        print(f"    Error selecting dropdown: {e}")
        return False


# ── MAIN DEMO WORKFLOW ───────────────────────────────────────

def run_demo():
    """Run the full demo workflow on Collins portal."""

    # Load invoice data
    print("Loading parsed invoice data...")
    with open(INVOICE_DATA, "r") as f:
        data = json.load(f)

    meta = data["invoice_metadata"]
    customer = data["customer_info"]
    aircraft = data["aircraft_info"]
    failed_parts = data["failed_parts"]
    replacement_parts = data["replacement_parts"]
    labor = data["labor_items"]
    materials = data["material_items"]
    freight = data["freight_items"]
    costs = data["cost_summary"]
    warranty = data["warranty_info"]
    claimant = data["claimant_info"]

    print(f"Invoice: {meta['invoice_number']}")
    print(f"Parts: {len(failed_parts)} failed, {len(replacement_parts)} replacement")

    # Launch browser
    print("\nLaunching Chrome browser...")
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-logging"])

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 15)

    try:
        # ── STEP 1: Navigate to portal ───────────────────────
        print("\n" + "=" * 60)
        print("  STEP 1: Opening Collins Warranty Portal")
        print("=" * 60)

        driver.get(PORTAL_URL)
        time.sleep(4)

        # Handle cookie consent if present
        try:
            cookie_btn = driver.find_element(
                By.XPATH,
                "//button[contains(text(), 'Accept') or contains(text(), 'necessary')]"
            )
            if cookie_btn.is_displayed():
                cookie_btn.click()
                print("  Cookie consent handled")
                time.sleep(1)
        except Exception:
            pass

        # Take screenshot of portal landing
        os.makedirs(SCREENSHOTS_DIR, exist_ok=True)
        driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "01_portal_landing.png"))
        print("  Portal loaded successfully")

        # ── STEP 2: Navigate to claim form ───────────────────
        print("\n" + "=" * 60)
        print("  STEP 2: Opening Business & Regional Claim Form")
        print("=" * 60)

        # Try clicking "File a Claim" link or navigate directly
        try:
            file_claim = driver.find_element(
                By.XPATH,
                "//a[contains(text(), 'File a Claim') or contains(text(), 'Business')]"
            )
            file_claim.click()
            time.sleep(3)
        except Exception:
            driver.get(CLAIM_FORM_URL)
            time.sleep(4)

        driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "02_claim_form.png"))
        print(f"  Current URL: {driver.current_url}")
        print(f"  Page title: {driver.title}")

        # Add agent branding
        add_agent_banner(driver)
        time.sleep(1)

        # ── STEP 3: Discover form structure ──────────────────
        print("\n" + "=" * 60)
        print("  STEP 3: Analyzing Form Structure")
        print("=" * 60)

        add_status_overlay(driver, "🔍 Analyzing form structure...", "#2c3e6b")
        time.sleep(2)

        fields = discover_form_fields(driver)

        # Save discovered structure
        structure_info = {
            "url": driver.current_url,
            "timestamp": datetime.now().isoformat(),
            "inputs": [{k: v for k, v in f.items() if k != "element"} for f in fields["inputs"]],
            "selects": [{k: v for k, v in f.items() if k != "element"} for f in fields["selects"]],
            "textareas": [{k: v for k, v in f.items() if k != "element"} for f in fields["textareas"]],
            "buttons": [{k: v for k, v in f.items() if k != "element"} for f in fields["buttons"]],
        }
        with open(os.path.join(PROJECT_DIR, "config", "discovered_form_structure.json"), "w") as f:
            json.dump(structure_info, f, indent=2)

        driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "03_form_analyzed.png"))

        # ── STEP 4: Fill form fields ─────────────────────────
        print("\n" + "=" * 60)
        print("  STEP 4: Auto-Filling Warranty Claim Form")
        print("=" * 60)

        # The mapping below is adaptive — it tries multiple search terms
        # per field to handle different form versions

        fill_map = [
            # ── CLAIMANT / COMPANY ──
            {
                "section": "Claimant Information",
                "fields": [
                    (["company", "claimant", "organization"], claimant.get("company_name", "")),
                    (["address", "street"], claimant.get("address", "")),
                    (["phone", "telephone"], claimant.get("phone", "")),
                ],
            },
            # ── CUSTOMER / OPERATOR ──
            {
                "section": "Customer / Operator",
                "fields": [
                    (["customer", "operator"], customer.get("company_name", "")),
                    (["contact", "name"], customer.get("contact_name", "")),
                    (["email"], customer.get("email", "")),
                ],
            },
            # ── AIRCRAFT ──
            {
                "section": "Aircraft Information",
                "fields": [
                    (["registration", "tail"], aircraft.get("registration", "")),
                    (["aircraft type", "model", "aircraft model"], aircraft.get("type", "")),
                    (["msn", "serial number", "manufacturer serial"], str(aircraft.get("msn", ""))),
                    (["total time", "airframe time", "flight hours"], str(aircraft.get("total_time", ""))),
                    (["total cycles", "cycles"], str(aircraft.get("total_cycles", ""))),
                ],
            },
            # ── FAILED PART 1 ──
            {
                "section": f"Failed Part 1: {failed_parts[0].get('description', '')}",
                "fields": [
                    (["part number", "part no", "p/n"], failed_parts[0].get("part_number", "")),
                    (["serial number", "serial no", "s/n"], failed_parts[0].get("serial_number", "")),
                    (["description", "part description"], failed_parts[0].get("description", "")),
                    (["install date", "installation date"], failed_parts[0].get("installation_date", "")),
                    (["removal date", "remove date"], failed_parts[0].get("removal_date", "")),
                    (["hours", "time since install", "tsn", "tsi"], str(failed_parts[0].get("hours_since_install", ""))),
                    (["failure", "reason", "defect", "discrepancy"], failed_parts[0].get("failure_description", "")),
                ],
            },
        ]

        # Add second part if exists
        if len(failed_parts) > 1:
            fill_map.append({
                "section": f"Failed Part 2: {failed_parts[1].get('description', '')}",
                "fields": [
                    (["part number"], failed_parts[1].get("part_number", "")),
                    (["serial number"], failed_parts[1].get("serial_number", "")),
                    (["description"], failed_parts[1].get("description", "")),
                    (["failure", "reason", "defect"], failed_parts[1].get("failure_description", "")),
                ],
            })

        # Labor summary
        fill_map.append({
            "section": "Labor & Cost Summary",
            "fields": [
                (["labor", "labor total", "labor cost"], f"${costs.get('labor_total', 0):,.2f}"),
                (["material", "materials total"], f"${costs.get('materials_total', 0):,.2f}"),
                (["freight", "shipping"], f"${costs.get('freight_total', 0):,.2f}"),
                (["total", "grand total", "claim total", "amount"], f"${costs.get('grand_total', 0):,.2f}"),
            ],
        })

        filled_count = 0
        skipped_count = 0

        for section_info in fill_map:
            section_name = section_info["section"]
            print(f"\n  --- {section_name} ---")
            add_status_overlay(driver, f"📝 {section_name}", "#1a2744")
            time.sleep(SECTION_DELAY)

            for search_terms, value in section_info["fields"]:
                if not value:
                    continue

                field = find_field_by_label_or_name(fields, *search_terms)
                if field:
                    status = f"Filling: {search_terms[0]} → {str(value)[:40]}"
                    fill_field_animated(driver, field, value, status)
                    filled_count += 1
                else:
                    print(f"    ⚠ Field not found: {search_terms}")
                    skipped_count += 1

        # ── STEP 5: Take final screenshots ───────────────────
        print("\n" + "=" * 60)
        print("  STEP 5: Final Review")
        print("=" * 60)

        add_status_overlay(driver, f"✅ Form filled: {filled_count} fields", "#2d6b2d")
        time.sleep(2)

        driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "04_form_filled.png"))

        # Scroll through the form for recording
        body = driver.find_element(By.TAG_NAME, "body")
        scroll_height = driver.execute_script("return document.body.scrollHeight")
        current = 0
        step = 300

        add_status_overlay(driver, "📋 Reviewing filled form...", "#1a2744")
        while current < scroll_height:
            driver.execute_script(f"window.scrollTo({{top: {current}, behavior: 'smooth'}});")
            time.sleep(0.5)
            current += step

        # Scroll back to top
        driver.execute_script("window.scrollTo({top: 0, behavior: 'smooth'});")
        time.sleep(1)

        # ── SUMMARY ──────────────────────────────────────────
        print(f"\n{'=' * 60}")
        print(f"  DEMO COMPLETE")
        print(f"{'=' * 60}")
        print(f"  Fields filled:  {filled_count}")
        print(f"  Fields skipped: {skipped_count} (not found on form)")
        print(f"  Screenshots:    {SCREENSHOTS_DIR}")
        print(f"{'=' * 60}")

        add_status_overlay(
            driver,
            f"🤖 Warranty Claim Agent — {filled_count} fields auto-filled from invoice PDF",
            "#1a2744"
        )

        print("\n  Browser will stay open for recording.")
        print("  Press Enter to close browser...")
        input()

    except Exception as e:
        print(f"\n  ERROR: {e}")
        import traceback
        traceback.print_exc()
        driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "error.png"))
        input("\n  Press Enter to close browser...")

    finally:
        driver.quit()
        print("  Browser closed.")


if __name__ == "__main__":
    run_demo()
