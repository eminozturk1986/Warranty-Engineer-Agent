"""
DEMO: Aviation Warranty Claim Agent — Local Portal Demo

Opens the local demo portal HTML and auto-fills with parsed invoice data.
Includes animated typing, field highlighting, and status overlays
for LinkedIn video recording.

Usage:
  python demo_run.py
"""

import os
import sys
import json
import time
from datetime import datetime

# Fix Windows console encoding for unicode
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys

# ── PATHS ────────────────────────────────────────────────────

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INVOICE_DATA = os.path.join(PROJECT_DIR, "extracted_data", "sample_invoice_001_data.json")
DEMO_HTML = os.path.join(PROJECT_DIR, "scripts", "demo_portal.html")
SCREENSHOTS_DIR = os.path.join(PROJECT_DIR, "screenshots")

# ── TIMING ───────────────────────────────────────────────────
TYPING_DELAY = 0.025       # Delay per character
FIELD_DELAY = 0.3          # Pause between fields
SECTION_DELAY = 1.2        # Pause between sections


# ── ANIMATION HELPERS ────────────────────────────────────────

def slow_type(element, text, delay=TYPING_DELAY):
    """Type character by character for visual effect."""
    for char in str(text):
        element.send_keys(char)
        time.sleep(delay)


def highlight(driver, element, color="#00a3e0"):
    """Highlight element with glow effect."""
    driver.execute_script(f"""
        arguments[0].style.transition = 'all 0.3s ease';
        arguments[0].style.borderColor = '{color}';
        arguments[0].style.boxShadow = '0 0 12px {color}';
    """, element)
    time.sleep(0.15)


def unhighlight(driver, element):
    """Mark field as filled (green)."""
    driver.execute_script("""
        arguments[0].style.borderColor = '#28a745';
        arguments[0].style.boxShadow = '0 0 6px rgba(40,167,69,0.3)';
        arguments[0].style.background = '#f0fff4';
    """, element)


def scroll_to(driver, element):
    """Smooth scroll to element."""
    driver.execute_script(
        "arguments[0].scrollIntoView({behavior:'smooth',block:'center'});",
        element
    )
    time.sleep(0.3)


def set_status(driver, text, color="#1a1a2e"):
    """Update floating status overlay."""
    safe_text = text.replace("'", "\\'")
    driver.execute_script(f"""
        let o = document.getElementById('agent-status');
        if (!o) {{
            o = document.createElement('div');
            o.id = 'agent-status';
            o.style.cssText = `
                position:fixed; top:60px; right:20px;
                padding:10px 20px; background:{color}; color:white;
                font-family:'Segoe UI',system-ui,sans-serif; font-size:13px;
                font-weight:600; border-radius:8px; z-index:99999;
                box-shadow:0 4px 20px rgba(0,0,0,0.25);
                max-width:420px; transition:all 0.3s ease;
            `;
            document.body.appendChild(o);
        }}
        o.textContent = '{safe_text}';
        o.style.background = '{color}';
    """)


def add_agent_banner(driver):
    """Add branding banner."""
    driver.execute_script("""
        if (document.getElementById('agent-banner')) return;
        let b = document.createElement('div');
        b.id = 'agent-banner';
        b.style.cssText = `
            position:fixed; top:0; left:0; right:0; height:32px;
            background:linear-gradient(135deg,#0d1b2a,#1b2838);
            color:white; font-family:'Segoe UI',system-ui,sans-serif;
            font-size:12px; display:flex; align-items:center;
            justify-content:space-between; padding:0 20px;
            z-index:100000; box-shadow:0 2px 8px rgba(0,0,0,0.3);
        `;
        b.innerHTML = `
            <span>🤖 <b>Warranty Claim Agent</b> — Automated Invoice → Portal Demo</span>
            <span style="opacity:0.7">Powered by Python + Selenium</span>
        `;
        document.body.prepend(b);
        document.body.style.paddingTop = '32px';
    """)


