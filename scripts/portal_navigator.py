"""
Browser automation for Collins Aerospace warranty portal.
Navigates the portal, analyzes form structure, and provides
methods for form interaction.

Uses Selenium WebDriver for browser automation.
"""

import os
import sys
import json
import time
from datetime import datetime

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait, Select
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.chrome.service import Service
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False
    print("WARNING: selenium not installed. Run: pip install selenium")


class CollinsPortalNavigator:
    """
    Automates navigation and interaction with Collins Aerospace warranty portal.
    URL: https://portal.rockwellcollins.com/web/support-self-service/warranty
    """

    PORTAL_BASE = "https://portal.rockwellcollins.com"
    WARRANTY_PATH = "/web/support-self-service/warranty"

    CLAIM_TYPES = {
        "business_regional": "Business and Regional Claim Form",
        "commercial": "Commercial Claim Form",
        "kidde": "Kidde Claim",
        "rosemount": "Rosemount Claim",
    }

    def __init__(self, headless=False):
        """Initialize browser driver."""
        if not SELENIUM_AVAILABLE:
            raise RuntimeError("selenium is required. Run: pip install selenium")

        options = webdriver.ChromeOptions()
        if headless:
            options.add_argument("--headless=new")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--start-maximized")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")

        # Suppress DevTools noise
        options.add_experimental_option("excludeSwitches", ["enable-logging"])

        self.driver = webdriver.Chrome(options=options)
        self.wait = WebDriverWait(self.driver, 20)
        self.short_wait = WebDriverWait(self.driver, 5)

        # Track state
        self.logged_in = False
        self.current_claim_type = None
        self.form_structure = None

    # ── NAVIGATION ───────────────────────────────────────────

    def navigate_to_warranty_portal(self):
        """Navigate to Collins warranty claim page."""
        url = f"{self.PORTAL_BASE}{self.WARRANTY_PATH}"
        print(f"Navigating to: {url}")
        self.driver.get(url)
        time.sleep(3)
        print(f"Page loaded: {self.driver.title}")
        return True

    def navigate_to_url(self, url):
        """Navigate to arbitrary URL."""
        print(f"Navigating to: {url}")
        self.driver.get(url)
        time.sleep(2)
        return True

    # ── LOGIN ────────────────────────────────────────────────

    def check_login_required(self):
        """Check if login is required to access form."""
        login_indicators = [
            "//input[@type='password']",
            "//button[contains(text(), 'Sign In')]",
            "//a[contains(text(), 'Login')]",
            "//input[@name='username']",
            "//input[@id='username']",
        ]
        for xpath in login_indicators:
            try:
                self.driver.find_element(By.XPATH, xpath)
                print("Login required detected")
                return True
            except Exception:
                continue

        print("No login required — form accessible")
        return False

    def login(self, username, password):
        """
        Login to Collins portal.
        NOTE: Only use with valid credentials.
        """
        try:
            # Try common username field selectors
            username_field = None
            for selector in ["username", "email", "login", "user"]:
                try:
                    username_field = self.short_wait.until(
                        EC.presence_of_element_located((By.ID, selector))
                    )
                    break
                except Exception:
                    try:
                        username_field = self.driver.find_element(By.NAME, selector)
                        break
                    except Exception:
                        continue

            if not username_field:
                username_field = self.driver.find_element(
                    By.XPATH, "//input[@type='text' or @type='email']"
                )

            username_field.clear()
            username_field.send_keys(username)

            # Find password field
            password_field = self.driver.find_element(
                By.XPATH, "//input[@type='password']"
            )
            password_field.clear()
            password_field.send_keys(password)

            # Click login/submit button
            submit_btn = self.driver.find_element(
                By.XPATH,
                "//button[@type='submit'] | //input[@type='submit'] | "
                "//button[contains(text(),'Sign In')] | //button[contains(text(),'Login')]"
            )
            submit_btn.click()

            print("Login submitted")
            time.sleep(5)

            # Check for error messages
            try:
                error = self.driver.find_element(
                    By.XPATH, "//*[contains(@class,'error') or contains(@class,'alert')]"
                )
                if error.is_displayed():
                    print(f"Login error: {error.text}")
                    return False
            except Exception:
                pass

            self.logged_in = True
            print("Login successful")
            return True

        except Exception as e:
            print(f"Login error: {e}")
            return False

    def wait_for_manual_login(self):
        """Wait for user to login manually in the browser."""
        print("\nPlease login manually in the browser window.")
        input("Press Enter when login is complete...")
        self.logged_in = True
        return True

    # ── CLAIM TYPE SELECTION ─────────────────────────────────

    def select_claim_type(self, claim_type="business_regional"):
        """Select warranty claim type from main page."""
        link_text = self.CLAIM_TYPES.get(claim_type)
        if not link_text:
            raise ValueError(
                f"Unknown claim type: {claim_type}. "
                f"Options: {list(self.CLAIM_TYPES.keys())}"
            )

        try:
            claim_link = self.wait.until(
                EC.element_to_be_clickable((By.PARTIAL_LINK_TEXT, link_text))
            )
            claim_link.click()
            self.current_claim_type = claim_type
            print(f"Selected claim type: {claim_type}")
            time.sleep(3)
            return True
        except Exception as e:
            print(f"Error selecting claim type: {e}")
            # Try alternative: look for any clickable link with similar text
            try:
                links = self.driver.find_elements(By.TAG_NAME, "a")
                for link in links:
                    if claim_type.replace("_", " ") in link.text.lower():
                        link.click()
                        self.current_claim_type = claim_type
                        print(f"Selected claim type via fallback: {claim_type}")
                        time.sleep(3)
                        return True
            except Exception:
                pass
            return False

    # ── FORM ANALYSIS ────────────────────────────────────────

    def analyze_form_structure(self):
        """
        Analyze the warranty form structure.
        Returns dictionary of all form fields, their types, and attributes.
        """
        print("Analyzing form structure...")
        structure = {
            "url": self.driver.current_url,
            "title": self.driver.title,
            "timestamp": datetime.now().isoformat(),
            "sections": [],
            "input_fields": [],
            "select_fields": [],
            "textarea_fields": [],
            "file_uploads": [],
            "buttons": [],
            "tabs": [],
        }

        try:
            # Find form sections / tabs
            for tag in ["h2", "h3", "h4", "legend", "label"]:
                headers = self.driver.find_elements(By.TAG_NAME, tag)
                for h in headers:
                    if h.text.strip():
                        structure["sections"].append({
                            "tag": tag,
                            "text": h.text.strip(),
                        })

            # Find all input fields
            inputs = self.driver.find_elements(By.TAG_NAME, "input")
            for inp in inputs:
                inp_type = inp.get_attribute("type") or "text"
                if inp_type in ("hidden", "submit"):
                    continue
                structure["input_fields"].append({
                    "type": inp_type,
                    "name": inp.get_attribute("name"),
                    "id": inp.get_attribute("id"),
                    "placeholder": inp.get_attribute("placeholder"),
                    "required": inp.get_attribute("required") is not None,
                    "value": inp.get_attribute("value"),
                    "visible": inp.is_displayed(),
                })

            # Find all select dropdowns
            selects = self.driver.find_elements(By.TAG_NAME, "select")
            for sel in selects:
                try:
                    select_obj = Select(sel)
                    options = [opt.text for opt in select_obj.options]
                except Exception:
                    options = []
                structure["select_fields"].append({
                    "name": sel.get_attribute("name"),
                    "id": sel.get_attribute("id"),
                    "required": sel.get_attribute("required") is not None,
                    "options": options,
                    "visible": sel.is_displayed(),
                })

            # Find all textarea fields
            textareas = self.driver.find_elements(By.TAG_NAME, "textarea")
            for ta in textareas:
                structure["textarea_fields"].append({
                    "name": ta.get_attribute("name"),
                    "id": ta.get_attribute("id"),
                    "placeholder": ta.get_attribute("placeholder"),
                    "required": ta.get_attribute("required") is not None,
                    "visible": ta.is_displayed(),
                })

            # Find file upload fields
            file_inputs = self.driver.find_elements(
                By.XPATH, "//input[@type='file']"
            )
            for fi in file_inputs:
                structure["file_uploads"].append({
                    "name": fi.get_attribute("name"),
                    "id": fi.get_attribute("id"),
                    "accept": fi.get_attribute("accept"),
                })

            # Find buttons (especially Add Row / Add Item)
            buttons = self.driver.find_elements(By.TAG_NAME, "button")
            for btn in buttons:
                if btn.text.strip():
                    structure["buttons"].append({
                        "text": btn.text.strip(),
                        "id": btn.get_attribute("id"),
                        "class": btn.get_attribute("class"),
                        "type": btn.get_attribute("type"),
                    })

            # Find tab navigation elements
            tabs = self.driver.find_elements(
                By.XPATH,
                "//*[contains(@class,'tab') or contains(@role,'tab')]"
            )
            for tab in tabs:
                if tab.text.strip():
                    structure["tabs"].append({
                        "text": tab.text.strip(),
                        "class": tab.get_attribute("class"),
                    })

            total_fields = (
                len(structure["input_fields"])
                + len(structure["select_fields"])
                + len(structure["textarea_fields"])
            )
            print(f"Form analysis complete: {total_fields} fields found")

        except Exception as e:
            print(f"Error analyzing form: {e}")

        self.form_structure = structure
        return structure

    def save_form_structure(self, filepath=None):
        """Save analyzed form structure to JSON file."""
        if not self.form_structure:
            self.analyze_form_structure()

        if not filepath:
            script_dir = os.path.dirname(os.path.abspath(__file__))
            project_dir = os.path.dirname(script_dir)
            filepath = os.path.join(project_dir, "config", "collins_form_structure.json")

        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, "w") as f:
            json.dump(self.form_structure, f, indent=2)
        print(f"Form structure saved to {filepath}")

    # ── FORM INTERACTION ─────────────────────────────────────

    def fill_field_by_name(self, field_name, value):
        """Fill a form field by name attribute."""
        try:
            field = self.driver.find_element(By.NAME, field_name)
            field.clear()
            field.send_keys(str(value))
            return True
        except Exception as e:
            print(f"Error filling field '{field_name}': {e}")
            return False

    def fill_field_by_id(self, field_id, value):
        """Fill a form field by ID attribute."""
        try:
            field = self.driver.find_element(By.ID, field_id)
            field.clear()
            field.send_keys(str(value))
            return True
        except Exception as e:
            print(f"Error filling field ID '{field_id}': {e}")
            return False

    def fill_field_by_xpath(self, xpath, value):
        """Fill a form field by XPath."""
        try:
            field = self.wait.until(
                EC.presence_of_element_located((By.XPATH, xpath))
            )
            field.clear()
            field.send_keys(str(value))
            return True
        except Exception as e:
            print(f"Error filling field xpath '{xpath}': {e}")
            return False

    def select_dropdown_by_text(self, field_name, option_text):
        """Select dropdown option by visible text."""
        try:
            element = self.driver.find_element(By.NAME, field_name)
            dropdown = Select(element)
            dropdown.select_by_visible_text(option_text)
            return True
        except Exception as e:
            print(f"Error selecting dropdown '{field_name}': {e}")
            return False

    def select_dropdown_by_value(self, field_name, value):
        """Select dropdown option by value attribute."""
        try:
            element = self.driver.find_element(By.NAME, field_name)
            dropdown = Select(element)
            dropdown.select_by_value(value)
            return True
        except Exception as e:
            print(f"Error selecting dropdown '{field_name}': {e}")
            return False

    def click_add_row_button(self, section_identifier):
        """
        Click 'Add Row' button in dynamic sections.
        section_identifier can be button text or element ID.
        """
        try:
            # Try by button text (partial match)
            add_button = self.driver.find_element(
                By.XPATH,
                f"//button[contains(text(), '{section_identifier}')]"
            )
            add_button.click()
            time.sleep(1)
            return True
        except Exception:
            pass

        try:
            # Try by ID
            add_button = self.driver.find_element(By.ID, section_identifier)
            add_button.click()
            time.sleep(1)
            return True
        except Exception:
            pass

        try:
            # Try by class or aria-label
            add_button = self.driver.find_element(
                By.XPATH,
                f"//*[contains(@aria-label, '{section_identifier}') or "
                f"contains(@class, '{section_identifier}')]"
            )
            add_button.click()
            time.sleep(1)
            return True
        except Exception as e:
            print(f"Error clicking add row button '{section_identifier}': {e}")
            return False

    def click_tab(self, tab_text):
        """Click a form tab by its text."""
        try:
            tab = self.driver.find_element(
                By.XPATH,
                f"//*[contains(@class,'tab') or contains(@role,'tab')]"
                f"[contains(text(), '{tab_text}')]"
            )
            tab.click()
            time.sleep(1)
            return True
        except Exception as e:
            print(f"Error clicking tab '{tab_text}': {e}")
            return False

    def upload_file(self, field_name, file_path):
        """Upload a file to file input field."""
        abs_path = os.path.abspath(file_path)
        if not os.path.exists(abs_path):
            print(f"File not found: {abs_path}")
            return False

        try:
            file_input = self.driver.find_element(By.NAME, field_name)
            file_input.send_keys(abs_path)
            time.sleep(2)
            print(f"Uploaded file: {abs_path}")
            return True
        except Exception:
            # Try by ID
            try:
                file_input = self.driver.find_element(By.ID, field_name)
                file_input.send_keys(abs_path)
                time.sleep(2)
                print(f"Uploaded file: {abs_path}")
                return True
            except Exception as e:
                print(f"Error uploading file: {e}")
                return False

    def set_date_field(self, field_name, date_str):
        """
        Set a date field value. Handles various date picker implementations.
        date_str should be in MM/DD/YYYY format.
        """
        try:
            field = self.driver.find_element(By.NAME, field_name)

            # Clear existing value
            field.click()
            field.send_keys(Keys.CONTROL + "a")
            field.send_keys(Keys.DELETE)

            # Type date
            field.send_keys(date_str)
            field.send_keys(Keys.TAB)  # Trigger blur/validation
            time.sleep(0.5)
            return True
        except Exception as e:
            print(f"Error setting date field '{field_name}': {e}")
            return False

    # ── SUBMIT ───────────────────────────────────────────────

    def click_submit(self):
        """Find and click the submit button."""
        submit_xpaths = [
            "//button[contains(text(), 'Submit')]",
            "//button[contains(text(), 'Submit Claim')]",
            "//input[@type='submit']",
            "//button[@type='submit']",
        ]
        for xpath in submit_xpaths:
            try:
                btn = self.driver.find_element(By.XPATH, xpath)
                if btn.is_displayed() and btn.is_enabled():
                    btn.click()
                    print("Submit button clicked")
                    time.sleep(3)
                    return True
            except Exception:
                continue

        print("Submit button not found")
        return False

    # ── SCREENSHOTS ──────────────────────────────────────────

    def take_screenshot(self, filename=None):
        """Take screenshot of current page."""
        if not filename:
            script_dir = os.path.dirname(os.path.abspath(__file__))
            project_dir = os.path.dirname(script_dir)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = os.path.join(
                project_dir, "screenshots", f"portal_{timestamp}.png"
            )

        os.makedirs(os.path.dirname(filename), exist_ok=True)
        self.driver.save_screenshot(filename)
        print(f"Screenshot saved: {filename}")
        return filename

    # ── PAGE STATE ───────────────────────────────────────────

    def get_current_url(self):
        """Get current page URL."""
        return self.driver.current_url

    def get_page_title(self):
        """Get current page title."""
        return self.driver.title

    def get_page_source(self):
        """Get page HTML source."""
        return self.driver.page_source

    def get_all_visible_text(self):
        """Get all visible text on the page."""
        return self.driver.find_element(By.TAG_NAME, "body").text

    # ── CLEANUP ──────────────────────────────────────────────

    def close(self):
        """Close browser."""
        if self.driver:
            self.driver.quit()
            print("Browser closed")


