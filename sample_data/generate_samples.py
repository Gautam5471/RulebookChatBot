"""Generate realistic FICTIONAL sample rulebook documents (PDF, DOCX, TXT) for demonstration."""

from pathlib import Path
from typing import List, Tuple

import docx
import pymupdf

SAMPLE_DIR = Path(__file__).resolve().parent

DISCLAIMER_BANNER = (
    "FICTIONAL SAMPLE DOCUMENT — FOR ACADEMIC DEMONSTRATION ONLY (NOT REAL COMPANY REGULATIONS)"
)

RULEBOOK_PAGES: List[Tuple[str, List[str]]] = [
    (
        "NovaPeak Technologies — Employee Handbook & Rulebook (2026 Edition)",
        [
            "FICTIONAL SAMPLE DOCUMENT — FOR ACADEMIC DEMONSTRATION ONLY",
            "Company: NovaPeak Technologies Pvt. Ltd. (Fictional Demonstration Organization)",
            "Document Version: 2026.1 | Effective Date: January 1, 2026",
            "Disclaimer: All rules, timings, leave balances, amounts, and contact emails in this handbook are purely fictional demonstration content created for a Generative AI academic project. They do not represent any real employer or legal regulations.",
            "Official Policy vs. General Guidance Distinction:",
            "Throughout this handbook, statements labeled [Official Policy] or using 'must', 'shall', or 'mandatory' are binding company rules enforceable by HR and management. Statements labeled [General Suggestion] or 'recommended'/'advisory' are optional workplace best practices and are not mandatory requirements.",
            "Table of Contents:",
            "Section 1: Office Timings (Page 2) | Section 2: Attendance and Punctuality (Page 3) | Section 3: Leave Entitlement (Page 4) | Section 4: Work From Home (Page 5) | Section 5: Public Holidays (Page 6) | Section 6: Employee Code of Conduct (Page 7) | Section 7: Dress Code (Page 8) | Section 8: IT and Cybersecurity (Page 9) | Section 9: Expense Reimbursement (Page 10) | Section 10: Workplace Harassment Reporting (Page 11) | Section 11: Resignation and Notice Period (Page 12).",
        ],
    ),
    (
        "Section 1: Office Timings",
        [
            "[Official Policy] Standard office working days are Monday through Friday. Saturday and Sunday are weekly off days for corporate and engineering teams.",
            "Official Working Hours: Standard office hours are 9:30 AM to 6:30 PM (9 hours total duration), which includes 8 net working hours and a 1-hour lunch break scheduled between 1:00 PM and 2:00 PM.",
            "Flexible Arrival Window: Full-time employees may choose a flexible start time between 9:00 AM and 9:45 AM, provided they complete 8 net working hours (9 total hours including lunch). For example, arriving at 9:00 AM permits departure at 6:00 PM; arriving at 9:45 AM requires working until 6:45 PM.",
            "Core Collaboration Hours: All employees (both in-office and remote) must be available for meetings and collaboration during Core Hours from 11:00 AM to 4:00 PM.",
            "Overtime & Compensatory Off: Pre-approved weekend or holiday support exceeding 4 hours grants 1 full Compensatory Off (Comp-Off) day, which must be availed within 60 days.",
            "[General Suggestion] As a productivity recommendation, teams are encouraged to avoid scheduling recurring meetings before 10:30 AM or after 5:30 PM so employees can protect deep-focus work blocks.",
        ],
    ),
    (
        "Section 2: Attendance and Punctuality",
        [
            "[Official Policy] Employees must record daily check-in and check-out via the biometric badge reader at office reception or via the HR Portal Attendance module when working remotely.",
            "Grace Period: A daily grace period of 15 minutes beyond the end of the flexible window (up to 10:00 AM) is permitted for occasional traffic or transit delays.",
            "Late Arrival Consequences:",
            "1. Late Mark: Clocking in after 10:00 AM without prior manager approval is recorded as a Late Mark.",
            "2. Leave Deduction Rule: Accumulating 3 Late Marks within a single calendar month results in an automatic deduction of 0.5 day (half-day) from Casual Leave. If the Casual Leave balance is zero, 0.5 day is deducted as Loss of Pay (LOP).",
            "3. Escalation for Repeated Tardiness: Accumulating 5 or more Late Marks in a calendar month triggers a formal written attendance warning from HR and a mandatory punctuality review with the reporting manager.",
            "4. Severe Late Arrival: Arriving more than 2 hours late (after 11:30 AM) without pre-approved half-day leave is treated as an unauthorized half-day absence.",
            "Worked Example: If an employee arrives at 10:15 AM on May 4, May 12, and May 21 without prior manager approval, the system logs 3 Late Marks and automatically deducts 0.5 day of Casual Leave at month-end.",
        ],
    ),
    (
        "Section 3: Leave Entitlement",
        [
            "[Official Policy] Full-time permanent employees are entitled to 24 paid leaves per calendar year (January 1 to December 31), plus statutory parental and bereavement leaves.",
            "Annual Paid Leave Breakdown (24 Days Total):",
            "- Earned / Annual Leave (EL): 12 days per year, accrued at 1.0 day per completed month. Up to 10 unused Earned Leave days may be carried forward to the following calendar year.",
            "- Casual Leave (CL): 6 days per year for urgent personal errands. Casual Leave cannot be carried forward and lapses on December 31.",
            "- Sick / Medical Leave (SL): 6 days per year for illness or medical appointments. Sick Leave exceeding 2 consecutive working days requires a registered medical practitioner's certificate.",
            "Special Statutory & Compassionate Leaves:",
            "- Maternity Leave: 26 weeks of fully paid leave for eligible female employees.",
            "- Paternity Leave: 10 consecutive working days of paid leave within 3 months of childbirth or adoption.",
            "- Bereavement Leave: 5 working days of paid leave upon the passing of an immediate family member.",
            "Leave Approval Rules: Casual Leave should be requested at least 24 hours in advance (except emergencies). Earned Leave of 3 or more consecutive days requires manager approval at least 7 calendar days prior. Probationary employees accrue Earned Leave but may only avail up to 1 paid leave per month during the 90-day probation period.",
        ],
    ),
    (
        "Section 4: Work From Home (WFH) Policy",
        [
            "[Official Policy] NovaPeak operates a Hybrid Work Model combining in-office collaboration with structured remote flexibility.",
            "Eligibility & Quota: Permanent employees who have completed their 90-day probation period are eligible for up to 2 days of Work From Home (WFH) per week (typically Tuesdays and Thursdays, or team-designated days).",
            "Advance Logging: WFH days must be submitted and approved in the HR Portal by 6:00 PM on the preceding working day.",
            "WFH Operational Requirements: While working from home, employees must remain online on company Slack and Microsoft Teams between 10:00 AM and 6:00 PM, respond to messages within 15 minutes during core hours (11:00 AM - 4:00 PM), attend scheduled video calls with cameras enabled when requested, and connect exclusively through the NovaPeak Corporate VPN.",
            "Work From Anywhere (WFA): Employees with 'Meets Expectations' or higher performance ratings may request up to 10 consecutive working days per calendar year of temporary Work From Anywhere with written Department Head approval.",
            "[General Suggestion] For comfort and wellbeing, remote employees are advised to set up an ergonomic chair at desk height, maintain dedicated quiet workspace lighting, and take a 5-minute stretch break every hour.",
        ],
    ),
    (
        "Section 5: Public Holidays",
        [
            "[Official Policy] NovaPeak observes 12 paid public holidays every calendar year, consisting of 10 Fixed Company Holidays and 2 Optional Floating Holidays.",
            "Fixed Holidays (10 Days): New Year's Day (Jan 1), Republic Day (Jan 26), Spring Festival Holiday (Mar), Founders' Day (Apr 15), Labor Day (May 1), Independence Day (Aug 15), Gandhi Jayanti (Oct 2), Autumn Harvest Festival (Oct/Nov), Thanksgiving Appreciation Day (Nov), and Christmas Day (Dec 25).",
            "Optional Floating Holidays (2 Days): Employees may select up to 2 additional religious, cultural, or regional holidays from HR's annual floating calendar with 5 days' advance notice in the HR Portal.",
            "Weekend Holiday Substitution: If a Fixed Company Holiday falls on a Saturday or Sunday, NovaPeak designates either the preceding Friday or the following Monday as an observed compensatory holiday.",
            "Critical Support Staff: Employees required to work on a declared public holiday receive double daily pay OR 1.5 days of Compensatory Off at their option.",
        ],
    ),
    (
        "Section 6: Employee Code of Conduct",
        [
            "[Official Policy] Every employee must uphold the highest standards of professional integrity, honesty, and mutual respect in all workplace interactions.",
            "Conflict of Interest: Employees must promptly disclose in writing to HR and Legal any personal, financial, or family relationship with a vendor, competitor, or client that could influence business judgment.",
            "Anti-Bribery & Gifts: Offering or accepting cash, kickbacks, or gifts valued above $50 (or ₹4,000) from vendors or clients is strictly prohibited. Unsolicited gifts above that threshold must be declared to Compliance within 3 business days.",
            "Confidentiality & IP Protection: Source code, product roadmaps, employee records, and customer lists are proprietary company assets. Confidentiality obligations continue indefinitely after employment ends.",
            "Outside Employment: Full-time employees may not engage in secondary paid employment, consulting, or competing freelance work without prior written authorization from HR and Legal.",
            "Falsification Violation: Proxy attendance punching, altering expense receipts, or fabricating leave records constitutes gross misconduct punishable by immediate termination.",
        ],
    ),
    (
        "Section 7: Dress Code",
        [
            "[Official Policy] NovaPeak maintains a neat, professional workplace appearance standard suited to an enterprise technology company.",
            "Monday to Thursday — Business Casual: Employees must wear collared shirts, blouses, polo shirts, tailored trousers, chinos, knee-length skirts or dresses, or neat formal ethnic wear paired with clean closed-toe shoes, loafers, or formal sandals.",
            "Friday — Smart Casual: Clean, non-ripped solid or dark-wash jeans, neat sneakers, and company-branded t-shirts or casual collared shirts are permitted on Fridays.",
            "Client Visits & Executive Briefings: Business Formal attire (suit, blazer, dress shirt, or formal business attire) is mandatory when meeting external clients, auditors, or board visitors.",
            "Prohibited Attire (Not Allowed Any Day): Flip-flops, rubber beach slippers, athletic gym shorts, tank tops, ripped or distressed jeans, sleepwear, and clothing displaying offensive, political, or discriminatory slogans are strictly prohibited on office premises.",
        ],
    ),
    (
        "Section 8: IT and Cybersecurity",
        [
            "[Official Policy] Protecting company systems and customer data is mandatory for every employee, contractor, and intern.",
            "Authentication & Devices: Multi-Factor Authentication (MFA) is mandatory on email, HR, code repositories, and cloud consoles. Company laptops use enforced Full-Disk Encryption and auto-lock after 3 minutes of inactivity. Passphrases must be at least 14 characters long.",
            "VPN & Network Rules: Employees must connect via the approved NovaPeak VPN whenever accessing internal tools from home or any external Wi-Fi network. Public unencrypted Wi-Fi without VPN is prohibited.",
            "Software & Removable Media: Installing unapproved software, browser extensions, or pirated utilities is forbidden. Copying company data onto personal USB flash drives, personal cloud storage (personal Google Drive, Dropbox), or personal email is strictly prohibited.",
            "Public AI Tool Restriction: Employees must never paste proprietary source code, customer PII, financial spreadsheets, or internal policy credentials into unapproved external AI services.",
            "Incident Reporting SLA: Lost laptops, stolen badges, or suspected phishing/malware incidents must be reported immediately—and within no more than 2 hours—to it-security@novapeak.example.",
        ],
    ),
    (
        "Section 9: Expense Reimbursement",
        [
            "[Official Policy] NovaPeak reimburses reasonable, pre-approved business expenses incurred directly while performing official duties.",
            "Home-Office Internet Allowance: Permanent hybrid employees may claim up to $50 (or ₹4,000) per month toward broadband internet upon uploading the monthly ISP invoice.",
            "Business Travel & Meals: Economy-class airfare/rail and standard business hotels require manager pre-approval in the Travel Portal. Daily meal reimbursement during domestic business travel is capped at $40 (or ₹3,000) per day with itemized tax receipts.",
            "Non-Reimbursable Items: Alcoholic beverages, personal entertainment, traffic/parking fines, luxury upgrades, and family companion travel expenses are never reimbursable.",
            "Submission Window & Payout SLA: Expense claims must be submitted in the Finance Portal within 30 calendar days of the transaction date with legible receipts. Approved claims are paid within 14 business days or alongside the next monthly payroll cycle.",
        ],
    ),
    (
        "Section 10: Workplace Harassment Reporting",
        [
            "[Official Policy] NovaPeak enforces a strict zero-tolerance policy toward workplace harassment, sexual harassment, bullying, intimidation, or discrimination based on gender, age, religion, disability, nationality, or background.",
            "Confidential Reporting Channels: Any employee experiencing or witnessing misconduct may report it through: (1) Internal Complaints Committee (ICC) email at icc-confidential@novapeak.example, (2) HR Ethics Hotline, or (3) the anonymous Ethics Portal.",
            "Investigation Timeline & SLA: The ICC issues written acknowledgment within 48 hours of receiving a complaint, ensures interim protective measures (such as reporting-line separation) if requested, and completes an impartial confidential inquiry within 30 working days (extendable up to 60 days for multi-witness cases).",
            "Non-Retaliation Guarantee: Retaliating against any complainant, witness, or committee member is a terminable offense. Maliciously fabricated complaints proven during inquiry are subject to disciplinary action.",
        ],
    ),
    (
        "Section 11: Resignation and Notice Period",
        [
            "[Official Policy] Employees wishing to separate from NovaPeak must submit formal written resignation in the HR Portal addressed to their reporting manager and HR Business Partner.",
            "Standard Notice Period: Confirmed permanent employees must serve a 60-calendar-day notice period. Employees still within their 90-day probation period serve a 15-calendar-day notice period.",
            "Leave During Notice & Buyout: Casual and Earned Leave are not routinely granted during notice unless approved for documented medical emergencies. At management's sole discretion, up to 15 days of unserved notice may be adjusted against accumulated Earned Leave or settled via basic-salary notice buyout.",
            "Exit Clearance & Full and Final (F&F) Settlement: On or before the last working day, departing employees must complete knowledge transfer and return all company laptops, security badges, and corporate cards. Full & Final settlement (pending salary, eligible leave encashment up to 10 EL days, and relieving letter) is released within 30 working days of the final working day.",
        ],
    ),
]