def add_progress_bar(driver, percent, label=""):
    """Add/update progress bar."""
    safe_label = label.replace("'", "\\'")
    driver.execute_script(f"""
        let pb = document.getElementById('progress-bar');
        if (!pb) {{
            pb = document.createElement('div');
            pb.id = 'progress-bar';
            pb.style.cssText = `
                position:fixed; bottom:0; left:0; right:0; height:36px;
                background:#f0f2f5; z-index:99999;
                display:flex; align-items:center; padding:0 20px;
                font-family:'Segoe UI',system-ui,sans-serif; font-size:12px;
                border-top:1px solid #d0d5dd;
            `;
            pb.innerHTML = `
                <div id="pb-fill" style="height:4px;background:#00a3e0;border-radius:2px;transition:width 0.5s ease;position:absolute;top:0;left:0;"></div>
                <span id="pb-label" style="font-weight:600;color:#1a1a2e;"></span>
            `;
            document.body.appendChild(pb);
        }}
        document.getElementById('pb-fill').style.width = '{percent}%';
        document.getElementById('pb-label').textContent = '{safe_label}';
    """)


# ── FILL LOGIC ───────────────────────────────────────────────

def fill_field(driver, field_id, value, status=""):
    """Find field by ID, highlight, type, mark as filled."""
    try:
        el = driver.find_element(By.ID, field_id)
    except Exception:
        try:
            el = driver.find_element(By.NAME, field_id)
        except Exception:
            print(f"    ⚠ Field not found: {field_id}")
            return False

    scroll_to(driver, el)
    if status:
        set_status(driver, status)
    highlight(driver, el)
    el.click()
    el.clear()
    slow_type(el, value)
    time.sleep(FIELD_DELAY)
    unhighlight(driver, el)
    print(f"    ✓ {field_id}: {str(value)[:60]}")
    return True


def select_option(driver, field_id, option_text, status=""):
    """Select dropdown option with animation."""
    try:
        el = driver.find_element(By.ID, field_id)
    except Exception:
        return False

    scroll_to(driver, el)
    if status:
        set_status(driver, status)
    highlight(driver, el)
    select = Select(el)
    for opt in select.options:
        if option_text.lower() in opt.text.lower():
            select.select_by_visible_text(opt.text)
            break
    time.sleep(FIELD_DELAY)
    unhighlight(driver, el)
    print(f"    ✓ {field_id}: {option_text}")
    return True


# ── MAIN DEMO ────────────────────────────────────────────────

