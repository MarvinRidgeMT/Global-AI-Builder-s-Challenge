# Real-world tester kit (G5)

**Purpose:** get honest feedback on BillBack from people who help patients with hospital bills every day, before the
judges see it. **Anish and C send every message and run every session. Claude Code never contacts anyone.**

BillBack is a student hackathon project. It stores nothing about the patient: bills and answers are processed in memory,
and the bill image is sent to our AI provider to be read. Testers only ever use the **fictional sample bills** in
`sample_bills/` (every one is marked "SAMPLE … FICTIONAL"). Never ask a tester to upload a real bill.

## Who to ask, and why

| Who | Why their view matters | Where to find them |
|---|---|---|
| **Hospital financial counselors** | They process financial-assistance applications; they know what a complete application looks like and what gets it rejected. | The hospital's "financial assistance" or "patient financial services" page; many list a counselor phone/email. |
| **Legal-aid or library "charity care clinics"** | They help patients appeal and apply; they see where people give up. | State legal-aid sites (lawhelp.org lists them by state); public libraries that host benefits clinics. |
| **School social workers** | They meet families before a bill goes to collections and know what parents can and can't do on a phone. | The district's student-services office. |
| **Community health workers (CHWs)** | They help people with low incomes navigate care; good judges of plain language and Spanish. | State CHW associations; FQHCs (community health centers). |
| **Patient advocates** | Independent advocates negotiate bills for a living; they will spot wrong numbers fast. | Professional directories of patient advocates; nonprofit patient-advocacy groups. |

Ask 5–8 people across at least three of these groups. One honest sentence from each is worth more than a long survey.

## Files

- `message_drafts.md`: three short drafts (counselor, legal aid/clinic, social worker). Edit freely; send from your own account.
- `session_script.md`: a 15-minute session: which fictional bills, 3 tasks, 4 questions.
- `consent_and_quote.md`: how to ask permission to quote, and the rule for using quotes.
- `feedback_log_TEMPLATE.csv`: copy it to `feedback_log.csv` and log each session. Never pre-fill it.

## Rules

1. Only fictional sample bills. If a tester starts describing a real patient, stop them kindly and don't write it down.
2. Only **exact words, with written permission**, go into the video, README or Devpost (see `consent_and_quote.md`).
3. Write down what went wrong as carefully as what went right. Issues go into `feedback_log.csv`, then into GitHub issues.
4. No hype in messages: it's a student prototype; say so.
