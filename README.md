# Aviation Warranty Claim Automation Agent

Automates warranty claim submission for aviation maintenance by extracting data from PDF invoices and filling vendor warranty portal forms.

## Features

- PDF invoice parsing with structured data extraction
- Warranty eligibility validation (time + flight hour limits)
- Browser automation for Collins Aerospace warranty portal
- Multi-section form filling with dynamic row support
- Document upload automation
- Pre-submission validation
- Timing metrics and audit trail

## Supported Vendors

- **Collins Aerospace (Rockwell Collins)** - Primary target
- Extensible to Honeywell, Pratt & Whitney, Garmin via config

## Installation

```bash
pip install -r requirements.txt
```

Requires Google Chrome installed for browser automation.

## Usage

### Full workflow (parse + portal + fill)
```bash
python scripts/main.py invoices/sample_invoice_001.pdf
```

### Parse invoice only (no browser)
```bash
python scripts/main.py invoices/sample_invoice_001.pdf --parse-only
```

### Generate sample invoice PDF
```bash
python scripts/generate_invoice_pdf.py
```

### Headless mode
```bash
python scripts/main.py invoices/invoice.pdf --headless
```

## Workflow

1. **Parse Invoice** - Extract warranty-relevant data from PDF
2. **Navigate Portal** - Open Collins warranty portal, handle login
3. **Fill Form** - Auto-populate all form fields from extracted data
4. **Upload Documents** - Attach invoice and supporting files
5. **Validate & Submit** - Check required fields, submit claim

## Project Structure

```
warranty-claim-agent/
├── README.md
├── requirements.txt
├── WARRANTY_CLAIM_AGENT_SKILL.md
├── invoices/               # Input PDF invoices
├── extracted_data/         # Parsed JSON output
├── screenshots/            # Portal screenshots
├── config/
│   └── field_mappings.json # Invoice -> portal field mappings
└── scripts/
    ├── main.py                # Main orchestrator
    ├── invoice_parser.py      # PDF data extraction
    ├── portal_navigator.py    # Browser automation
    ├── form_filler.py         # Form field mapping & filling
    └── generate_invoice_pdf.py # Sample invoice generator
```

## Configuration

Edit `config/field_mappings.json` to customize field mappings for different vendors or portal form versions.

## Author

Emin Delyev - Aviation AMOS Expert @ Lufthansa
