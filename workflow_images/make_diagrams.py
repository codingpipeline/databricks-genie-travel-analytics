"""Builds the Ravitej workflow diagrams as SVG and, if Edge/Chrome is present, PNG.

Run:  python make_diagrams.py
"""
import os
import pathlib
import shutil
import subprocess
import tempfile
from html import escape

OUT = pathlib.Path(__file__).resolve().parent
W, H = 1920, 1080

INK, MUTED, LINE, PAPER, WHITE = "#14263F", "#5B6B82", "#D5DDE8", "#F6F4EF", "#FFFFFF"
TEAL, TEAL_BG = "#0F766E", "#E3F4F1"
BRONZE, BRONZE_BG = "#A85A24", "#FBEBDD"
SILVER, SILVER_BG = "#52667F", "#E9EEF5"
GOLD, GOLD_BG = "#946200", "#FCF1CF"
CORAL, CORAL_BG = "#C2410C", "#FFE9DF"
VIOLET, VIOLET_BG = "#5B43C4", "#ECE8FD"


def rect(x, y, w, h, fill=WHITE, stroke=LINE, r=16, sw=2, dash=None, shadow=False):
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    extra += ' filter="url(#shadow)"' if shadow else ""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}"{extra}/>')


def text(x, y, s, size=20, fill=INK, weight=400, anchor="start", mono=False, spacing=0):
    family = "Consolas, monospace" if mono else "'Segoe UI', Arial, sans-serif"
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" fill="{fill}" '
            f'font-weight="{weight}" text-anchor="{anchor}" letter-spacing="{spacing}">{escape(s)}</text>')


def arrow(d, color=SILVER, dash=None, sw=3):
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    marker = {CORAL: "coral", TEAL: "teal", VIOLET: "violet"}.get(color, "slate")
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'marker-end="url(#{marker})"{extra}/>')


def pill(cx, cy, s, color, bg, size=17):
    w = len(s) * size * 0.56 + 28
    return (rect(cx - w / 2, cy - 17, w, 34, bg, color, 17, 1.5)
            + text(cx, cy + 6, s, size, color, 600, "middle"))


def card(x, y, w, h, title, lines, color, bg, badge=None):
    out = [rect(x, y, w, h, WHITE, color, 18, 2, shadow=True),
           f'<path d="M{x} {y+62} V{y+18} Q{x} {y} {x+18} {y} H{x+w-18} Q{x+w} {y} {x+w} {y+18} V{y+62} Z" fill="{bg}"/>',
           text(x + 22, y + 40, title, 25, color, 700)]
    if badge:
        out.append(text(x + w - 20, y + 39, badge, 15, color, 600, "end"))
    for i, line in enumerate(lines):
        out.append(text(x + 22, y + 100 + i * 34, line, 19, INK))
    return "".join(out)


def page(title, subtitle, step, body):
    markers = "".join(
        f'<marker id="{n}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" '
        f'orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 Z" fill="{c}"/></marker>'
        for n, c in (("slate", SILVER), ("coral", CORAL), ("teal", TEAL), ("violet", VIOLET)))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<defs>{markers}<filter id="shadow" x="-10%" y="-10%" width="120%" height="130%">'
            f'<feDropShadow dx="0" dy="6" stdDeviation="8" flood-color="#14263F" flood-opacity="0.08"/>'
            f'</filter></defs><rect width="{W}" height="{H}" fill="{PAPER}"/>'
            + text(60, 72, "RAVITEJ  ·  FLIGHTS AND STAYS", 17, TEAL, 700, spacing=3)
            + text(60, 122, title, 42, INK, 700)
            + text(60, 158, subtitle, 21, MUTED)
            + pill(1750, 80, step, TEAL, TEAL_BG)
            + body + "</svg>")


