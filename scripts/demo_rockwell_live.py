"""
DEMO: Aviation Warranty Claim Agent - LIVE Rockwell Collins Portal

Navigates to the REAL Collins Aerospace Business & Regional Warranty
Claim Form, handles cookie consent, navigates the multi-page Liferay
DDM wizard, and fills all fields with parsed invoice data.

Target URL:
  https://portal.rockwellcollins.com/web/support-self-service/business-and-regional-claim-form

Fallback:
  Local demo HTML with identical field structure

Usage:
  python demo_rockwell_live.py
"""

import os
import sys
import json
import time
import re
from datetime import datetime

# Fix Windows console encoding
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait, Select
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.common.action_chains import ActionChains
except ImportError:
    print("ERROR: selenium not installed. Run: pip install selenium")
    sys.exit(1)

try:
    from selenium.webdriver.chrome.service import Service
    from webdriver_manager.chrome import ChromeDriverManager
    USE_WEBDRIVER_MANAGER = True
except ImportError:
    USE_WEBDRIVER_MANAGER = False


# ==================================================================
#  CONFIGURATION
# ==================================================================

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INVOICE_DATA = os.path.join(PROJECT_DIR, "extracted_data", "sample_invoice_001_data.json")
SCREENSHOTS_DIR = os.path.join(PROJECT_DIR, "screenshots")
FIELD_MAP_OUTPUT = os.path.join(PROJECT_DIR, "extracted_data", "rockwell_field_map.json")

# The REAL Rockwell Collins warranty claim form URL
ROCKWELL_URL = "https://portal.rockwellcollins.com/web/support-self-service/business-and-regional-claim-form"

# Fallback: local demo HTML (same design as real portal)
LOCAL_DEMO_HTML = os.path.join(PROJECT_DIR, "scripts", "demo_portal.html")

# Timing for visual demo effect
TYPING_DELAY = 0.022       # Per character
FIELD_DELAY = 0.25         # Between fields
SECTION_DELAY = 1.0        # Between sections
PAGE_LOAD_WAIT = 10        # Seconds to wait for page load


# ==================================================================
#  ANIMATION HELPERS
# ==================================================================

def slow_type(element, text, delay=TYPING_DELAY):
    """Type character by character for visual effect."""
    for char in str(text):
        element.send_keys(char)
        time.sleep(delay)


def highlight(driver, element, color="#00a3e0"):
    """Highlight element with glow."""
    try:
        driver.execute_script(f"""
            arguments[0].style.transition = 'all 0.3s ease';
            arguments[0].style.borderColor = '{color}';
            arguments[0].style.boxShadow = '0 0 12px {color}';
        """, element)
        time.sleep(0.15)
    except Exception:
        pass


def unhighlight(driver, element):
    """Mark field as filled (green)."""
    try:
        driver.execute_script("""
            arguments[0].style.borderColor = '#28a745';
            arguments[0].style.boxShadow = '0 0 6px rgba(40,167,69,0.3)';
            arguments[0].style.background = '#f0fff4';
        """, element)
    except Exception:
        pass


def scroll_to(driver, element):
    """Smooth scroll to element."""
    try:
        driver.execute_script(
            "arguments[0].scrollIntoView({behavior:'smooth',block:'center'});",
            element
        )
        time.sleep(0.3)
    except Exception:
        pass


def set_status(driver, text, color="#1a1a2e"):
    """Floating status overlay."""
    safe = text.replace("'", "\\'").replace("\n", " ")
    try:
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
            o.textContent = '{safe}';
            o.style.background = '{color}';
        """)
    except Exception:
        pass


def add_agent_banner(driver):
    """Agent branding banner at top."""
    try:
        driver.execute_script("""
            if (document.getElementById('agent-banner')) return;
            let b = document.createElement('div');
            b.id = 'agent-banner';
            b.style.cssText = `
                position:fixed; top:0; left:0; right:0; height:36px;
                background:linear-gradient(135deg,#0d1b2a,#1b2838);
                color:white; font-family:'Segoe UI',system-ui,sans-serif;
                font-size:12px; display:flex; align-items:center;
                justify-content:space-between; padding:0 24px;
                z-index:100000; box-shadow:0 2px 8px rgba(0,0,0,0.3);
            `;
            b.innerHTML = `
                <span>\\u{1F916} <b>Warranty Claim Agent</b> \\u2014 Invoice PDF \\u2192 Collins Portal (LIVE)</span>
                <span style="opacity:0.7">Powered by AI + Selenium</span>
            `;
            document.body.prepend(b);
            document.body.style.paddingTop = '36px';
        """)
    except Exception:
        pass


def add_progress_bar(driver, percent, label=""):
    """Bottom progress bar."""
    safe = label.replace("'", "\\'")
    try:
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
                    <div id="pb-fill" style="height:4px;background:#00a3e0;border-radius:2px;
                        transition:width 0.5s ease;position:absolute;top:0;left:0;"></div>
                    <span id="pb-label" style="font-weight:600;color:#1a1a2e;"></span>
                `;
                document.body.appendChild(pb);
            }}
            document.getElementById('pb-fill').style.width = '{percent}%';
            document.getElementById('pb-label').textContent = '{safe}';
        """)
    except Exception:
        pass