def run_demo():
    # Load data
    print("=" * 60)
    print("  AVIATION WARRANTY CLAIM AGENT — DEMO")
    print("=" * 60)

    with open(INVOICE_DATA, "r") as f:
        data = json.load(f)

    meta = data["invoice_metadata"]
    claimant = data["claimant_info"]
    customer = data["customer_info"]
    aircraft = data["aircraft_info"]
    parts = data["failed_parts"]
    labor = data["labor_items"]
    materials = data["material_items"]
    freight = data["freight_items"]
    costs = data["cost_summary"]

    print(f"\n  Invoice: {meta['invoice_number']}")
    print(f"  Aircraft: {aircraft['registration']} ({aircraft['type']})")
    print(f"  Parts: {len(parts)} failed")
    print(f"  Total: ${costs['grand_total']:,.2f}")

    # Launch browser
    print("\n  Launching Chrome...")
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-logging"])

    driver = webdriver.Chrome(options=options)

    try:
        # Open demo portal
        demo_url = f"file:///{DEMO_HTML.replace(os.sep, '/')}"
        driver.get(demo_url)
        time.sleep(2)

        add_agent_banner(driver)
        time.sleep(1)

        os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

        # ── SECTION 1: Claimant Info ─────────────────────────
        print("\n  --- Section 1: Claimant Information ---")
        add_progress_bar(driver, 5, "Step 1/6 — Claimant Information")
        set_status(driver, "📝 Filling Claimant Information...", "#1a1a2e")
        time.sleep(SECTION_DELAY)

        fill_field(driver, "claimant_company", claimant["company_name"],
                   f"Company: {claimant['company_name']}")
        fill_field(driver, "contact_name", customer["contact_name"],
                   f"Contact: {customer['contact_name']}")
        fill_field(driver, "claimant_address", claimant["address"],
                   f"Address: {claimant['address']}")
        fill_field(driver, "claimant_phone", claimant["phone"],
                   f"Phone: {claimant['phone']}")
        fill_field(driver, "claimant_email", customer["email"],
                   f"Email: {customer['email']}")
        fill_field(driver, "invoice_number", meta["invoice_number"],
                   f"Invoice: {meta['invoice_number']}")
        fill_field(driver, "claim_date", "02/10/2026", "Claim Date: 02/10/2026")
        fill_field(driver, "customer_company", customer["company_name"],
                   f"Customer: {customer['company_name']}")

        driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "demo_01_claimant.png"))

        # ── SECTION 2: Aircraft Info ─────────────────────────
        print("\n  --- Section 2: Aircraft Information ---")
        add_progress_bar(driver, 20, "Step 2/6 — Aircraft Details")
        set_status(driver, "✈️ Filling Aircraft Details...", "#16213e")
        time.sleep(SECTION_DELAY)

        fill_field(driver, "aircraft_registration", aircraft["registration"],
                   f"Registration: {aircraft['registration']}")
        fill_field(driver, "aircraft_type", aircraft["type"],
                   f"Type: {aircraft['type']}")
        fill_field(driver, "aircraft_msn", str(aircraft["msn"]),
                   f"MSN: {aircraft['msn']}")
        fill_field(driver, "total_airframe_hours", str(aircraft["total_time"]),
                   f"Total Time: {aircraft['total_time']} hours")
        fill_field(driver, "total_cycles", str(aircraft["total_cycles"]),
                   f"Total Cycles: {aircraft['total_cycles']}")
        select_option(driver, "operator_type", "Part 135",
                      "Operator: Part 135 (Charter)")

        driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "demo_02_aircraft.png"))

        # ── SECTION 3: Failed Parts ──────────────────────────
        print("\n  --- Section 3: Failed Parts ---")
        add_progress_bar(driver, 35, "Step 3/6 — Failed Parts")

        for idx, part in enumerate(parts):
            set_status(driver, f"⚠️ Part {idx+1}: {part['description']}", "#8b1a1a")
            time.sleep(SECTION_DELAY)

            fill_field(driver, f"part_number_{idx}", part["part_number"],
                       f"P/N: {part['part_number']}")
            fill_field(driver, f"serial_number_{idx}", part["serial_number"],
                       f"S/N: {part['serial_number']}")
            fill_field(driver, f"description_{idx}", part["description"],
                       f"Description: {part['description'][:40]}")

            # Format dates to MM/DD/YYYY
            install_date = part.get("installation_date", "")
            removal_date = part.get("removal_date", "")
            if install_date and "-" in install_date:
                y, m, d = install_date.split("-")
                install_date = f"{m}/{d}/{y}"
            if removal_date and "-" in removal_date:
                y, m, d = removal_date.split("-")
                removal_date = f"{m}/{d}/{y}"

            fill_field(driver, f"install_date_{idx}", install_date,
                       f"Installed: {install_date}")
            fill_field(driver, f"removal_date_{idx}", removal_date,
                       f"Removed: {removal_date}")
            fill_field(driver, f"hours_{idx}", str(part.get("hours_since_install", "")),
                       f"Hours: {part.get('hours_since_install', '')}")
            fill_field(driver, f"cycles_{idx}", str(part.get("cycles_since_install", "")),
                       f"Cycles: {part.get('cycles_since_install', '')}")
            fill_field(driver, f"position_{idx}", part.get("position", ""),
                       f"Position: {part.get('position', '')}")

            select_option(driver, f"warranty_status_{idx}", "In Warranty",
                          "Warranty: In Warranty ✓")

            fill_field(driver, f"failure_desc_{idx}", part.get("failure_description", ""),
                       f"Failure: {part.get('failure_description', '')[:40]}...")

            ts_text = part.get("troubleshooting_full", "")
            if ts_text:
                fill_field(driver, f"troubleshooting_{idx}", ts_text,
                           "Filling troubleshooting steps...")

        driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "demo_03_parts.png"))

        # ── SECTION 4: Labor ─────────────────────────────────
        print("\n  --- Section 4: Labor ---")
        add_progress_bar(driver, 60, "Step 4/6 — Labor & Materials")
        set_status(driver, "🔧 Filling Labor Details...", "#2c3e6b")
        time.sleep(SECTION_DELAY)

        for idx, item in enumerate(labor):
            fill_field(driver, f"labor_desc_{idx}", item["description"],
                       f"Labor: {item['description'][:40]}")
            fill_field(driver, f"labor_tech_{idx}", item.get("technician", ""))
            fill_field(driver, f"labor_license_{idx}", item.get("license", ""))
            fill_field(driver, f"labor_date_{idx}", item.get("date", ""))
            fill_field(driver, f"labor_hours_{idx}", str(item.get("hours", "")))
            fill_field(driver, f"labor_rate_{idx}", f"${item.get('rate', 0):.2f}/hr")
            fill_field(driver, f"labor_total_{idx}", f"${item.get('total', 0):.2f}")

        # Materials
        set_status(driver, "📦 Filling Materials...", "#2c3e6b")
        time.sleep(0.5)

        for idx, item in enumerate(materials):
            fill_field(driver, f"material_desc_{idx}", item["description"],
                       f"Material: {item['description'][:40]}")
            fill_field(driver, f"material_qty_{idx}", item.get("quantity", ""))
            fill_field(driver, f"material_cost_{idx}", f"${item.get('unit_cost', 0):.2f}")
            fill_field(driver, f"material_total_{idx}", f"${item.get('total', 0):.2f}")

        driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "demo_04_labor.png"))

        # ── SECTION 5: Freight ───────────────────────────────
        print("\n  --- Section 5: Freight ---")
        add_progress_bar(driver, 80, "Step 5/6 — Freight & Costs")

        if freight:
            fr = freight[0]
            set_status(driver, "🚚 Filling Freight Details...", "#2c3e6b")
            fill_field(driver, "freight_desc_0", fr.get("description", ""))
            fill_field(driver, "freight_carrier", fr.get("carrier", ""))
            fill_field(driver, "freight_cost_0", f"${fr.get('cost', 0):.2f}")
            fill_field(driver, "freight_tracking", fr.get("tracking", ""))

        # Cost summary
        set_status(driver, "💰 Computing Cost Summary...", "#1a1a2e")
        time.sleep(0.5)
        fill_field(driver, "cost_labor_total", f"${costs['labor_total']:,.2f}",
                   f"Labor Total: ${costs['labor_total']:,.2f}")
        fill_field(driver, "cost_materials_total", f"${costs['materials_total']:,.2f}",
                   f"Materials: ${costs['materials_total']:,.2f}")
        fill_field(driver, "cost_freight_total", f"${costs['freight_total']:,.2f}",
                   f"Freight: ${costs['freight_total']:,.2f}")
        fill_field(driver, "cost_tax", f"${costs['tax']:,.2f}",
                   f"Tax: ${costs['tax']:,.2f}")
        fill_field(driver, "cost_grand_total", f"${costs['grand_total']:,.2f}",
                   f"GRAND TOTAL: ${costs['grand_total']:,.2f}")

        driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "demo_05_costs.png"))

        # ── FINAL ────────────────────────────────────────────
        print("\n  --- Final Review ---")
        add_progress_bar(driver, 100, "✅ Complete — All fields filled from invoice PDF")
        set_status(driver, "✅ Warranty claim form auto-filled successfully!", "#28a745")
        time.sleep(2)

        # Scroll through for recording
        driver.execute_script("window.scrollTo({top:0,behavior:'smooth'});")
        time.sleep(1.5)

        scroll_height = driver.execute_script("return document.body.scrollHeight")
        for pos in range(0, scroll_height, 250):
            driver.execute_script(f"window.scrollTo({{top:{pos},behavior:'smooth'}});")
            time.sleep(0.4)

        driver.execute_script("window.scrollTo({top:0,behavior:'smooth'});")
        time.sleep(1)

        driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "demo_06_final.png"))

        # ── SUMMARY ──────────────────────────────────────────
        total_fields = 0
        for el in driver.find_elements(By.TAG_NAME, "input"):
            if el.get_attribute("value"):
                total_fields += 1
        for el in driver.find_elements(By.TAG_NAME, "textarea"):
            if el.get_attribute("value"):
                total_fields += 1

        print(f"\n{'=' * 60}")
        print(f"  DEMO COMPLETE")
        print(f"{'=' * 60}")
        print(f"  Total fields filled: {total_fields}")
        print(f"  Screenshots: {SCREENSHOTS_DIR}")
        print(f"{'=' * 60}")

        print("\n  Browser open for recording.")
        print("  Will auto-close in 30 seconds (or close browser manually)...")
        time.sleep(30)

    except Exception as e:
        print(f"\n  ERROR: {e}")
        import traceback
        traceback.print_exc()
        time.sleep(10)
    finally:
        try:
            driver.quit()
        except Exception:
            pass
        print("  Browser closed.")


if __name__ == "__main__":
    run_demo()