def overview():
    b = []
    groups = [
        ("Customer activity", ["searches.json", "bookings.csv", "payments.csv", "cancellations.csv", "customers.csv"]),
        ("Travel partners", ["flights.csv", "hotels.csv", "room_rates.csv"]),
        ("After the booking", ["reviews.csv", "support_tickets.csv"]),
    ]
    b.append(rect(410, 200, 1150, 720, "#EEF2F7", "#B9C6D8", 26, 2, "8 8"))
    y = 210
    for name, files in groups:
        h = 52 + len(files) * 42
        b.append(rect(60, y, 290, h, WHITE, LINE, 16, shadow=True))
        b.append(text(80, y + 33, name, 19, TEAL, 700))
        for i, f in enumerate(files):
            fy = y + 50 + i * 42
            b.append(rect(78, fy, 254, 32, PAPER, LINE, 8, 1))
            b.append(text(92, fy + 22, f, 17, INK, mono=True))
        b.append(arrow(f"M350 {y + h / 2} C 390 {y + h / 2}, 380 450, 432 450"))
        y += h + 22

    b.append(text(438, 242, "DATABRICKS LAKEHOUSE", 17, MUTED, 700, spacing=3))

    b.append(card(440, 330, 230, 240, "Bronze", ["Files as they", "arrived", "Full history", "Nothing edited"], BRONZE, BRONZE_BG, "RAW"))
    b.append(card(760, 330, 230, 240, "Silver", ["Typed and", "de-duplicated", "IDs matched", "PII masked"], SILVER, SILVER_BG, "CLEAN"))
    b.append(card(1080, 330, 230, 240, "Metric view", ["Daily bookings", "Revenue by route", "Cancellations", "Partner scores"], GOLD, GOLD_BG))
    for x1, x2 in ((670, 757), (990, 1077), (1310, 1367)):
        b.append(arrow(f"M{x1} 450 H{x2}"))
    b.append(pill(715, 300, "SQL pipeline", VIOLET, VIOLET_BG))
    b.append(arrow("M715 318 V440", VIOLET, "5 6", 2))

    b.append(rect(1370, 350, 165, 200, VIOLET, VIOLET, 22, shadow=True))
    b.append(text(1452, 425, "✦", 46, WHITE, 400, "middle"))
    b.append(text(1452, 478, "Genie", 27, WHITE, 700, "middle"))
    b.append(text(1452, 512, "Agent", 27, WHITE, 700, "middle"))

    b.append(arrow("M875 570 V667", CORAL, "7 7"))
    b.append(rect(760, 670, 230, 110, CORAL_BG, CORAL, 16))
    b.append(text(875, 714, "Quarantine", 23, CORAL, 700, "middle"))
    b.append(text(875, 748, "failed rows + reason", 17, CORAL, 400, "middle"))

    b.append(rect(440, 820, 1095, 70, TEAL_BG, TEAL, 14))
    b.append(text(987, 863, "Unity Catalog  —  permissions  ·  lineage  ·  column masks  ·  audit", 21, TEAL, 600, "middle"))

    users = [("Sandeep · Revenue", "Which routes lost revenue?", 300),
             ("Ravitej · Operations", "Which partners cancel most?", 540)]
    for role, question, uy in users:
        b.append(rect(1600, uy, 270, 120, WHITE, LINE, 18, shadow=True))
        b.append(text(1620, uy + 40, role, 22, INK, 700))
        b.append(rect(1614, uy + 58, 242, 46, VIOLET_BG, VIOLET_BG, 12, 0))
        b.append(text(1626, uy + 87, question, 15, VIOLET, 600))
        b.append(arrow(f"M1535 450 C 1575 450, 1560 {uy + 60}, 1597 {uy + 60}", VIOLET))

    b.append(text(960, 1000, "Files land once, get cleaned in layers, and anyone on the business side can ask in plain English.", 22, MUTED, 400, "middle"))
    return page("From raw travel data to business answers", "End-to-end flow for an online flight and hotel booking platform", "1 of 4 · Overview", "".join(b))