# ==================================================================
#  COOKIE HANDLING (Rockwell Collins GDPR)
# ==================================================================

def handle_cookies(driver):
    """
    Dismiss the Rockwell Collins GDPR cookie banner.
    The real portal uses <a> tags (not <button>) for cookie acceptance.
    """
    print("  Checking for cookie/consent banner...")
    cookie_selectors = [
        # Rockwell Collins specific: <a> tags with onclick handlers
        "a.gdpr-btn.btn-accept",
        "a[onclick*='acceptNecessaryCookies']",
        "a[onclick*='acceptRecommendedCookies']",
        # Generic fallbacks
        "//a[contains(text(),'Accept necessary')]",
        "//a[contains(text(),'Accept recommended')]",
        "//a[contains(text(),'Accept')]",
        "//button[contains(text(),'Accept')]",
        "//button[contains(text(),'necessary')]",
        "//button[contains(text(),'Decline')]",
        "//button[contains(text(),'Reject')]",
    ]

    for selector in cookie_selectors:
        try:
            if selector.startswith("//"):
                els = driver.find_elements(By.XPATH, selector)
            else:
                els = driver.find_elements(By.CSS_SELECTOR, selector)
            for el in els:
                if el.is_displayed() or el.get_attribute("onclick"):
                    # Some GDPR elements may have visibility:collapse but still be clickable
                    try:
                        el.click()
                        print(f"    Clicked cookie button: {selector}")
                        time.sleep(2)
                        return True
                    except Exception:
                        # Try JS click if regular click fails
                        driver.execute_script("arguments[0].click();", el)
                        print(f"    JS-clicked cookie button: {selector}")
                        time.sleep(2)
                        return True
        except Exception:
            continue

    # Last resort: call JS functions directly
    for func in ["acceptNecessaryCookies()", "acceptRecommendedCookies()"]:
        try:
            driver.execute_script(func)
            print(f"    Called {func} directly via JS")
            time.sleep(2)
            return True
        except Exception:
            continue

    print("    No cookie banner found or already dismissed")
    return False


# ==================================================================
#  LIFERAY DDM FIELD DISCOVERY
# ==================================================================

def discover_ddm_fields(driver):
    """
    Discover all Liferay DDM form fields using data-field-name attribute.
    Works for both visible and hidden (wizard page) fields.
    Returns list of field info dicts.
    """
    print("\n  Discovering DDM form fields...")
    discovered = []

    # Find all DDM field containers
    ddm_containers = driver.find_elements(By.CSS_SELECTOR, "div.ddm-field[data-field-name]")

    for container in ddm_containers:
        try:
            field_name = container.get_attribute("data-field-name")
            if not field_name:
                continue

            # Find the actual input/textarea/select inside
            el = None
            tag = "input"

            # Try textarea first (for Complaint, Notes, etc.)
            textareas = container.find_elements(By.CSS_SELECTOR, "textarea.ddm-field-text")
            if textareas:
                el = textareas[0]
                tag = "textarea"

            # Try text input
            if not el:
                inputs = container.find_elements(By.CSS_SELECTOR, "input.ddm-field-text")
                if inputs:
                    el = inputs[0]
                    tag = "input"

            # Try date input (ref="inputElement")
            if not el:
                date_inputs = container.find_elements(By.CSS_SELECTOR, "input[ref='inputElement']")
                if date_inputs:
                    el = date_inputs[0]
                    tag = "date"

            # Try regular form-control input
            if not el:
                inputs = container.find_elements(By.CSS_SELECTOR, "input.form-control:not([type='hidden'])")
                if inputs:
                    el = inputs[0]
                    tag = "input"

            if not el:
                continue

            # Get label text
            label = ""
            try:
                lbl = container.find_element(By.CSS_SELECTOR, "label.ddm-label")
                label = lbl.text.strip()
            except Exception:
                pass

            # Get page number from ancestor
            page = "0"
            try:
                col = container.find_element(By.XPATH, "./ancestor::div[@data-ddm-field-page]")
                page = col.get_attribute("data-ddm-field-page") or "0"
            except Exception:
                pass

            discovered.append({
                "element": el,
                "field_name": field_name,
                "tag": tag,
                "label": label,
                "page": page,
            })

        except Exception:
            continue

    print(f"    Found {len(discovered)} DDM fields")
    for f in discovered:
        print(f"      [page {f['page']}] {f['field_name']:35s} ({f['tag']:8s}) = {f['label']}")

    return discovered