def generate_rulebook_pdf(output_path: Path) -> None:
    """Create a cleanly formatted multi-page PDF sample rulebook using PyMuPDF."""
    doc = pymupdf.open()
    page_width, page_height = 595, 842  # A4 points
    margin_x = 52

    for page_idx, (title, paragraphs) in enumerate(RULEBOOK_PAGES, start=1):
        page = doc.new_page(width=page_width, height=page_height)

        # Header watermark bar
        header_rect = pymupdf.Rect(margin_x, 28, page_width - margin_x, 48)
        page.insert_textbox(
            header_rect,
            DISCLAIMER_BANNER,
            fontsize=8,
            fontname="helv",
            color=(0.45, 0.45, 0.5),
            align=pymupdf.TEXT_ALIGN_LEFT,
        )
        page.draw_line(pymupdf.Point(margin_x, 50), pymupdf.Point(page_width - margin_x, 50), color=(0.82, 0.85, 0.9), width=0.8)

        # Build body HTML for crisp automatic wrapping with PyMuPDF Story/htmlbox
        paragraphs_html = "".join(
            f"<p style='margin-bottom: 10px; line-height: 1.48; font-size: 10.5pt; color: #1e293b;'>{p}</p>"
            for p in paragraphs
        )
        html = f"""
        <div style="font-family: Helvetica, Arial, sans-serif;">
            <h1 style="font-size: 15pt; color: #0f172a; margin-bottom: 14px; border-bottom: 1px solid #cbd5e1; padding-bottom: 6px;">
                {title}
            </h1>
            {paragraphs_html}
        </div>
        """
        content_rect = pymupdf.Rect(margin_x, 66, page_width - margin_x, page_height - 56)
        page.insert_htmlbox(content_rect, html)

        # Footer
        page.draw_line(
            pymupdf.Point(margin_x, page_height - 44),
            pymupdf.Point(page_width - margin_x, page_height - 44),
            color=(0.82, 0.85, 0.9),
            width=0.8,
        )
        footer_rect = pymupdf.Rect(margin_x, page_height - 38, page_width - margin_x, page_height - 18)
        page.insert_textbox(
            footer_rect,
            f"NovaPeak Technologies Pvt. Ltd. (Fictional Sample) — Page {page_idx} of {len(RULEBOOK_PAGES)}",
            fontsize=8.5,
            fontname="helv",
            color=(0.45, 0.48, 0.55),
            align=pymupdf.TEXT_ALIGN_RIGHT,
        )

    doc.save(str(output_path))
    doc.close()


