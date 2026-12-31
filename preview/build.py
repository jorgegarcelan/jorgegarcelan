#!/usr/bin/env python3
"""Rebuild every image in README.md, in a day and a night version.

    python3 preview/build.py

- preview/index.html is the desktop. It is captured with Chrome and cut into one
  image per link, and the block between the desktop markers in README.md is rewritten.
- preview/cards.html holds the project windows, post covers, papers and toolbox.
- preview/readme.html is a local copy of the README to look at before pushing.

Needs a connection for the tool logos and the post covers.
"""
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
IMAGES = "assets/readme"
THEMES = ("day", "night")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
WIDTH, HEIGHT, SCALE = 910, 446, 2

PORTFOLIO = "https://jorgegarcelan.com"
UNIWORDS = "https://www.uniwordstudents.com/en"
SUBSTACK = "https://thecorporatelayer.substack.com/"
CV = "./assets/Jorge-Garcelan-CV.pdf"

# (bottom edge of the row, [(right edge, file, link, alt text), ...]) in CSS pixels.
ROWS = [
    (62, [
        (91, "menu-jorge", PORTFOLIO, "Jorge Garcelán"),
        (149, "menu-projects", "#projects", "Projects"),
        (201, "menu-writing", "#writing", "Writing"),
        (241, "menu-talks", f"{PORTFOLIO}#talks", "Talks"),
        (300, "menu-contact", f"{PORTFOLIO}#contact", "Contact"),
        (WIDTH, "menu-status", UNIWORDS, "Now building Uniwords"),
    ]),
    (170, [
        (144, "app-uniwords", UNIWORDS, "Uniwords"),
        (269, "app-reforma-digital", "https://reforma-digital.es", "Reforma Digital"),
        (393, "app-simcluster", "https://republicadelsimcluster.tech", "República del Simcluster"),
        (517, "app-elections", "https://county-by-county.vercel.app", "County by County"),
        (641, "app-jevsolinera", "https://jevsolinera.vercel.app", "Jevsolinera"),
        (766, "app-maia", "https://maia-uc3m-wiki.vercel.app", "MAIA Wiki"),
        (WIDTH, "app-racing", f"{SUBSTACK}p/go-karting", "Racing by data"),
    ]),
    (285, [
        (116, "folder-writing", "#writing", "Writing"),
        (220, "folder-talks", f"{PORTFOLIO}#talks", "Talks"),
        (680, "about-top", PORTFOLIO, "Jorge Garcelán, AI Engineer at MediaRadar"),
        (WIDTH, "widget-post", f"{SUBSTACK}p/what-i-heard-on-a-flight-to-venice", "Latest post, July 2026"),
    ]),
    (360, [
        (116, "folder-papers", "#research", "Papers"),
        (220, "folder-content", f"{PORTFOLIO}#content", "Content"),
        (386, "about-left", PORTFOLIO, "Jorge Garcelán"),
        (452, "about-portfolio", PORTFOLIO, "Portfolio"),
        (536, "about-cv", CV, "Download CV"),
        (680, "about-right", PORTFOLIO, "Jorge Garcelán"),
        (WIDTH, "widget-papers-top", "#research", "6 papers"),
    ]),
    (HEIGHT, [
        (298, "dock-left", None, ""),
        (359, "dock-portfolio", PORTFOLIO, "Portfolio"),
        (424, "dock-github", "https://github.com/jorgegarcelan", "GitHub"),
        (488, "dock-cv", CV, "CV"),
        (553, "dock-linkedin", "https://www.linkedin.com/in/jgarcelan/", "LinkedIn"),
        (618, "dock-email", f"{PORTFOLIO}#contact", "Contact"),
        (680, "dock-right", None, ""),
        (WIDTH, "widget-papers-bottom", "#research", "6 papers"),
    ]),
]