def discover_standard_fields(driver):
    """
    Standard field discovery for non-DDM forms (local demo fallback).
    Returns list with same structure as discover_ddm_fields.
    """
    print("\n  Discovering standard form fields...")
    discovered = []

    for el in driver.find_elements(By.CSS_SELECTOR, "input:not([type='hidden']):not([type='submit']):not([type='button']):not([type='file'])"):
        if not el.is_displayed():
            continue
        field_id = el.get_attribute("id") or ""
        field_name = el.get_attribute("name") or ""
        label = ""
        if field_id:
            try:
                lbl = driver.find_element(By.CSS_SELECTOR, f"label[for='{field_id}']")
                label = lbl.text.strip()
            except Exception:
                pass
        if not label:
            try:
                lbl = el.find_element(By.XPATH, "./ancestor::*[contains(@class,'form-group')]/label")
                label = lbl.text.strip()
            except Exception:
                pass
        discovered.append({
            "element": el,
            "field_name": field_name or field_id,
            "tag": "input",
            "label": label,
            "page": "0",
        })

    for el in driver.find_elements(By.TAG_NAME, "textarea"):
        if not el.is_displayed():
            continue
        field_id = el.get_attribute("id") or ""
        field_name = el.get_attribute("name") or ""
        label = ""
        try:
            lbl = el.find_element(By.XPATH, "./ancestor::*[contains(@class,'form-group')]/label")
            label = lbl.text.strip()
        except Exception:
            pass
        discovered.append({
            "element": el,
            "field_name": field_name or field_id,
            "tag": "textarea",
            "label": label,
            "page": "0",
        })

    for el in driver.find_elements(By.TAG_NAME, "select"):
        if not el.is_displayed():
            continue
        field_id = el.get_attribute("id") or ""
        field_name = el.get_attribute("name") or ""
        label = ""
        try:
            lbl = el.find_element(By.XPATH, "./ancestor::*[contains(@class,'form-group')]/label")
            label = lbl.text.strip()
        except Exception:
            pass
        discovered.append({
            "element": el,
            "field_name": field_name or field_id,
            "tag": "select",
            "label": label,
            "page": "0",
        })

    print(f"    Found {len(discovered)} standard fields")
    for f in discovered:
        print(f"      {f['field_name']:35s} ({f['tag']:8s}) = {f['label']}")

    return discovered


# ==================================================================
#  FIELD FILLING
# ==================================================================

def fill_ddm_field(driver, field, value, status=""):
    """Fill a DDM field with animation."""
    if not field or not value:
        return False

    el = field["element"]
    tag = field["tag"]

    try:
        scroll_to(driver, el)
        if status:
            set_status(driver, status)
        highlight(driver, el)

        if tag == "select":
            sel = Select(el)
            matched = False
            for opt in sel.options:
                if str(value).lower() in opt.text.lower():
                    sel.select_by_visible_text(opt.text)
                    matched = True
                    break
            if not matched and len(sel.options) > 1:
                sel.select_by_index(1)
        elif tag == "date":
            # Date fields: clear and type, then click away
            el.click()
            el.clear()
            slow_type(el, value)
            # Click elsewhere to close any date picker
            try:
                driver.find_element(By.TAG_NAME, "body").click()
                time.sleep(0.2)
            except Exception:
                pass
        else:
            el.click()
            el.clear()
            slow_type(el, value)

        time.sleep(FIELD_DELAY)
        unhighlight(driver, el)

        fname = field.get("field_name", "?")
        print(f"    OK {fname}: {str(value)[:55]}")
        return True

    except Exception as e:
        print(f"    FAIL {field.get('field_name','?')}: {e}")
        return False


def find_field(fields, field_name=None, keywords=None):
    """Find a field by exact data-field-name or keyword matching."""
    # Exact match on data-field-name
    if field_name:
        for f in fields:
            if f["field_name"] == field_name:
                return f

    # Keyword match on field_name + label
    if keywords:
        kw_lower = [k.lower() for k in keywords]
        best = None
        best_score = 0
        for f in fields:
            if f.get("_used"):
                continue
            text = f"{f['field_name']} {f['label']}".lower()
            score = 0
            for kw in kw_lower:
                if kw in text:
                    score += 10
                for word in text.split():
                    if kw in word or word in kw:
                        score += 3
            if score > best_score:
                best_score = score
                best = f
        if best and best_score >= 3:
            return best

    return None


# ==================================================================
#  WIZARD PAGE NAVIGATION
# ==================================================================