def generate_travel_docx(output_path: Path) -> None:
    """Create a supplementary fictional DOCX policy covering international travel & conferences."""
    document = docx.Document()
    document.add_heading("NovaPeak Technologies — International Travel & Conference Policy (Sample)", level=0)
    document.add_paragraph(DISCLAIMER_BANNER)

    document.add_heading("Section 1: International Travel Authorization", level=1)
    document.add_paragraph(
        "[Official Policy] All international business travel must be approved at least 14 calendar days in advance by the Department VP and Finance Controller through the Travel Portal. Economy-class airfare is standard for flights under 8 hours; Premium Economy is permitted for single-leg flights exceeding 8 hours."
    )
    document.add_paragraph(
        "[Official Policy] International daily meal and incidental per-diem allowance is capped at $75 USD per day with itemized receipts submitted within 30 calendar days of return."
    )

    document.add_heading("Section 2: Technical Conferences & Training Sponsorship", level=1)
    document.add_paragraph(
        "[Official Policy] Permanent employees with over 6 months of tenure are eligible for an annual Learning & Conference Budget of up to $1,200 (or ₹95,000) per calendar year for pre-approved industry certifications, technical workshops, or conferences."
    )
    document.add_paragraph(
        "[General Suggestion] Employees attending sponsored conferences are encouraged to host a 30-minute internal brown-bag knowledge-sharing session for their team within two weeks of returning."
    )

    document.save(str(output_path))