# ── CLI ENTRY POINT ──────────────────────────────────────────

if __name__ == "__main__":
    print("Collins Aerospace Warranty Portal Navigator")
    print("=" * 50)

    if not SELENIUM_AVAILABLE:
        print("\nERROR: selenium not installed.")
        print("Run: pip install selenium")
        sys.exit(1)

    navigator = CollinsPortalNavigator(headless=False)

    try:
        # Navigate to warranty portal
        navigator.navigate_to_warranty_portal()

        # Check if login required
        login_required = navigator.check_login_required()

        if login_required:
            print("\nLogin required to access form")
            print("Options:")
            print("  1. Enter credentials")
            print("  2. Login manually in browser")
            print("  3. Exit")

            choice = input("\nSelect (1/2/3): ").strip()
            if choice == "1":
                username = input("Username: ")
                password = input("Password: ")
                if not navigator.login(username, password):
                    print("Login failed")
                    sys.exit(1)
            elif choice == "2":
                navigator.wait_for_manual_login()
            else:
                print("Exiting")
                sys.exit(0)

        # Try to select claim type
        print("\nAttempting to select Business & Regional claim form...")
        navigator.select_claim_type("business_regional")

        # Analyze form
        print("\nAnalyzing form structure...")
        structure = navigator.analyze_form_structure()
        navigator.save_form_structure()

        # Take screenshot
        navigator.take_screenshot()

        print("\nDone. Browser will remain open for inspection.")
        input("Press Enter to close browser...")

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
    finally:
        navigator.close()
