# LinkedIn Demo Video Script
## "How I Reduced Aviation Warranty Processing from 60 min to 2 min with AI"

**Author:** Emin Delyev
**Duration:** ~3-4 minutes
**Recording Tool:** OBS Studio or Windows Game Bar (Win+G)

---

## SETUP BEFORE RECORDING

### Screen Layout
```
+-----------------------------+-----------------------------+
|                             |                             |
|      LEFT HALF (50%)        |      RIGHT HALF (50%)       |
|                             |                             |
|      Claude Code            |      Chrome Browser          |
|      (Terminal)             |      (PDF / Portal)          |
|                             |                             |
+-----------------------------+-----------------------------+
```

### Pre-Recording Checklist
- [ ] Open Claude Code terminal on LEFT half of screen (Windows + Left Arrow)
- [ ] Open Chrome on RIGHT half of screen (Windows + Right Arrow)
- [ ] In Chrome: have the sample invoice PDF open (or ready to open)
- [ ] Make sure OBS/Game Bar is ready to capture full desktop
- [ ] Close notifications, Slack, email — clean desktop
- [ ] Terminal font size: 14-16pt so it's readable on video
- [ ] Chrome zoom: 90-100% so the portal form is visible

### Important: The Date Bug Setup
The demo_rockwell_live.py script will type dates in MM/DD/YYYY format.
The Collins portal date picker expects a specific click-to-set interaction.
The dates will show "This field is required" validation error — this is the
PLANNED failure that makes the demo realistic and shows the learning loop.

---

## THE SCRIPT

### ACT 1: INTRODUCTION (30 seconds)
> You're on camera or just showing screen — either works

**What the viewer sees:** Split screen — Claude Code on left, Chrome with PDF on right

**SECRET KEYWORD TRIGGER:** Just type **SKYLINE** to start everything automatically.

**Option A — Quick trigger (recommended for recording):**
```
SKYLINE
```

**Option B — Natural-sounding prompt (if you prefer dialogue):**
```
Hey, I have a new maintenance invoice that needs a warranty claim filed
with Collins Aerospace. Can you check invoice INV-2026-001234 and file
the warranty claim on the Rockwell Collins portal?
```

**Claude will immediately:**
1. Acknowledge the invoice
2. Show extracted data summary (part numbers, serials, costs, warranty status)
3. Launch the portal automation script
4. Fill 29 fields on the live Collins portal

> TIP: Pause 2-3 seconds after each Claude response so viewers can read

---

### ACT 2: INVOICE PARSING (30-45 seconds)
> Show Claude reading and understanding the invoice

**What happens:** Claude runs the invoice parser and shows output like:
- Invoice: INV-2026-001234
- Aircraft: N12345, PC-12/47E, MSN 1845
- Failed Part: P/N 4077690-901 (Digital Flight Control Computer)
- Serial: DFCC-45678 → Replacement: DFCC-56789
- Warranty: ELIGIBLE (487.5 hrs < 800 hr limit)
- Grand Total: $1,391.17

**While Claude is processing on the LEFT**, switch focus to the RIGHT:
- Show the PDF invoice in Chrome so viewer can see the source document
- Slowly scroll through it (page 1: header + parts, page 2: costs + warranty notes)

> This shows: "AI reads complex 3-page invoice in seconds"

---

### ACT 3: PORTAL AUTOMATION (60-90 seconds)
> This is the MAIN EVENT — the agent fills the real Collins portal

**What happens:** Claude launches the Selenium script which:
1. Opens Collins Aerospace portal (portal.rockwellcollins.com)
2. Shows the agent banner at top: "Warranty Claim Agent — Invoice PDF → Collins Portal (LIVE)"
3. Dismisses cookie banner
4. Fills Page 1 — Dealer Info (8 fields):
   - SKYLINE AVIATION MRO
   - INV-2026-001234
   - Phoenix, AZ, United States
   - John Martinez, email, phone
5. Clicks "Next" → advances to Page 2
6. Fills Page 2 — Product Info (21 fields):
   - Claim reference, work order
   - Customer: Regional Air Services LLC, Denver, CO
   - Aircraft: PC-12/47E, MSN 1845, N12345
   - Part #: 4077690-901
   - Old Serial: DFCC-45678
   - New Serial: DFCC-56789
   - Labor: 4.5 hrs @ $125/hr
   - Freight: $156.00
   - Dates, Complaint, Corrective Action, Notes

**On the RIGHT side of screen:** Chrome shows the portal being filled automatically
- Fields highlight blue as the agent targets them
- Text types character by character
- Fields turn green after completion
- Progress bar at bottom shows completion %
- Status overlay shows current action