def generate_wfh_contradiction_txt(output_path: Path) -> None:
    """Create an optional demo TXT addendum demonstrating policy contradiction detection."""
    content = f"""{DISCLAIMER_BANNER}
DOCUMENT: NovaPeak Engineering Remote-First Pilot Memo (Q3 Update — Contradiction Test Sample)

Section 1: Updated Work From Home Pilot Quota
[Official Policy] Under the Q3 Engineering Pilot Addendum, full-time employees may work from home up to 3 days per week (Monday, Wednesday, and Friday) immediately after completing 30 days of employment, overriding the standard 2-day WFH limit for pilot squads.

Section 2: Flexible Core Hours Update
[Official Policy] Pilot squad members must remain online between 10:30 AM and 5:30 PM on remote days and must submit weekly WFH schedules on Monday mornings rather than the previous evening.
"""
    output_path.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    generate_rulebook_pdf(SAMPLE_DIR / "NovaPeak_Employee_Rulebook_2026_SAMPLE.pdf")
    generate_travel_docx(SAMPLE_DIR / "NovaPeak_Travel_Expense_Policy_SAMPLE.docx")
    generate_wfh_contradiction_txt(SAMPLE_DIR / "NovaPeak_WFH_Policy_Contradiction_Test_SAMPLE.txt")
    print("Generated sample rulebook documents in:", SAMPLE_DIR)