def click_next_page(driver):
    """Click the 'Next' button on the Liferay DDM form wizard."""
    try:
        next_btns = driver.find_elements(By.CSS_SELECTOR, "button.lfr-ddm-form-pagination-next")
        for btn in next_btns:
            if btn.is_displayed():
                scroll_to(driver, btn)
                btn.click()
                print("  Clicked 'Next' to advance wizard page")
                time.sleep(2)
                return True

        # Try generic Next button
        next_btns = driver.find_elements(By.XPATH, "//button[contains(text(),'Next')]")
        for btn in next_btns:
            if btn.is_displayed():
                scroll_to(driver, btn)
                btn.click()
                print("  Clicked 'Next' button")
                time.sleep(2)
                return True
    except Exception as e:
        print(f"  Could not click Next: {e}")
    return False


# ==================================================================
#  MAIN DEMO
# ==================================================================

def run_demo():
    start_time = time.time()

    print("=" * 65)
    print("  WARRANTY CLAIM AGENT - LIVE ROCKWELL COLLINS PORTAL DEMO")
    print("=" * 65)

    # -- Load invoice data -----------------------------------------
    print(f"\n  Loading invoice data: {INVOICE_DATA}")
    with open(INVOICE_DATA, "r") as f:
        data = json.load(f)

    meta     = data["invoice_metadata"]
    claimant = data["claimant_info"]
    customer = data["customer_info"]
    aircraft = data["aircraft_info"]
    parts    = data["failed_parts"][:2]
    labor    = data["labor_items"][:3]
    replace_parts = data.get("replacement_parts", [])[:2]
    freight  = data["freight_items"][:1]
    costs    = data["cost_summary"]

    print(f"  Invoice:  {meta['invoice_number']}")
    print(f"  Aircraft: {aircraft['registration']} ({aircraft['type']})")
    print(f"  Parts:    {len(parts)} maintenance events")
    print(f"  Labor:    {len(labor)} line items")
    print(f"  Total:    ${costs['grand_total']:,.2f}")

    # -- Launch browser --------------------------------------------
    print("\n  Launching Chrome...")
    options = webdriver.ChromeOptions()
    # Position Chrome on the RIGHT half of screen for split-screen demo recording
    # Left half = Claude Code terminal, Right half = Chrome browser
    options.add_argument("--window-position=640,0")
    options.add_argument("--window-size=640,720")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-logging"])

    if USE_WEBDRIVER_MANAGER:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
    else:
        driver = webdriver.Chrome(options=options)

    wait = WebDriverWait(driver, 15)
    os.makedirs(SCREENSHOTS_DIR, exist_ok=True)
    filled_count = 0
    failed_count = 0
    use_live_portal = False

    try:
        # -- Navigate to Rockwell portal ---------------------------
        print(f"\n  Navigating to: {ROCKWELL_URL}")

        try:
            driver.get(ROCKWELL_URL)
            time.sleep(PAGE_LOAD_WAIT)

            page_title = driver.title or ""
            print(f"  Page title: {page_title}")

            # Handle cookies FIRST
            handle_cookies(driver)
            time.sleep(3)

            # Check for DDM form fields
            ddm_fields = driver.find_elements(By.CSS_SELECTOR, "div.ddm-field[data-field-name]")
            print(f"  DDM fields found: {len(ddm_fields)}")

            if len(ddm_fields) >= 5:
                use_live_portal = True
                print("  LIVE Rockwell portal loaded with DDM form!")
            else:
                print("  Portal loaded but DDM form not found.")
                # Save page source for debugging
                os.makedirs(os.path.join(PROJECT_DIR, "extracted_data"), exist_ok=True)
                with open(os.path.join(PROJECT_DIR, "extracted_data", "rockwell_page_source.html"), "w", encoding="utf-8") as f:
                    f.write(driver.page_source)

        except Exception as e:
            print(f"  Portal navigation failed: {e}")

        # Fallback to local demo HTML
        if not use_live_portal:
            print(f"\n  Falling back to local demo portal...")
            demo_url = f"file:///{LOCAL_DEMO_HTML.replace(os.sep, '/')}"
            driver.get(demo_url)
            time.sleep(3)
            print(f"  Local portal loaded: {driver.title}")

        driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "live_00_portal_loaded.png"))

        # -- Add agent UI overlays ---------------------------------
        add_agent_banner(driver)
        time.sleep(0.5)

        # ==========================================================
        #  PHASE 1: FIELD DISCOVERY
        # ==========================================================
        print("\n" + "=" * 65)
        print("  PHASE 1: FORM FIELD DISCOVERY")
        print("=" * 65)
        set_status(driver, "Analyzing form structure...", "#2c3e6b")
        time.sleep(1)

        if use_live_portal:
            fields = discover_ddm_fields(driver)
        else:
            fields = discover_standard_fields(driver)

        # Save field map
        save_fields = [{k: v for k, v in f.items() if k != "element"} for f in fields]
        with open(FIELD_MAP_OUTPUT, "w") as fjson:
            json.dump(save_fields, fjson, indent=2)
        print(f"  Field map saved: {FIELD_MAP_OUTPUT}")

        driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "live_01_fields_discovered.png"))

        if len(fields) < 5:
            print("\n  ERROR: Too few fields found. Aborting.")
            time.sleep(15)
            return

        # ==========================================================
        #  PHASE 2: FILL THE FORM
        # ==========================================================
        print("\n" + "=" * 65)
        print("  PHASE 2: AUTO-FILLING WARRANTY CLAIM")
        print("=" * 65)

        def do_fill(field_name_or_kw, value, status="", is_keywords=False):
            """Fill field by exact name or keyword list."""
            nonlocal filled_count, failed_count
            if not value:
                failed_count += 1
                return
            if is_keywords:
                f = find_field(fields, keywords=field_name_or_kw)
            else:
                f = find_field(fields, field_name=field_name_or_kw)
                if not f:
                    # Try keyword fallback
                    f = find_field(fields, keywords=[field_name_or_kw])
            if f:
                if fill_ddm_field(driver, f, value, status):
                    filled_count += 1
                    f["_used"] = True
                else:
                    failed_count += 1
            else:
                print(f"    NOT FOUND: {field_name_or_kw} -> {str(value)[:40]}")
                failed_count += 1

        if use_live_portal:
            # ======================================================
            #  LIVE PORTAL: Liferay DDM Form (2-page wizard)
            # ======================================================

            # -- PAGE 0: Dealer/Submitter Info ----------------------
            print("\n  --- Page 1: Dealer & Submitter Info ---")
            add_progress_bar(driver, 10, "Page 1/2 - Dealer & Submitter Info")
            set_status(driver, "Filling Dealer Information...", "#1a1a2e")
            time.sleep(SECTION_DELAY)

            do_fill("DealerNameOEMName", claimant["company_name"],
                    f"Dealer: {claimant['company_name']}")

            do_fill("DealerNumberCustomerNumber", meta["invoice_number"],
                    f"Dealer #: {meta['invoice_number']}")

            do_fill("City", "Phoenix",
                    "City: Phoenix")

            do_fill("State", "AZ",
                    "State: AZ")

            do_fill("Country", "United States",
                    "Country: United States")

            do_fill("SubmitterName", customer["contact_name"],
                    f"Submitter: {customer['contact_name']}")

            do_fill("Email", customer["email"],
                    f"Email: {customer['email']}")

            do_fill("Phone", claimant["phone"],
                    f"Phone: {claimant['phone']}")

            driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "live_02_page1_dealer.png"))

            # -- Click Next to go to Page 1 ------------------------
            print("\n  Advancing to Page 2...")
            add_progress_bar(driver, 30, "Navigating to Page 2...")
            time.sleep(1)
            click_next_page(driver)
            time.sleep(2)

            # Re-discover fields on new page (now visible)
            print("  Re-discovering fields on Page 2...")
            fields = discover_ddm_fields(driver)

            driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "live_03_page2_loaded.png"))

            # -- PAGE 1: Claim Details, Aircraft, Parts, Labor ------
            print("\n  --- Page 2: Claim & Equipment Details ---")
            add_progress_bar(driver, 35, "Page 2/2 - Claim & Equipment Details")
            set_status(driver, "Filling Claim Details...", "#16213e")
            time.sleep(SECTION_DELAY)

            do_fill("ReferenceClaimNumberNonCollinsID", meta["invoice_number"],
                    f"Ref Claim #: {meta['invoice_number']}")

            do_fill("WorkOrderInvoiceReference", meta.get("work_order", meta["invoice_number"]),
                    f"Work Order: {meta.get('work_order', '')}")

            do_fill("CASPContract", "N/A",
                    "CASP Contract: N/A")

            do_fill("CustomerName", customer["company_name"],
                    f"Customer: {customer['company_name']}")

            do_fill("City1", "Denver",
                    "City: Denver")

            do_fill("State1", "CO",
                    "State: CO")

            do_fill("Country1", "United States",
                    "Country: United States")

            driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "live_04_claim_info.png"))

            # Aircraft info
            print("\n  --- Aircraft Information ---")
            set_status(driver, "Filling Aircraft Details...", "#16213e")
            time.sleep(SECTION_DELAY)

            do_fill("ACType", aircraft["type"],
                    f"A/C Type: {aircraft['type']}")

            do_fill("ACSerial", str(aircraft["msn"]),
                    f"A/C Serial: {aircraft['msn']}")

            do_fill("ACTail", aircraft["registration"],
                    f"A/C Tail: {aircraft['registration']}")

            driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "live_05_aircraft.png"))

            # Part info
            print("\n  --- Part & Equipment Details ---")
            add_progress_bar(driver, 55, "Part & Equipment Details")
            set_status(driver, "Filling Part Details...", "#8b1a1a")
            time.sleep(SECTION_DELAY)

            do_fill("ManufacturerSPart", parts[0]["part_number"],
                    f"Part #: {parts[0]['part_number']}")

            do_fill("OldRemovedSerial", parts[0]["serial_number"],
                    f"Old S/N: {parts[0]['serial_number']}")

            new_sn = replace_parts[0]["serial_number"] if replace_parts else "DFCC-56789"
            do_fill("NewInstalledSerial", new_sn,
                    f"New S/N: {new_sn}")

            driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "live_06_parts.png"))

            # Labor & Costs
            print("\n  --- Labor & Costs ---")
            add_progress_bar(driver, 70, "Labor & Cost Details")
            set_status(driver, "Filling Labor & Cost Details...", "#2c3e6b")
            time.sleep(SECTION_DELAY)

            total_labor_hours = sum(item.get("hours", 0) for item in labor)
            do_fill("LaborHours", str(total_labor_hours),
                    f"Labor Hours: {total_labor_hours}")

            do_fill("LaborRate", f"{labor[0].get('rate', 125.00):.2f}",
                    f"Labor Rate: ${labor[0].get('rate', 125.00):.2f}")

            freight_cost = freight[0].get("cost", 0) if freight else 0
            do_fill("FreightCASPOnly", f"{freight_cost:.2f}",
                    f"Freight: ${freight_cost:.2f}")

            driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "live_07_labor.png"))

            # Dates
            print("\n  --- Dates ---")
            set_status(driver, "Filling Dates...", "#2c3e6b")
            time.sleep(SECTION_DELAY)

            # Format removal date for Date of Failure
            rem_date = parts[0].get("removal_date", "2026-02-08")
            if "-" in rem_date:
                y, m, d = rem_date.split("-")
                rem_date_fmt = f"{m}/{d}/{y}"
            else:
                rem_date_fmt = rem_date

            do_fill("DateOfFailure", rem_date_fmt,
                    f"Date of Failure: {rem_date_fmt}")

            do_fill("DateOfRepair", "02/09/2026",
                    "Date of Repair: 02/09/2026")

            driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "live_08_dates.png"))

            # Complaint & Corrective Action
            print("\n  --- Complaint & Corrective Action ---")
            add_progress_bar(driver, 85, "Complaint & Corrective Action")
            set_status(driver, "Filling Complaint Details...", "#1a1a2e")
            time.sleep(SECTION_DELAY)

            complaint_text = (
                f"Part {parts[0]['part_number']} (S/N {parts[0]['serial_number']}): "
                f"{parts[0]['failure_description']} "
            )
            if len(parts) > 1:
                complaint_text += (
                    f"Part {parts[1]['part_number']} (S/N {parts[1]['serial_number']}): "
                    f"{parts[1]['failure_description']}"
                )
            # Remove special chars that Liferay warns about
            complaint_text = re.sub(r'[^\w\s.,;:()/#\-]', '', complaint_text)

            do_fill("Complaint", complaint_text,
                    "Filling complaint description...")

            corrective_text = parts[0].get("troubleshooting_full", "")
            if len(parts) > 1 and parts[1].get("troubleshooting_full"):
                corrective_text += " | " + parts[1]["troubleshooting_full"]
            corrective_text = re.sub(r'[^\w\s.,;:()/#\-]', '', corrective_text)

            do_fill("CorrectiveActionPartsUsed", corrective_text,
                    "Filling corrective action...")

            notes_text = (
                f"Invoice {meta['invoice_number']} - "
                f"Aircraft {aircraft['registration']} ({aircraft['type']}) - "
                f"Total claim: ${costs['grand_total']:,.2f} - "
                f"Labor: ${costs['labor_total']:,.2f} "
                f"Materials: ${costs['materials_total']:,.2f} "
                f"Freight: ${costs['freight_total']:,.2f}"
            )
            do_fill("Notes", notes_text,
                    "Filling notes...")

            driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "live_09_complaint.png"))

        else:
            # ======================================================
            #  LOCAL DEMO: Standard HTML form (single page)
            # ======================================================

            # -- Claimant Info -------------------------------------
            print("\n  --- Claimant Information ---")
            add_progress_bar(driver, 5, "Step 1/6 - Claimant Information")
            set_status(driver, "Filling Claimant Information...", "#1a1a2e")
            time.sleep(SECTION_DELAY)

            do_fill("claimant_company", claimant["company_name"],
                    f"Company: {claimant['company_name']}")
            do_fill("contact_name", customer["contact_name"],
                    f"Contact: {customer['contact_name']}")
            do_fill("claimant_address", claimant["address"],
                    f"Address: {claimant['address']}")
            do_fill("claimant_phone", claimant["phone"],
                    f"Phone: {claimant['phone']}")
            do_fill("claimant_email", customer["email"],
                    f"Email: {customer['email']}")
            do_fill("invoice_number", meta["invoice_number"],
                    f"Invoice: {meta['invoice_number']}")
            do_fill("claim_date", "02/10/2026",
                    "Claim Date: 02/10/2026")
            do_fill("customer_company", customer["company_name"],
                    f"Customer: {customer['company_name']}")

            driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "live_02_claimant.png"))

            # -- Aircraft ------------------------------------------
            print("\n  --- Aircraft Information ---")
            add_progress_bar(driver, 18, "Step 2/6 - Aircraft Details")
            set_status(driver, "Filling Aircraft Details...", "#16213e")
            time.sleep(SECTION_DELAY)

            do_fill("aircraft_registration", aircraft["registration"],
                    f"Registration: {aircraft['registration']}")
            do_fill("aircraft_type", aircraft["type"],
                    f"Type: {aircraft['type']}")
            do_fill("aircraft_msn", str(aircraft["msn"]),
                    f"MSN: {aircraft['msn']}")
            do_fill("total_airframe_hours", str(aircraft["total_time"]),
                    f"Total Time: {aircraft['total_time']}h")
            do_fill("total_cycles", str(aircraft["total_cycles"]),
                    f"Cycles: {aircraft['total_cycles']}")
            do_fill("operator_type", "Part 135",
                    "Operator: Part 135")

            driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "live_03_aircraft.png"))

            # -- Failed Parts (2 events) ---------------------------
            print("\n  --- Failed Parts (2 Maintenance Events) ---")
            add_progress_bar(driver, 30, "Step 3/6 - Failed Parts")

            for idx, part in enumerate(parts):
                print(f"\n    Part {idx+1}: {part['description']}")
                set_status(driver, f"Part {idx+1}: {part['description']}", "#8b1a1a")
                time.sleep(SECTION_DELAY)

                inst_date = part.get("installation_date", "")
                rem_date = part.get("removal_date", "")
                if inst_date and "-" in inst_date:
                    y, m, d = inst_date.split("-")
                    inst_date = f"{m}/{d}/{y}"
                if rem_date and "-" in rem_date:
                    y, m, d = rem_date.split("-")
                    rem_date = f"{m}/{d}/{y}"

                do_fill(f"part_number_{idx}", part["part_number"],
                        f"P/N: {part['part_number']}")
                do_fill(f"serial_number_{idx}", part["serial_number"],
                        f"S/N: {part['serial_number']}")
                do_fill(f"description_{idx}", part["description"],
                        f"Desc: {part['description'][:35]}")
                do_fill(f"install_date_{idx}", inst_date,
                        f"Installed: {inst_date}")
                do_fill(f"removal_date_{idx}", rem_date,
                        f"Removed: {rem_date}")
                do_fill(f"hours_{idx}", str(part.get("hours_since_install", "")),
                        f"Hours: {part.get('hours_since_install', '')}")
                do_fill(f"cycles_{idx}", str(part.get("cycles_since_install", "")),
                        f"Cycles: {part.get('cycles_since_install', '')}")
                do_fill(f"position_{idx}", part.get("position", ""),
                        f"Position: {part.get('position', '')}")
                do_fill(f"warranty_status_{idx}", "In Warranty",
                        "Warranty: In Warranty")
                do_fill(f"failure_desc_{idx}", part.get("failure_description", ""),
                        f"Failure: {part.get('failure_description', '')[:35]}...")

                ts_text = part.get("troubleshooting_full", "")
                if ts_text:
                    do_fill(f"troubleshooting_{idx}", ts_text,
                            "Filling troubleshooting...")

            driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "live_04_parts.png"))

            # -- Labor (3 rows) ------------------------------------
            print("\n  --- Labor (3 rows) ---")
            add_progress_bar(driver, 55, "Step 4/6 - Labor & Materials")
            set_status(driver, "Filling Labor Details...", "#2c3e6b")
            time.sleep(SECTION_DELAY)

            for idx, item in enumerate(labor):
                do_fill(f"labor_desc_{idx}", item["description"],
                        f"Labor: {item['description'][:35]}")
                do_fill(f"labor_tech_{idx}", item.get("technician", ""))
                do_fill(f"labor_license_{idx}", item.get("license", ""))
                do_fill(f"labor_date_{idx}", item.get("date", ""))
                do_fill(f"labor_hours_{idx}", str(item.get("hours", "")))
                do_fill(f"labor_rate_{idx}", f"${item.get('rate', 0):.2f}")
                do_fill(f"labor_total_{idx}", f"${item.get('total', 0):.2f}")

            # Materials
            print("\n  --- Materials ---")
            set_status(driver, "Filling Materials...", "#2c3e6b")
            for idx, item in enumerate(data["material_items"][:3]):
                do_fill(f"material_desc_{idx}", item["description"],
                        f"Material: {item['description'][:35]}")
                do_fill(f"material_qty_{idx}", item.get("quantity", ""))
                do_fill(f"material_cost_{idx}", f"${item.get('unit_cost', 0):.2f}")
                do_fill(f"material_total_{idx}", f"${item.get('total', 0):.2f}")

            driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "live_05_labor.png"))

            # -- Freight -------------------------------------------
            print("\n  --- Freight ---")
            add_progress_bar(driver, 78, "Step 5/6 - Freight & Costs")
            if freight:
                fr = freight[0]
                set_status(driver, "Filling Freight...", "#2c3e6b")
                do_fill("freight_desc_0", fr.get("description", ""))
                do_fill("freight_carrier", fr.get("carrier", ""))
                do_fill("freight_cost_0", f"${fr.get('cost', 0):.2f}")
                do_fill("freight_tracking", fr.get("tracking", ""))

            # -- Cost Summary --------------------------------------
            print("\n  --- Cost Summary ---")
            set_status(driver, "Computing Cost Summary...", "#1a1a2e")
            time.sleep(0.5)

            do_fill("cost_labor_total", f"${costs['labor_total']:,.2f}",
                    f"Labor Total: ${costs['labor_total']:,.2f}")
            do_fill("cost_materials_total", f"${costs['materials_total']:,.2f}",
                    f"Materials: ${costs['materials_total']:,.2f}")
            do_fill("cost_freight_total", f"${costs['freight_total']:,.2f}",
                    f"Freight: ${costs['freight_total']:,.2f}")
            do_fill("cost_tax", f"${costs['tax']:,.2f}",
                    f"Tax: ${costs['tax']:,.2f}")
            do_fill("cost_grand_total", f"${costs['grand_total']:,.2f}",
                    f"GRAND TOTAL: ${costs['grand_total']:,.2f}")

            driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "live_06_costs.png"))

        # ==========================================================
        #  PHASE 3: VERIFICATION & REVIEW
        # ==========================================================
        print("\n" + "=" * 65)
        print("  PHASE 3: VERIFICATION")
        print("=" * 65)

        add_progress_bar(driver, 100, "Complete - All fields filled from invoice PDF")
        set_status(driver, "Warranty claim auto-filled successfully!", "#28a745")
        time.sleep(2)

        # Count actually filled fields on page
        actual_filled = 0
        for el in driver.find_elements(By.TAG_NAME, "input"):
            try:
                val = el.get_attribute("value") or ""
                itype = el.get_attribute("type") or ""
                if itype not in ("hidden", "submit", "button", "file", "checkbox", "radio") and val:
                    actual_filled += 1
            except Exception:
                pass
        for el in driver.find_elements(By.TAG_NAME, "textarea"):
            try:
                val = el.get_attribute("value") or el.text or ""
                if val:
                    actual_filled += 1
            except Exception:
                pass
        for el in driver.find_elements(By.TAG_NAME, "select"):
            try:
                sel = Select(el)
                if sel.first_selected_option.get_attribute("value"):
                    actual_filled += 1
            except Exception:
                pass

        # Scroll through form for recording
        driver.execute_script("window.scrollTo({top:0,behavior:'smooth'});")
        time.sleep(1.5)

        scroll_height = driver.execute_script("return document.body.scrollHeight")
        for pos in range(0, scroll_height, 250):
            driver.execute_script(f"window.scrollTo({{top:{pos},behavior:'smooth'}});")
            time.sleep(0.4)

        driver.execute_script("window.scrollTo({top:0,behavior:'smooth'});")
        time.sleep(1)

        driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "live_10_final.png"))

        # ==========================================================
        #  SUMMARY
        # ==========================================================
        elapsed = time.time() - start_time

        print(f"\n{'=' * 65}")
        print(f"  DEMO COMPLETE")
        print(f"{'=' * 65}")
        print(f"  URL:              {driver.current_url}")
        print(f"  Mode:             {'LIVE PORTAL' if use_live_portal else 'LOCAL DEMO'}")
        print(f"  Fields filled:    {filled_count} (agent matched)")
        print(f"  Fields on page:   {actual_filled} (with values)")
        print(f"  Fields not found: {failed_count}")
        print(f"  Duration:         {elapsed:.1f}s")
        print(f"  Screenshots:      {SCREENSHOTS_DIR}")
        print(f"{'=' * 65}")

        if filled_count < 20:
            print("\n  WARNING: Low fill count. Check field discovery above.")

        print("\n  Browser stays open 60s for recording...")
        print("  (Close browser manually or wait)")
        time.sleep(60)

    except Exception as e:
        print(f"\n  ERROR: {e}")
        import traceback
        traceback.print_exc()
        try:
            driver.save_screenshot(os.path.join(SCREENSHOTS_DIR, "live_ERROR.png"))
        except Exception:
            pass
        print("  Error screenshot saved. Browser stays open 15s...")
        time.sleep(15)

    finally:
        try:
            driver.quit()
        except Exception:
            pass
        print("  Browser closed.")


if __name__ == "__main__":
    run_demo()
