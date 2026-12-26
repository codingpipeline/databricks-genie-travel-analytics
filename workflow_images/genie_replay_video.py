"""Turns the saved Genie answers into a 4:5 chat-style MP4.

It is a replay drawn from ../ravitej_project/genie/answers.json, not a screen recording; the video says so.
Needs Edge or Chrome, plus ffmpeg on PATH.  Run:  python genie_replay_video.py
"""
import json
import pathlib
import re
import shutil
import subprocess
import tempfile
import textwrap

import make_diagrams as d

W, H = 1080, 1350
ANSWERS = d.OUT.parent / "ravitej_project" / "genie" / "answers.json"
OUT = d.OUT / "ravitej_genie_demo.mp4"
NAMES = {"hotel_name": "Hotel", "cancels": "Cancellations", "refunds": "Refunds", "paid_refunds": "Paid",
         "pending_refunds": "Pending", "Route": "Route", "confirmed_revenue": "Confirmed revenue",
         "reject_reason": "Reason"}


def pretty(column, value):
    if re.fullmatch(r"-?\d+(\.\d+)?", value):
        number = f"{float(value):,.0f}"
        return "₹" + number if re.search("refund|revenue", column) else number
    return value


def sql_lines(sql):
    short = re.sub(r"`?ravitej_travel`?\.`?(silver|metrics)`?\.", "", sql).replace("`", "")
    short = " ".join(short.split())
    short = re.sub(r" (FROM|JOIN|WHERE|GROUP BY|ORDER BY|SELECT|SUM\(|MEASURE\(|RANK\(\))", r"\n\1", short)
    lines = []
    for line in short.split("\n"):
        lines += textwrap.wrap(line, 70, subsequent_indent="    ") or [""]
    return lines[:13] + (["..."] if len(lines) > 13 else [])


def screen(answer, typed, stage):
    """stage: 0 typing, 1 thinking, 2 SQL shown, 3 answer shown."""
    b = [f'<rect width="{W}" height="{H}" fill="{d.PAPER}"/>',
         d.text(50, 70, "RAVITEJ TRAVEL ANALYST", 26, d.TEAL, 700, spacing=3),
         d.text(50, 112, "A Databricks Genie Agent on made-up booking data", 25, d.MUTED)]
    lines = textwrap.wrap(answer["question"][:typed], 50) or [""]
    height = 44 + 48 * len(lines)
    b.append(d.rect(50, 150, 980, height, d.TEAL, d.TEAL, 26, 0))
    for i, line in enumerate(lines):
        cursor = "|" if stage == 0 and i == len(lines) - 1 else ""
        b.append(d.text(84, 208 + i * 48, line + cursor, 34, d.WHITE, 600))
    y = 150 + height + 28
    if stage == 1:
        b.append(d.pill(230, y + 30, "Genie is thinking...", d.VIOLET, d.VIOLET_BG, 26))
    if stage >= 2:
        code = sql_lines(answer["sql"])
        box = 80 + 31 * len(code)
        b.append(d.rect(50, y, 980, box, d.INK, d.INK, 22, 0))
        b.append(d.text(80, y + 42, "SQL written by Genie", 24, "#9FE3D8", 700))
        for i, line in enumerate(code):
            b.append(d.text(80, y + 82 + i * 31, line.replace(" ", " "), 22, "#E8EEF7", mono=True))
        y += box + 24
    if stage == 3:
        columns, rows = answer["columns"], answer["rows"][:6]
        b.append(d.rect(50, y, 980, 90 + 52 * len(rows), d.WHITE, d.LINE, 22, shadow=True))
        first = 480
        step = 440 / max(1, len(columns) - 1)
        for c, column in enumerate(columns):
            x = 80 if c == 0 else 80 + first + step * c
            b.append(d.text(x, y + 46, NAMES.get(column, column.replace("_", " ").capitalize()), 23, d.MUTED, 700,
                            "start" if c == 0 else "end"))
        b.append(f'<line x1="80" y1="{y + 66}" x2="1000" y2="{y + 66}" stroke="{d.LINE}" stroke-width="2"/>')
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                x = 80 if c == 0 else 80 + first + step * c
                b.append(d.text(x, y + 108 + r * 52, pretty(columns[c], value), 28, d.INK, 600 if c == 0 else 400,
                                "start" if c == 0 else "end"))
    b.append(d.text(W / 2, H - 34, "Replay of real Genie answers · waiting time shortened · demo data", 21, d.MUTED,
                    400, "middle"))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            + "".join(b) + "</svg>")


def main():
    browser, ffmpeg = d.find_browser(), shutil.which("ffmpeg")
    if not browser or not ffmpeg:
        raise SystemExit("Need Edge or Chrome, and ffmpeg on PATH.")
    shots = []  # (svg, seconds)
    for answer in json.loads(ANSWERS.read_text(encoding="utf-8")):
        length = len(answer["question"])
        shots += [(screen(answer, n, 0), 0.12) for n in range(4, length, 4)]
        shots += [(screen(answer, length, 0), 0.5), (screen(answer, length, 1), 1.0),
                  (screen(answer, length, 2), 1.8), (screen(answer, length, 3), 3.6)]

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = pathlib.Path(tmp)
        listing = []
        for n, (svg, seconds) in enumerate(shots):
            source, png = tmp / f"s{n:03d}.svg", tmp / f"s{n:03d}.png"
            source.write_text(svg, encoding="utf-8")
            subprocess.run([browser, "--headless", "--disable-gpu", "--hide-scrollbars",
                            f"--user-data-dir={tmp / 'profile'}", f"--window-size={W},{H}",
                            f"--screenshot={png}", source.as_uri()], capture_output=True, timeout=90)
            if not png.exists():
                raise RuntimeError(f"shot {n} did not render")
            listing.append(f"file '{png.as_posix()}'\nduration {seconds}")
        listing.append(f"file '{png.as_posix()}'")  # concat needs the last file twice to honour its duration
        (tmp / "list.txt").write_text("\n".join(listing), encoding="utf-8")
        subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"),
                        "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "18",
                        "-movflags", "+faststart", str(OUT)], check=True)
    print(f"{OUT.name}: {len(shots)} shots, {sum(s for _, s in shots):.0f} s, {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