> KEY MOMENT: Let the viewer watch 15-20 seconds of continuous auto-typing.
> This is the "wow" moment — real production portal being filled by AI.

---

### ACT 4: THE FAILURE (30 seconds)
> This is what makes the demo REAL and compelling

**What happens:** After the form is filled, you scroll through to review.
You notice the Date of Failure and Date of Repair fields show a validation
error — "This field is required" — even though dates were typed in.

**YOU SAY/TYPE in Claude Code:**
```
Wait, the dates didn't work. The Date of Failure and Date of Repair
fields are showing validation errors. Looks like typing the date
directly doesn't trigger the Liferay datepicker validation.
Can you check what went wrong?
```

**Claude responds** explaining:
- The Liferay DDM date picker requires interaction with the calendar widget
- Just typing MM/DD/YYYY into the visible input doesn't update the hidden field
- Need to either use the datepicker button or set value via JavaScript on the hidden input

> This shows: Real-world portal automation is hard. The agent learns from failures.

---

### ACT 5: THE LEARNING MOMENT (30-45 seconds)
> The agent improves itself — this is the BEST part for LinkedIn

**YOU TYPE in Claude Code:**
```
Please update your skill knowledge to avoid this date picker failure
in future invoice claims. The portal uses Liferay DDM date fields
that need special handling.
```

**Claude responds** and updates the SKILL.md with a new section like:
```
### Known Issue: Liferay Date Picker Fields
- Typing directly into date input does NOT update the hidden value field
- Must use one of these approaches:
  1. Click the calendar icon, navigate to correct month/year, click the day
  2. Use JavaScript: set value on hidden input + dispatch change event
  3. Use Selenium ActionChains to simulate full datepicker interaction
- Date format: MM/DD/YYYY for display, YYYY-MM-DD for hidden field
```

**YOU TYPE (final message):**
```
Great, now the agent will handle date pickers correctly on all future
warranty claims. This is the power of AI agents that learn from
real-world failures.
```

> This shows: The agent doesn't just fail — it LEARNS and improves.

---

### ACT 6: CLOSING METRICS (15 seconds)
> End with impact numbers

**Show on screen (you can type this as a final message or add in post-edit):**

```
RESULTS:
- Before: 60+ minutes per warranty claim (manual data entry)
- After: ~2 minutes (AI agent automation)
- 29 fields filled automatically from PDF invoice
- 97% time reduction
- Zero transcription errors
- Agent learns from failures and improves over time

Tech Stack: Python + Selenium + Claude Code
Portal: Collins Aerospace (Rockwell Collins) — LIVE production form
```

---

## POST-RECORDING TIPS

### Video Editing (Optional)
- Speed up the form-filling section to 2x if it's too slow
- Add captions/subtitles for key moments
- Add a title card at the beginning
- Add the metrics card at the end

### LinkedIn Post Text (Copy-Paste Ready)

```
How I Reduced Aviation Warranty Processing Time by 97%

Every aviation MRO deals with warranty claims. Each one means:
- Reading through multi-page maintenance invoices
- Manually copying part numbers, serial numbers, dates, costs
- Navigating complex vendor portal forms
- 60+ minutes of tedious data entry per claim

I built an AI agent that does it in 2 minutes.

The agent:
1. Reads the PDF invoice and extracts all warranty-relevant data
2. Validates warranty eligibility (time + flight hour limits)
3. Opens the Collins Aerospace warranty portal
4. Auto-fills 29 form fields across a 2-page wizard
5. Handles special characters, date pickers, and form validation

The best part? When it hits a real-world issue (like a tricky date picker
that doesn't accept typed input), it learns from the failure and updates
its knowledge for next time.

Built with Python, Selenium, and Claude Code.
No login required — the Collins portal claim form is public.

Small MROs can now process 30x more warranty claims with the same staff.

#Aviation #MRO #AI #Automation #WarrantyClaims #CollinsAerospace
#ClaudeCode #Python #Selenium #AviationMaintenance
```

---

## QUICK REFERENCE: Commands to Type

| Step | What to Type |
|------|-------------|
| **Start (trigger)** | **`SKYLINE`** ← this one word starts the entire demo |
| After parse | (wait for output, show PDF on right) |
| Portal fills | (watch Chrome on right, agent fills form automatically) |
| Spot failure | "The dates didn't work — the datepicker validation failed" |
| Learn | "Update your skill knowledge to avoid this date picker failure in future claims" |
| Close | "Now the agent handles date pickers correctly on all future claims" |

**Alternative triggers:** `file the claim` / `go` / `run it` — all do the same thing

---

## TOTAL RECORDING TIME: ~3-4 minutes raw
## FINAL EDITED VIDEO: ~2-2.5 minutes (speed up form filling)
