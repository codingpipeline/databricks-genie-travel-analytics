"""Renders the architecture diagram as a looping MP4 for social media.

Needs Edge or Chrome, plus ffmpeg on PATH.  Run:  python animate_architecture.py
"""
import math
import pathlib
import shutil
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor

import make_diagrams as d

FPS, STAGE_SECONDS = 30, 2.0
OUT = d.OUT / "ravitej_architecture.mp4"

# (caption, colour, highlighted boxes, paths the dots travel along)
STAGES = [
    ("1. Ten booking files arrive and Bronze keeps an untouched copy", d.BRONZE,
     ["files", "raw"], [[(430, 365), (507, 365)]]),
    ("2. Six checks run on every booking row", d.VIOLET,
     ["checks"], [[(810, 365), (887, 365)]]),
    ("3. Good rows go to Silver, the rest are held with a reason", d.CORAL,
     ["trusted", "held"],
     [[(1210, 345), (1268, 345), (1268, 292), (1327, 292)], [(1210, 385), (1268, 385), (1268, 452), (1327, 452)]]),
    ("4. Shared numbers, hidden contacts and house rules guide the agent", d.TEAL,
     ["metrics", "privacy", "rules"], [[(1820, 292), (1842, 292), (1842, 565), (960, 565), (960, 582)]]),
    ("5. Ten test questions check the agent's answers", d.VIOLET,
     ["tests", "agent"], [[(960, 765), (960, 852)], [(530, 912), (757, 912)]]),
    ("6. Sandeep and Ravitej ask, and see the SQL behind each answer", d.TEAL,
     ["people", "agent"], [[(1390, 890), (1163, 890)], [(1160, 938), (1387, 938)]]),
]


def point_at(path, fraction):
    lengths = [math.dist(a, b) for a, b in zip(path, path[1:])]
    left = fraction * sum(lengths)
    for (a, b), length in zip(zip(path, path[1:]), lengths):
        if left <= length:
            r = left / length
            return a[0] + (b[0] - a[0]) * r, a[1] + (b[1] - a[1]) * r
        left -= length
    return path[-1]


def frame(base, n):
    index, local = divmod(n, int(FPS * STAGE_SECONDS))
    progress = local / (FPS * STAGE_SECONDS)
    caption, color, nodes, paths = STAGES[index]
    glow = 0.5 + 0.5 * math.sin(progress * math.pi * 4)
    out = []
    for key in nodes:
        x, y, w, h = d.BOXES[key]
        out.append(f'<rect x="{x - 9}" y="{y - 9}" width="{w + 18}" height="{h + 18}" rx="20" fill="none" '
                   f'stroke="{color}" stroke-width="{4 + 3 * glow:.1f}" opacity="{0.55 + 0.4 * glow:.2f}"/>')
    for path in paths:
        for k in range(3):
            x, y = point_at(path, (progress * 1.5 + k / 3) % 1)
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="14" fill="{color}" opacity="0.22"/>'
                       f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{color}"/>')
    out.append(d.rect(520, 1014, 880, 52, d.WHITE, color, 26, 2))
    out.append(d.text(960, 1048, caption, 22, color, 700, "middle"))
    return base.replace("</svg>", "".join(out) + "</svg>")


def main():
    browser, ffmpeg = d.find_browser(), shutil.which("ffmpeg")
    if not browser or not ffmpeg:
        raise SystemExit("Need Edge or Chrome, and ffmpeg on PATH.")
    base = d.architecture().replace("2 of 4 · Architecture", "Architecture")
    total = int(FPS * STAGE_SECONDS) * len(STAGES)
    local = threading.local()

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = pathlib.Path(tmp)

        def shoot(n):
            if not hasattr(local, "profile"):
                local.profile = tempfile.mkdtemp(dir=tmp)  # one browser profile per worker
            svg, png = tmp / f"f{n:04d}.svg", tmp / f"f{n:04d}.png"
            svg.write_text(frame(base, n), encoding="utf-8")
            for _ in range(3):
                subprocess.run([browser, "--headless", "--disable-gpu", "--hide-scrollbars",
                                f"--user-data-dir={local.profile}", f"--window-size={d.W},{d.H}",
                                f"--screenshot={png}", svg.as_uri()], capture_output=True, timeout=90)
                if png.exists():
                    return
            raise RuntimeError(f"frame {n} did not render")

        with ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(shoot, range(total)))
        subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-framerate", str(FPS),
                        "-i", str(tmp / "f%04d.png"), "-c:v", "libx264", "-crf", "18",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT)], check=True)
    print(f"{OUT.name}: {total} frames, {OUT.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