# file: (left, top, width, height) in preview/cards.html, in CSS pixels.
CARDS = {
    "project-uniwords": (0, 0, 450, 270),
    "project-reforma-digital": (460, 0, 450, 270),
    "project-simcluster": (0, 280, 450, 270),
    "project-elections": (460, 280, 450, 270),
    "project-jevsolinera": (0, 560, 450, 270),
    "project-maia": (460, 560, 450, 270),
    "post-venice": (0, 840, 290, 176),
    "post-karting": (310, 840, 290, 176),
    "post-bookshelf": (620, 840, 290, 176),
    "paper-iberspeech": (0, 1026, 216, 144),
    "paper-avi": (226, 1026, 216, 144),
    "paper-womencourage": (452, 1026, 216, 144),
    "paper-congreso": (678, 1026, 216, 144),
    "paper-interspeech": (0, 1180, 216, 144),
    "paper-aaai": (226, 1180, 216, 144),
    "toolbox": (0, 1334, 910, 196),
}
CARDS_HEIGHT = 1530


def capture(job):
    page, height, theme = job
    with tempfile.TemporaryDirectory() as tmp:
        shot = Path(tmp) / "shot.png"
        subprocess.run(
            [CHROME, "--headless=new", f"--user-data-dir={tmp}/profile", "--disable-gpu",
             "--hide-scrollbars", "--default-background-color=00000000",
             f"--force-device-scale-factor={SCALE}", f"--window-size={WIDTH},{height}",
             "--virtual-time-budget=9000", f"--screenshot={shot}",
             f"{(ROOT / 'preview' / page).as_uri()}#export-{theme}"],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        image = Image.open(shot).convert("RGBA")
    if image.size != (WIDTH * SCALE, height * SCALE):
        sys.exit(f"Unexpected size for {page}: {image.size}")
    return image


def save(image, theme, name, left, top, right, bottom):
    folder = ROOT / IMAGES / theme
    folder.mkdir(parents=True, exist_ok=True)
    box = [v * SCALE for v in (left, top, right, bottom)]
    image.crop(box).save(folder / f"{name}.webp", quality=92, method=4)


def save_cards(image, theme):
    for name, (left, top, width, height) in CARDS.items():
        save(image, theme, name, left, top, left + width, top + height)


def save_desktop(image, theme):
    top = 0
    for bottom, columns in ROWS:
        left = 0
        for right, name, *_ in columns:
            save(image, theme, name, left, top, right, bottom)
            left = right
        top = bottom


def desktop_html():
    lines = []
    for _, columns in ROWS:
        cells, left = [], 0
        for right, name, href, alt in columns:
            width = f"{(right - left) / WIDTH * 100:.6f}".rstrip("0").rstrip(".")
            img = ('<picture><source media="(prefers-color-scheme: dark)" '
                   f'srcset="./{IMAGES}/night/{name}.webp">'
                   f'<img align="top" src="./{IMAGES}/day/{name}.webp" '
                   f'width="{width}%" alt="{alt}"></picture>')
            cells.append(f'<a href="{href}">{img}</a>' if href else img)
            left = right
        lines.append("".join(cells))
    return "<br>".join(lines)


def update_readme(desktop):
    path = ROOT / "README.md"
    text, found = re.subn(
        r"(<!-- desktop:start[^\n]*-->\n).*?(\n<!-- desktop:end -->)",
        lambda m: f'{m[1]}<div align="center">\n{desktop}\n</div>{m[2]}',
        path.read_text(), flags=re.S)
    if found != 1:
        sys.exit("README.md needs exactly one desktop:start / desktop:end block")
    path.write_text(text)
    return text


def update_preview(readme):
    """README.md is plain HTML, so the local preview only needs a page around it."""
    body = readme.replace('="./', '="../')
    (ROOT / "preview/readme.html").write_text(
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>Jorge Garcelán · README preview</title>'
        '<link rel="stylesheet" href="./readme.css"></head>'
        f'<body><main class="readme">\n{body}\n</main></body></html>\n')


if __name__ == "__main__":
    shutil.rmtree(ROOT / IMAGES, ignore_errors=True)
    jobs = [(page, height, theme) for theme in THEMES
            for page, height in (("index.html", HEIGHT), ("cards.html", CARDS_HEIGHT))]
    with ThreadPoolExecutor(len(jobs)) as pool:
        for (page, _, theme), image in zip(jobs, pool.map(capture, jobs)):
            (save_desktop if page == "index.html" else save_cards)(image, theme)
    update_preview(update_readme(desktop_html()))