def quality():
    b = []
    b.append(card(60, 390, 280, 250, "Bronze bookings", ["booking_id", "customer_id", "check_in / check_out", "amount, currency"], BRONZE, BRONZE_BG))
    b.append(text(690, 232, "Quality checks, run on every row", 24, INK, 700, "middle"))
    checks = [("booking_id is present and unique", "duplicate_booking"),
              ("customer_id exists in customers", "unknown_customer"),
              ("check-out is after check-in", "bad_dates"),
              ("amount is greater than zero", "bad_amount"),
              ("currency is a valid ISO code", "bad_currency"),
              ("payment total matches the booking", "payment_mismatch")]
    for i, (rule, code) in enumerate(checks):
        y = 260 + i * 92
        b.append(rect(440, y, 500, 72, WHITE, LINE, 14, shadow=True))
        b.append(f'<circle cx="478" cy="{y + 36}" r="18" fill="{TEAL_BG}"/>')
        b.append(text(478, y + 43, str(i + 1), 19, TEAL, 700, "middle"))
        b.append(text(512, y + 32, rule, 20, INK, 600))
        b.append(text(512, y + 57, code, 15, MUTED, mono=True))
    b.append(arrow("M340 515 H437"))

    b.append(arrow("M940 400 C 1030 400, 1020 330, 1097 330", TEAL))
    b.append(pill(1010, 312, "all pass", TEAL, TEAL_BG))
    b.append(card(1100, 230, 330, 210, "Silver bookings", ["Trusted rows only", "Feeds the metric view", "and the Genie Agent"], SILVER, SILVER_BG))

    b.append(arrow("M940 630 C 1030 630, 1020 690, 1097 690", CORAL))
    b.append(pill(1010, 718, "any fail", CORAL, CORAL_BG))
    b.append(card(1100, 580, 330, 220, "Quarantine", ["Original row kept", "Reason code + load time", "Nothing is silently dropped"], CORAL, CORAL_BG))

    b.append(arrow("M1430 690 H1517", CORAL))
    b.append(card(1520, 580, 340, 220, "Review and fix", ["Data owner checks", "reason codes daily", "Fix the source or the rule"], VIOLET, VIOLET_BG))
    b.append(arrow("M1690 800 V880 Q1690 910 1660 910 H310 Q280 910 280 880 V643", VIOLET, "8 8"))
    b.append(pill(985, 910, "replay corrected rows", VIOLET, VIOLET_BG))

    b.append(arrow("M1430 330 H1517", TEAL))
    b.append(card(1520, 230, 340, 210, "Metric view", ["Bookings and revenue", "Cancellation rate", "Refund turnaround"], GOLD, GOLD_BG))

    b.append(text(960, 1000, "Every row ends up in Silver or in Quarantine, so row counts can be reconciled after each run.", 22, MUTED, 400, "middle"))
    return page("No bad booking reaches a report", "How Bronze rows are checked before they become trusted Silver data", "3 of 4 · Data quality", "".join(b))


def ask():
    b = []
    steps = [("1", "Ask", ["A business user types", "a question in plain", "English"], TEAL, TEAL_BG),
             ("2", "Understand", ["Genie Agent reads table", "comments, joins and", "metric definitions"], VIOLET, VIOLET_BG),
             ("3", "Write SQL", ["It drafts a query the", "user can open and", "inspect"], VIOLET, VIOLET_BG),
             ("4", "Run safely", ["A SQL warehouse runs it", "with the user's Unity", "Catalog permissions"], SILVER, SILVER_BG),
             ("5", "Answer", ["A table, a chart and a", "short summary come", "back"], GOLD, GOLD_BG)]
    for i, (n, title, lines, color, bg) in enumerate(steps):
        x = 60 + i * 372
        b.append(card(x, 220, 312, 210, f"{n}.  {title}", lines, color, bg))
        if i < 4:
            b.append(arrow(f"M{x + 312} 325 H{x + 369}"))

    b.append(rect(60, 500, 560, 420, WHITE, LINE, 20, shadow=True))
    b.append(text(88, 544, "The question", 22, TEAL, 700))
    b.append(rect(88, 568, 504, 100, TEAL, TEAL, 18, 0))
    b.append(text(112, 610, "Which Goa hotels had the most", 23, WHITE, 600))
    b.append(text(112, 643, "cancellations last weekend?", 23, WHITE, 600))
    b.append(text(88, 724, "Follow-up", 19, MUTED, 700))
    b.append(rect(88, 742, 504, 62, TEAL_BG, TEAL_BG, 16, 0))
    b.append(text(112, 781, "How much was refunded for them?", 21, TEAL, 600))
    b.append(text(88, 856, "The agent keeps the context, so the", 19, MUTED))
    b.append(text(88, 884, "user does not repeat the city or dates.", 19, MUTED))

    b.append(rect(660, 500, 600, 420, "#14263F", "#14263F", 20, shadow=True))
    b.append(text(690, 544, "Generated SQL", 22, "#9FE3D8", 700))
    sql = ["SELECT h.hotel_name,",
           "       COUNT(*)             AS cancels,",
           "       SUM(c.refund_amount) AS refunds",
           "FROM silver.cancellations c",
           "JOIN silver.hotels h USING (hotel_id)",
           "WHERE h.city = 'Goa'",
           "  AND c.cancelled_on BETWEEN",
           "      '2026-12-19' AND '2026-12-20'",
           "GROUP BY h.hotel_name",
           "ORDER BY cancels DESC",
           "LIMIT 3;"]
    for i, line in enumerate(sql):
        b.append(f'<g style="white-space:pre">' + text(690, 588 + i * 30, line.replace(" ", "\u00a0"), 20, "#E8EEF7", mono=True) + "</g>")

    b.append(rect(1300, 500, 560, 420, WHITE, LINE, 20, shadow=True))
    b.append(text(1328, 544, "The answer", 22, GOLD, 700))
    b.append(text(1832, 544, "sample data", 15, MUTED, 400, "end"))
    rows = [("Palm Tide Resort", 14), ("Casa Marigold", 9), ("Blue Heron Stay", 6)]
    for i, (name, n) in enumerate(rows):
        y = 590 + i * 82
        b.append(text(1328, y, name, 20, INK, 600))
        b.append(rect(1328, y + 14, n * 26, 24, "#E0A526", "#E0A526", 6, 0))
        b.append(text(1340 + n * 26, y + 33, f"{n} cancellations", 17, MUTED))
    b.append(f'<line x1="1328" y1="832" x2="1832" y2="832" stroke="{LINE}" stroke-width="2"/>')
    b.append(text(1328, 868, "Palm Tide Resort had the most", 20, INK))
    b.append(text(1328, 896, "cancellations in this period.", 20, INK))

    b.append(text(960, 1000, "The user sees the query behind each answer, so numbers can be verified rather than taken on trust.", 22, MUTED, 400, "middle"))
    return page("Ask a question, get a checkable answer", "What happens inside the Genie Agent when the business asks", "4 of 4 · Ask Genie", "".join(b))


