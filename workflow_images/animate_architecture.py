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

# (caption, colour, highlighted node centres, paths the dots travel along)
STAGES = [
    ("1. Ten raw files land in Bronze, exactly as they arrived", d.BRONZE,
     [(160, 530), (480, 530)], [[(200, 530), (437, 530)]]),
    ("2. A Lakeflow pipeline cleans Bronze into Silver", d.VIOLET,
     [(620, 340), (760, 530)],
     [[(620, 380), (620, 440), (480, 440), (480, 487)], [(620, 380), (620, 440), (760, 440), (760, 487)],
      [(520, 530), (717, 530)]]),
    ("3. Bad rows go to Quarantine with the reason", d.CORAL,
     [(760, 760)], [[(760, 640), (760, 717)]]),
    ("4. Metrics, instructions and masks teach and guard the agent", d.TEAL,
     [(1070, 330), (1070, 630), (1070, 810)],
     [[(800, 530), (900, 530), (900, y), (1027, y)] for y in (330, 630, 810)]),
    ("5. The Genie Agent is tested against benchmark questions", d.VIOLET,
     [(1420, 340), (1420, 530), (1420, 800)],
     [[(1110, y), (1240, y), (1240, 530), (1377, 530)] for y in (330, 630, 810)]
     + [[(1420, 382), (1420, 487)], [(1420, 750), (1420, 652)]]),
    ("6. Sandeep and Ravitej ask in plain English and get answers", d.TEAL,
     [(1730, 430), (1730, 650)],
     [[(1460, 530), (1620, 530), (1620, y), (1687, y)] for y in (430, 650)]),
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
    for cx, cy in nodes:
        out.append(f'<rect x="{cx - 49}" y="{cy - 49}" width="98" height="98" rx="24" fill="none" '
                   f'stroke="{color}" stroke-width="{4 + 3 * glow:.1f}" opacity="{0.55 + 0.4 * glow:.2f}"/>')
    for path in paths:
        for k in range(3):
            x, y = point_at(path, (progress * 1.5 + k / 3) % 1)
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="14" fill="{color}" opacity="0.22"/>'
                       f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{color}"/>')
    out.append(d.rect(520, 1006, 880, 52, d.WHITE, color, 26, 2))
    out.append(d.text(960, 1040, caption, 22, color, 700, "middle"))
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