ICONS = {
    "files": "M9 4h9l5 5v15H9z M18 4v5h5 M5 9v19h14",
    "code": "M11 10l-6 6 6 6 M21 10l6 6-6 6 M18 7l-4 18",
    "db": "M7 8c0-5 18-5 18 0s-18 5-18 0v16c0 5 18 5 18 0V8 M7 16c0 5 18 5 18 0",
    "table": "M6 6h20v20H6z M6 13h20 M13 13v13",
    "shield": "M16 4l11 4v8c0 7-5 10-11 12C10 26 5 23 5 16V8z M16 11v7 M16 22v1",
    "gauge": "M5 23a11 11 0 1 1 22 0 M16 23l6-8",
    "list": "M5 9l2 2 4-4 M15 9h12 M5 17l2 2 4-4 M15 17h12 M15 25h12",
    "eye": "M4 16q12-14 24 0q-12 14-24 0 M16 13a3 3 0 1 0 .1 0 M6 27L26 5",
    "door": "M9 28V4h14v24 M5 28h22 M19 16v1",
    "bot": "M7 11h18v15H7z M16 11V5 M12 17v2 M20 17v2 M13 23h6 M3 16v5 M29 16v5",
    "check": "M9 6h14v22H9z M13 4h6v5h-6z M12 18l3 3 5-6",
    "user": "M16 5a5 5 0 1 0 .1 0 M6 27c0-13 20-13 20 0",
}


def node(cx, cy, icon, title, sub="", color=SILVER, bg=WHITE):
    out = (rect(cx - 40, cy - 40, 80, 80, bg, color, 18, 2.5, shadow=True)
           + f'<path d="{ICONS[icon]}" transform="translate({cx - 24} {cy - 24}) scale(1.5)" fill="none" '
             f'stroke="{color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'
           + text(cx, cy + 72, title, 22, INK, 700, "middle"))
    return out + (text(cx, cy + 99, sub, 17, MUTED, 400, "middle") if sub else "")


def architecture():
    b = []
    for x, label in ((160, "INPUT"), (620, "BUILD AND STORE"), (1070, "TEACH AND GUARD"), (1420, "AI"), (1730, "PEOPLE")):
        b.append(text(x, 218, label, 18, MUTED, 700, "middle", spacing=3))
    b.append(rect(320, 240, 930, 750, "#EEF2F7", "#B9C6D8", 26, 2, "8 8"))

    # connectors first, so nodes sit on top
    def line(d, color=SILVER, dash=None):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="3"{extra}/>'
    b.append(arrow("M200 530 H437"))
    b.append(arrow("M520 530 H717"))
    b.append(line("M620 380 V440 M480 440 H760", VIOLET))
    b.append(arrow("M480 440 V487", VIOLET))
    b.append(arrow("M760 440 V487", VIOLET))
    b.append(arrow("M760 640 V717", CORAL, "7 7"))
    b.append(arrow("M800 530 H1377"))
    b.append(line("M900 330 V810"))
    b.append(line("M1240 330 V810"))
    for y in (330, 810):
        b.append(arrow(f"M900 {y} H1027"))
        b.append(line(f"M1110 {y} H1240"))
    b.append(arrow("M900 630 H1027"))
    b.append(line("M1110 630 H1240"))
    b.append(arrow("M1420 382 V487"))
    b.append(arrow("M1420 750 V652", SILVER))
    b.append(arrow("M1460 530 H1620", VIOLET))
    b.append(line("M1620 430 V650", VIOLET))
    b.append(arrow("M1620 430 H1687", VIOLET))
    b.append(arrow("M1620 650 H1687", VIOLET))

    b.append(node(160, 530, "files", "10 raw files", "bookings, flights, hotels..."))
    b.append(node(620, 340, "code", "", color=VIOLET, bg=VIOLET_BG))
    b.append(text(692, 336, "Lakeflow pipeline", 22, INK, 700))
    b.append(text(692, 363, "SQL, the builder", 17, MUTED))
    b.append(node(480, 530, "db", "Bronze", "raw, as it arrived", BRONZE, BRONZE_BG))
    b.append(node(760, 530, "table", "Silver", "clean tables", SILVER, SILVER_BG))
    b.append(node(760, 760, "shield", "Quarantine", "bad rows + reason", CORAL, CORAL_BG))

    b.append(node(1070, 330, "gauge", "Metric view", "booking_metrics", GOLD, GOLD_BG))
    b.append(node(1070, 630, "list", "Instructions", "examples + rules", TEAL, TEAL_BG))
    b.append(node(1070, 810, "eye", "", color=CORAL, bg=CORAL_BG))
    b.append(text(1070, 882, "Filters + masks", 22, INK, 700, "middle"))
    b.append(text(1070, 909, "who sees what", 17, MUTED, 400, "middle"))

    b.append(text(350, 800, "Unity Catalog", 23, INK, 700))
    for i, t in enumerate(("catalog ravitej_travel", "permissions", "lineage", "audit")):
        b.append(text(350, 838 + i * 31, t, 18, MUTED))

    b.append(node(1420, 340, "door", "", color=TEAL, bg=TEAL_BG))
    b.append(text(1492, 336, "Genie One", 22, INK, 700))
    b.append(text(1492, 363, "the front door", 17, MUTED))
    b.append(node(1420, 530, "bot", "", color=VIOLET, bg=VIOLET_BG))
    b.append(rect(1350, 578, 140, 66, PAPER, PAPER, 4, 0))
    b.append(text(1420, 602, "Genie Agent", 22, INK, 700, "middle"))
    b.append(text(1420, 629, "Travel Analyst", 17, MUTED, 400, "middle"))
    b.append(node(1420, 800, "check", "Benchmarks", "10-question exam", TEAL, TEAL_BG))

    for y, name, role in ((430, "Sandeep", "revenue manager"), (650, "Ravitej", "operations lead")):
        b.append(node(1730, y, "user", name, role, TEAL, WHITE))

    return page("Who builds it, what guards it, who uses it", "Genie Agent architecture for flights and stays", "2 of 4 · Architecture", "".join(b))


def find_browser():
    for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles")):
        for rel in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
            if base and (pathlib.Path(base) / rel).exists():
                return str(pathlib.Path(base) / rel)
    return shutil.which("msedge") or shutil.which("chrome")


def main():
    browser = find_browser()
    profile = tempfile.mkdtemp()
    for name, build in (("01_overview", overview), ("02_architecture", architecture),
                        ("03_data_quality", quality), ("04_ask_genie", ask)):
        svg = OUT / f"{name}.svg"
        svg.write_text(build(), encoding="utf-8")
        if browser:
            png = OUT / f"{name}.png"
            png.unlink(missing_ok=True)
            subprocess.run([browser, "--headless", "--disable-gpu", "--hide-scrollbars",
                            f"--user-data-dir={profile}", f"--window-size={W},{H}",
                            f"--screenshot={png}", svg.as_uri()],
                           check=True, capture_output=True, timeout=60)
            print(png.name, "ok" if png.exists() else "MISSING")
    shutil.rmtree(profile, ignore_errors=True)
    if not browser:
        print("No Edge/Chrome found: wrote SVG only.")


if __name__ == "__main__":
    main()
