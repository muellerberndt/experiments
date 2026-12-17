"""Publish the OpenWave explainers of the earlier v3 law that use the shared visual format.

The v3 table lives at reciprocal-seam-v3-openwave.html. The OpenWave tab itself,
reciprocal-seam-openwave.html, grades the reciprocal seam law and is written by
tools/build-v5-openwave.py.

A lesson written as an object in data/openwave/lessons.json renders the common explainer: the everyday picture,
three numbered steps with their diagram and step player, what the steps show with an optional chart, what is open,
the paper, record, research and Collider links, and one details block of measurements and controls. A lesson written
as a list keeps the short list format. Rows without a lesson are hand-written; the builder refreshes their status
line and paper links.
"""

import argparse
from html import escape
from html.parser import HTMLParser
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
INDEX = "reciprocal-seam-v3-openwave.html"
LOCAL_EVALUATION = ROOT.parent / "reverse-engineering-reality/model/candidate_laws/reciprocal_seam/EVALUATION.json"
RESEARCH = "https://github.com/FloatingPragma/observer-patch-holography/blob/main/model/candidate_laws/reciprocal_seam/"
M10 = "https://github.com/openwave-labs/openwave/blob/97a9d53da034414ddb7b8cc43d15f5793e7b7114/MODELS.md#oph-m10"
PACKAGES = "https://github.com/FloatingPragma/observer-patch-holography/tree/main/openwave/"
PACKAGE_ROWS = set()
COLLIDER = "https://ldc.floatingpragma.ai/?experiment=row-{}"
EVIDENCE = "https://ldc.floatingpragma.ai/evidence.html#{}"
EXTERNAL = ' class="external-link" target="_blank" rel="noopener" title="External site, opens in a new tab"'


class LessonAnchors(HTMLParser):
    def __init__(self, name):
        super().__init__()
        self.name = name
        self.ids = set()

    def handle_starttag(self, tag, attributes):
        key = dict(attributes).get("id")
        if key is None:
            return
        if key in self.ids:
            raise SystemExit(f"Duplicate anchor #{key} in {self.name}")
        self.ids.add(key)


class Tests(HTMLParser):
    """Read each row of the OpenWave index: grade, original test, its short name and the Collider replay label."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = {}
        self.current = None
        self.field = None

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "tr" and attrs.get("id", "").startswith("row-"):
            self.current = int(attrs["id"].removeprefix("row-"))
            if self.current in self.rows:
                raise ValueError(f"Duplicate OpenWave index row {self.current}")
            self.rows[self.current] = {"grade": attrs["data-grade"], "test": "", "name": "", "replay": "", "package": False}
        if self.current is None:
            return
        classes = attrs.get("class", "").split()
        if tag == "a" and attrs.get("href") == f"{PACKAGES}{self.current}":
            self.rows[self.current]["package"] = True
        if tag == "span" and "openwave-criterion" in classes:
            self.field = "test"
        elif tag == "strong" and not self.rows[self.current]["name"]:
            self.field = "name"
        elif tag == "a" and attrs.get("href") == COLLIDER.format(self.current):
            self.field = "replay"

    def handle_endtag(self, tag):
        if tag in ("span", "strong", "a"):
            self.field = None
        if tag == "tr":
            self.current = None

    def handle_data(self, data):
        if self.field is not None and self.current is not None:
            self.rows[self.current][self.field] += data


def audit_link(number, revision):
    return (f"https://github.com/FloatingPragma/observer-patch-holography/blob/{revision}"
            f"/model/candidate_laws/reciprocal_seam/openwave/solutions/row_{number:02d}.md")


def study_example(test, default_revision):
    """Pin a shared experiment to a reviewed directory in this candidate's OpenWave tree."""
    revision = test.get("revision", default_revision)
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError(f"Invalid study revision {revision!r}")
    study = test["study"]
    if not re.fullmatch(r"(?:experiments|row_(?:0[1-9]|[12][0-9]|3[01]))(?:/[a-z0-9][a-z0-9_-]*)+", study):
        raise ValueError(f"Invalid study path {study!r}")
    url = RESEARCH.replace("/main/", f"/{revision}/") + f"openwave/{study}/README.md"
    example = f'<a href="{url}">{escape(test["title"])}</a> {escape(test["text"])} '
    if "catalogue" in test:
        anchor = test["catalogue"]
        if not re.fullmatch(r"[a-z][a-z0-9-]*", anchor):
            raise ValueError(f"Invalid catalogue anchor {anchor!r}")
        example += f'<a href="https://ldc.floatingpragma.ai/catalogue.html#{anchor}"{EXTERNAL}>Try the catalogue comparison</a> '
    return example


def review_paragraph(number, review, examples, demonstrated=False):
    """Keep the local forecast and deciding observation together on both pages."""
    reading = f'<strong>What the test shows</strong> {escape(review["reading"])} ' if demonstrated else ""
    return (
        f'<p class="row-review" data-review="{number}">' + reading + "<br>".join(examples)
        + ('<strong>Scope and limits</strong> ' if demonstrated else '<strong>What would settle it?</strong> ')
        + f'{escape(review["limit"])} '
        f'<a href="{RESEARCH}openwave/ROW_REVIEW.md">Our forecast · {review["expected_mark"]}</a></p>'
    )


def sync_reviews(index, evidence, catalogue):
    """Use the RER review when available. Standalone Atlas builds use the published index."""
    paragraphs = {}
    examples = {number: [] for number in range(1, 32)}
    for study in catalogue["shared_tests"]:
        example = study_example(study, catalogue["audit_revision"])
        for number in study["rows"]:
            examples[number].append(example)

    def update_row(match):
        number = int(match[1])
        row = match[0]
        marker = rf'<p class="row-review" data-review="{number}">.*?</p>'
        saved = re.findall(marker, row, re.S)
        if len(saved) > 1 or (not saved and not evidence):
            raise ValueError(f"Expected one review for row {number}")
        demonstrated = 'data-grade="Demonstrated"' in row.split('>', 1)[0]
        paragraph = review_paragraph(number, evidence[number], examples[number], demonstrated) if evidence else saved[0]
        paragraphs[number] = paragraph
        if saved:
            return row.replace(saved[0], paragraph)
        inner = re.search(r'<div class="detail-inner">', row)
        if not inner:
            raise ValueError(f"Missing evidence details for row {number}")
        return row[:inner.end()] + paragraph + row[inner.end():]

    updated = re.sub(r'<tr id="row-(\d+)"[^>]*>.*?</tr>', update_row, index, flags=re.S)
    return updated, paragraphs


def status_line(number, grade, audit_revision):
    official = "Partial" if number == 4 else "Not yet tested"
    return (
        f'<p class="test-links" data-row-standing="{number}">'
        f'<a href="{INDEX}#row-{number}">OpenWave row {number}</a>'
        f'<span class="test-grade" data-grade="{grade}">{grade} on Reciprocal Seam v3 · earlier law</span>'
        f'<a href="{M10}">Official M10 · {official} on Interval Echo</a>'
        f'<a href="{audit_link(number, audit_revision)}">Audited evidence and open steps</a>'
        + (f'<a href="{PACKAGES}{number}">Submission package · on hold</a>' if number in PACKAGE_ROWS else "")
        + "</p>"
    )


def source_links(number, revision, sources):
    paper, page, section, label, record, *paper_pin = sources[str(number)]
    paper_revision = paper_pin[0] if paper_pin else revision
    paper_url = f"https://cdn.jsdelivr.net/gh/FloatingPragma/observer-patch-holography@{paper_revision}/paper/{paper}.pdf#page={page}"
    record_revision = paper_pin[1] if len(paper_pin) > 1 else revision
    if not re.fullmatch(r"[a-f0-9]{40}", record_revision):
        raise ValueError(f"Row {number} needs an immutable record revision")
    record_url = f"https://github.com/FloatingPragma/observer-patch-holography/blob/{record_revision}/model/candidate_laws/reciprocal_seam/{record}"
    return (f'<nav class="test-links ow-sources" aria-label="Paper and experiment records">'
            f'<a href="{escape(paper_url)}">Paper · {escape(section)} (PDF, p. {page})</a>'
            f'<a href="{escape(record_url)}">Records · {escape(label)}</a></nav>')


# The short list format, kept byte for byte for lessons written as lists.

def overview(visual):
    if "flow" in visual:
        items = "".join(f"<li>{escape(label)}</li>" for label in visual["flow"])
        return f'<ol class="ow-flow" aria-label="Measurement sequence">{items}</ol>'
    chart = visual["chart"]
    bars = "".join(
        f'<div class="ow-bar"><span>{escape(label)}</span>'
        f'<meter min="0" max="{chart["max"]}" value="{value}" aria-label="{escape(label)}" '
        f'aria-valuetext="{value} {escape(chart["unit"])}">{value}</meter>'
        f'<b>{value}</b></div>' for label, value in chart["bars"]
    )
    return f'<div class="ow-bars">{bars}</div><p class="ow-chart-note">{escape(chart["note"])}</p>'


def render_short(number, lesson, test, header, tabs, sources, audit_revision):
    title, introduction, source, steps, *extras = lesson
    evidence = RESEARCH + (source or "SCORECARD.md")
    stages = "\n".join(
        f'<div data-step="{escape(label)}"><h3>{escape(label)}</h3><p>{escape(description)}</p></div>'
        for label, description in steps
    )
    gravity = '<a href="reciprocal-seam-gravity.html">Gravity and Dark Matter</a>' if number in (26, 27) else ""
    proposal = ""
    companion = ""
    visual = None
    for extra in extras:
        if isinstance(extra, dict) and "companion" in extra:
            label, path = extra["companion"]
            companion += f'<a href="{escape(path)}">{escape(label)}</a>'
        elif isinstance(extra, dict):
            if visual is not None:
                raise ValueError(f"OpenWave row {number} defines more than one overview diagram")
            visual = extra
        else:
            number_pr, summary = extra
            proposal = (f'<details class="visual-detail"><summary>Experiment under review</summary>'
                        f'<p>{escape(summary)} <a href="https://github.com/FloatingPragma/'
                        f'observer-patch-holography/pull/{number_pr}">Research PR #{number_pr}</a></p></details>\n')
    if not visual or not visual.get('caption') or sum(key in visual for key in ('flow', 'chart')) != 1:
        raise ValueError(f'OpenWave row {number} needs a caption and one chart or measurement sequence')
    return f'''<!doctype html>
<!-- Generated by tools/build-openwave-lessons.py. -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{escape(introduction)}">
<title>{escape(title)} · OpenWave row {number}</title>
<link rel="stylesheet" href="atlas-theme.css">
<link rel="stylesheet" href="data/reciprocal-seam-v3/tabs.css">
<link rel="stylesheet" href="atlas-visuals.css">
<link rel="stylesheet" href="openwave-lessons.css">
<script defer src="openwave-lessons.js"></script>
</head>
<body class="atlas-page"><main>
{header}
{tabs}
<section class="visual-copy">
{status_line(number, test["grade"], audit_revision)}
<h1>{escape(title)}</h1>
<p class="plain-lead">{escape(introduction)}</p>
</section>
<figure class="ow-steps">
<figcaption>{escape(visual["caption"])}</figcaption>
{overview(visual)}
{stages}
</figure>
{sources}
{proposal}<details class="visual-detail"><summary>Read the original OpenWave test</summary><p>{escape(test["test"].strip())}</p></details>
<p class="test-links"><a href="{evidence}">Research and status</a><a href="https://ldc.floatingpragma.ai/?experiment=row-{number}" class="external-link" target="_blank" rel="noopener" title="External site, opens in a new tab">Inspect the Collider records</a>{gravity}{companion}</p>
</main></body>
</html>
'''


# The common explainer.

LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
SUB = re.compile(r"_\{([^{}]+)\}")
STATE_WORDS = re.compile(r"\b(?:now|already|still|no longer|remains?|not yet|earlier|previously|withdrawn|corrected|"
                         r"revised|new|honest(?:ly)?|delve|crucially|moreover|furthermore|serves as)\b", re.I)


def url(target):
    """Expand a link target: E17 names a Collider evidence entry, rs: a path in the law's research directory."""
    if re.fullmatch(r"E\d\d", target):
        return EVIDENCE.format(target)
    if target.startswith("rs:"):
        return RESEARCH + target[3:]
    return target


def anchor(label, target):
    address = url(target)
    external = EXTERNAL if address.startswith("https://ldc.floatingpragma.ai/") else ""
    return f'<a href="{escape(address)}"{external}>{escape(label)}</a>'


def words(text):
    return SUB.sub(lambda match: f"<sub>{match.group(1)}</sub>", escape(text))


def rich(text):
    """Escape text, turn [label](target) into links and _{x} into a subscript."""
    parts, last = [], 0
    for match in LINK.finditer(text):
        parts.append(words(text[last:match.start()]))
        parts.append(anchor(match.group(1), match.group(2)))
        last = match.end()
    parts.append(words(text[last:]))
    return "".join(parts)


def plain(text):
    return SUB.sub(lambda match: match.group(1), LINK.sub(lambda match: match.group(1), text))


def number_text(value):
    return f"{value:g}"


# Diagram vocabulary. Every frame is a 240 × 120 drawing; a frame's text carries its meaning for screen readers.

def head(x2, y2, angle, size=6.5):
    left = (x2 - size * math.cos(angle - 0.45), y2 - size * math.sin(angle - 0.45))
    right = (x2 - size * math.cos(angle + 0.45), y2 - size * math.sin(angle + 0.45))
    return f"M{x2:.1f} {y2:.1f}L{left[0]:.1f} {left[1]:.1f}L{right[0]:.1f} {right[1]:.1f}Z"


def label(x, y, text, kind="t", anchor_="middle"):
    return f'<text class="{kind}" x="{x}" y="{y}" text-anchor="{anchor_}">{escape(str(text))}</text>'


def hexagon(x, y, r):
    points = " ".join(f"{x + r * math.cos(math.radians(90 + 60 * k)):.1f},{y + r * math.sin(math.radians(90 + 60 * k)):.1f}"
                      for k in range(6))
    return points


def p_cell(x, y, load=0, text=None, on=False, r=16):
    dots = {0: [], 1: [(x, y)], 2: [(x - 5, y), (x + 5, y)], 3: [(x - 6, y + 3), (x + 6, y + 3), (x, y - 6)]}[load]
    body = f'<polygon class="cell{" on" if on else ""}" points="{hexagon(x, y, r)}"/>'
    body += "".join(f'<circle class="load" cx="{a}" cy="{b}" r="3.4"/>' for a, b in dots)
    if text:
        body += label(x, y + r + 13, text)
    return body


def p_q(x, y, text, kind="neg", r=11):
    return (f'<circle class="q {kind}" cx="{x}" cy="{y}" r="{r}"/>'
            f'<text class="qt {kind}" x="{x}" y="{y + 3.8}" text-anchor="middle">{escape(text)}</text>')


def p_eye(x, y, text=None):
    body = (f'<path class="eye" d="M{x - 12} {y}Q{x} {y - 10} {x + 12} {y}Q{x} {y + 10} {x - 12} {y}Z"/>'
            f'<circle class="pupil" cx="{x}" cy="{y}" r="3.3"/>')
    if text:
        body += label(x, y + 20, text)
    return body


def p_loop(x, y, rx, ry, kind="loop"):
    return f'<ellipse class="{kind}" cx="{x}" cy="{y}" rx="{rx}" ry="{ry}"/>'


def p_link(x1, y1, x2, y2, on=False):
    return f'<line class="link{" on" if on else ""}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>'


def p_arrow(x1, y1, x2, y2, kind="ink"):
    angle = math.atan2(y2 - y1, x2 - x1)
    return (f'<path class="arrow {kind}" d="M{x1} {y1}L{x2 - 3 * math.cos(angle):.1f} {y2 - 3 * math.sin(angle):.1f}"/>'
            f'<path class="head {kind}" d="{head(x2, y2, angle)}"/>')


def p_curve(x1, y1, x2, y2, bend=20, kind="ink"):
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    length = math.hypot(x2 - x1, y2 - y1) or 1
    cx, cy = mx - bend * (y2 - y1) / length, my + bend * (x2 - x1) / length
    angle = math.atan2(y2 - cy, x2 - cx)
    return (f'<path class="arrow {kind}" d="M{x1} {y1}Q{cx:.1f} {cy:.1f} {x2 - 3 * math.cos(angle):.1f} {y2 - 3 * math.sin(angle):.1f}"/>'
            f'<path class="head {kind}" d="{head(x2, y2, angle)}"/>')


def p_wave(x, y, width, amp, cycles, kind="wave", decay=0.0, phase=0.0):
    steps = max(24, int(cycles * 24))
    points = []
    for k in range(steps + 1):
        t = k / steps
        a = amp * math.exp(-decay * t)
        points.append(f"{x + width * t:.1f} {y - a * math.sin(2 * math.pi * cycles * t + phase):.1f}")
    return f'<path class="{kind}" d="M{"L".join(points)}"/>'


def p_flat(x, y, width, kind="flat"):
    return f'<line class="{kind}" x1="{x}" y1="{y}" x2="{x + width}" y2="{y}"/>'


def p_meter(x, y, value, text=None, width=44):
    body = (f'<rect class="meter" x="{x - width / 2}" y="{y - 11}" width="{width}" height="22" rx="4"/>'
            f'<text class="mv" x="{x}" y="{y + 4.5}" text-anchor="middle">{escape(str(value))}</text>')
    if text:
        body += label(x, y - 16, text)
    return body


def p_text(x, y, text, kind="t", anchor_="middle"):
    return label(x, y, text, kind, anchor_)


def p_clock(x, y, r=14, angle=60):
    ticks = "".join(
        f'<line class="tick" x1="{x + (r - 3) * math.sin(math.radians(a)):.1f}" y1="{y - (r - 3) * math.cos(math.radians(a)):.1f}" '
        f'x2="{x + r * math.sin(math.radians(a)):.1f}" y2="{y - r * math.cos(math.radians(a)):.1f}"/>' for a in (0, 90, 180, 270))
    hand = (f'<line class="hand" style="transform-origin:{x}px {y}px" x1="{x}" y1="{y}" '
            f'x2="{x + (r - 4) * math.sin(math.radians(angle)):.1f}" y2="{y - (r - 4) * math.cos(math.radians(angle)):.1f}"/>')
    return f'<circle class="clock" cx="{x}" cy="{y}" r="{r}"/>{ticks}{hand}'


def p_ruler(x1, y, x2, text=None, marks=6):
    body = f'<line class="ruler" x1="{x1}" y1="{y}" x2="{x2}" y2="{y}"/>'
    for k in range(marks + 1):
        xk = x1 + (x2 - x1) * k / marks
        body += f'<line class="ruler" x1="{xk:.1f}" y1="{y - 4}" x2="{xk:.1f}" y2="{y}"/>'
    if text:
        body += label((x1 + x2) / 2, y + 13, text)
    return body


def p_scale(x, y, tilt=0):
    dy = 7 * tilt
    return (f'<path class="frame" d="M{x - 10} {y + 26}H{x + 10}L{x} {y + 2}Z"/>'
            f'<line class="beam" x1="{x - 34}" y1="{y + dy}" x2="{x + 34}" y2="{y - dy}"/>'
            f'<path class="pan" d="M{x - 46} {y + 12 + dy}Q{x - 34} {y + 22 + dy} {x - 22} {y + 12 + dy}Z"/>'
            f'<path class="pan" d="M{x + 22} {y + 12 - dy}Q{x + 34} {y + 22 - dy} {x + 46} {y + 12 - dy}Z"/>'
            f'<line class="beam" x1="{x - 34}" y1="{y + dy}" x2="{x - 34}" y2="{y + 12 + dy}"/>'
            f'<line class="beam" x1="{x + 34}" y1="{y - dy}" x2="{x + 34}" y2="{y + 12 - dy}"/>')


def p_ask(x, y, text=None, r=12):
    body = (f'<circle class="ask" cx="{x}" cy="{y}" r="{r}"/>'
            f'<text class="askt" x="{x}" y="{y + 5}" text-anchor="middle">?</text>')
    if text:
        body += label(x, y + r + 13, text, "t ask-label")
    return body


def p_ring(x, y, r, kind="ring"):
    return f'<circle class="{kind}" cx="{x}" cy="{y}" r="{r}"/>'


def p_box(x, y, width, height, text=None):
    body = f'<rect class="box" x="{x}" y="{y}" width="{width}" height="{height}" rx="6"/>'
    if text:
        body += label(x + width / 2, y + height / 2 + 4, text, "tb")
    return body


def p_lines(x, y, width, height, positions):
    body = f'<rect class="spectrum" x="{x}" y="{y}" width="{width}" height="{height}" rx="3"/>'
    body += "".join(f'<line class="line" x1="{x + width * p:.1f}" y1="{y + 3}" x2="{x + width * p:.1f}" y2="{y + height - 3}"/>'
                    for p in positions)
    return body


def p_levels(x, y, width, offsets, names=()):
    body = ""
    for k, offset in enumerate(offsets):
        body += f'<line class="level" x1="{x}" y1="{y + offset}" x2="{x + width}" y2="{y + offset}"/>'
        if k < len(names):
            body += label(x + width + 6, y + offset + 4, names[k], "t", "start")
    return body


def p_tag(x, y, letter, r=8.5):
    return (f'<circle class="tag" cx="{x}" cy="{y}" r="{r}"/>'
            f'<text class="tagt" x="{x}" y="{y + 3.6}" text-anchor="middle">{escape(letter)}</text>')


def p_cross(x, y, size=6):
    return f'<path class="cross" d="M{x - size} {y - size}L{x + size} {y + size}M{x + size} {y - size}L{x - size} {y + size}"/>'


def p_check(x, y, size=6):
    return f'<path class="check" d="M{x - size} {y}L{x - size / 3} {y + size * .7}L{x + size} {y - size * .8}"/>'


def p_burst(x, y, r=10):
    rays = "".join(f'<line class="ray" x1="{x + r * math.cos(a):.1f}" y1="{y + r * math.sin(a):.1f}" '
                   f'x2="{x + (r + 6) * math.cos(a):.1f}" y2="{y + (r + 6) * math.sin(a):.1f}"/>'
                   for a in [k * math.pi / 4 for k in range(8)])
    return f'<circle class="bright" cx="{x}" cy="{y}" r="{r - 3}"/>{rays}'


def p_dark(x, y, r=7):
    return f'<circle class="dark" cx="{x}" cy="{y}" r="{r}"/>'


def p_dot(x, y, r=3.4, kind="load"):
    return f'<circle class="dot {kind}" cx="{x}" cy="{y}" r="{r}"/>'


def p_mirror(x, y1, y2):
    return f'<line class="mirror" x1="{x}" y1="{y1}" x2="{x}" y2="{y2}"/>'


def p_spin(x, y, r=11):
    """A circulation sign around a face."""
    return (f'<path class="arrow acc" d="M{x + r} {y}A{r} {r} 0 1 1 {x} {y - r}"/>'
            f'<path class="head acc" d="{head(x + r, y + 1, math.pi / 2)}"/>')


PRIMITIVES = {
    "cell": p_cell, "q": p_q, "eye": p_eye, "loop": p_loop, "link": p_link, "arrow": p_arrow, "curve": p_curve,
    "wave": p_wave, "flat": p_flat, "meter": p_meter, "t": p_text, "clock": p_clock, "ruler": p_ruler,
    "scale": p_scale, "ask": p_ask, "ring": p_ring, "box": p_box, "lines": p_lines, "levels": p_levels,
    "tag": p_tag, "cross": p_cross, "check": p_check, "burst": p_burst, "dark": p_dark, "dot": p_dot,
    "mirror": p_mirror, "spin": p_spin,
}
MOTIONS = {"move", "in", "draw", "spin", "pulse"}


def drawing(art, number, index):
    parts = []
    for item in art:
        motion = item[-1] if item and isinstance(item[-1], dict) else None
        name, *args = item[:-1] if motion else item
        if name not in PRIMITIVES:
            raise ValueError(f"OpenWave row {number} frame {index + 1} uses the unknown shape {name!r}")
        body = PRIMITIVES[name](*args)
        if motion and motion.get("a") == "draw":
            body = body.replace("<path ", '<path pathLength="1" ').replace("<line ", '<line pathLength="1" ')
        if motion:
            if motion.get("a") not in MOTIONS:
                raise ValueError(f"OpenWave row {number} frame {index + 1} uses an unknown motion")
            style = []
            if "dx" in motion or "dy" in motion:
                style.append(f"--dx:{motion.get('dx', 0)}px;--dy:{motion.get('dy', 0)}px")
            if "d" in motion:
                style.append(f"--delay:{motion['d']}s")
            if motion["a"] in ("spin", "pulse") and "o" in motion:
                style.append(f"transform-origin:{motion['o'][0]}px {motion['o'][1]}px")
            body = f'<g class="m-{motion["a"]}"{" style=" + chr(34) + ";".join(style) + chr(34) if style else ""}>{body}</g>'
        parts.append(body)
    return ('<svg class="ow-art" viewBox="0 0 240 120" aria-hidden="true" focusable="false">' + "".join(parts) + "</svg>")


# Charts. Thin bars from one baseline, values at the tip, a legend only for two series, a table in the details.

KINDS = {"recorded": "Recorded run", "exact": "Exact model values", "illustration": "Illustration, not a run"}


def chart_bars(chart):
    values = [value for _, value, *_ in chart["bars"]]
    signed = any(value < 0 for value in values)
    series = chart.get("series")
    top = max(abs(value) for value in values) or 1
    # Bars grow from one baseline: at the left, in the middle for both signs, near the right when every value is negative.
    zero, reach = (50, 34) if signed and any(value > 0 for value in values) else (86, 70) if signed else (0, 76)
    rows = []
    groups = {}
    for name, value, shown, *rest in chart["bars"]:
        role = rest[0] if rest else "main"
        group = rest[1] if len(rest) > 1 else name
        width = abs(value) / top * reach
        unit = f" {chart['unit']}" if chart.get("unit") and not shown.endswith("%") else ""
        tip = f"{group}, {plain(name)}: {shown}{unit}" if series else f"{plain(name)}: {shown}{unit}"
        if value < 0:
            text = f'right:calc({100 - zero + width:.2f}% + .35rem)'
            fill = f'left:{zero - width:.2f}%;width:{width:.2f}%'
            sign = " is-neg"
        else:
            text = f'left:calc({zero + width:.2f}% + .35rem)'
            fill = f'left:{zero}%;width:{width:.2f}%'
            sign = ""
        bar = (f'<span class="ow-track" tabindex="0" role="img" aria-label="{escape(tip)}" data-tip="{escape(tip)}">'
               f'<span class="ow-fill s-{role}{sign}" style="{fill}"></span>'
               f'<span class="ow-value" style="{text}">{escape(shown)}</span></span>')
        if series:
            groups.setdefault(group, []).append((role, bar))
        else:
            rows.append(f'<div class="ow-row"><span class="ow-name">{rich(name)}</span>{bar}</div>')
    if series:
        for group, bars in groups.items():
            rows.append(f'<div class="ow-row is-grouped"><span class="ow-name">{escape(group)}</span>'
                        f'<span class="ow-stack">{"".join(bar for _, bar in bars)}</span></div>')
    legend = ""
    if series:
        legend = ('<p class="ow-legend">' + "".join(
            f'<span><i class="s-{role}" aria-hidden="true"></i>{escape(text)}</span>' for role, text in series) + "</p>")
    return legend + f'<div class="ow-hbars{" is-signed" if signed else ""}" style="--zero:{zero}%">' + "".join(rows) + "</div>"


def chart_columns(chart):
    top = chart.get("max") or max(value for _, value, *_ in chart["bars"])
    ticks = chart.get("ticks", [0, top / 2, top])
    grid = "".join(f'<span class="ow-grid" style="bottom:{tick / top * 100:.2f}%"><b>{number_text(tick)}</b></span>'
                   for tick in ticks)
    columns = []
    last = len(chart["bars"]) - 1
    for k, (name, value, shown, *rest) in enumerate(chart["bars"]):
        tip = f"{chart.get('x', '')} {name}: {shown} {chart.get('unit', '')}".strip()
        cap = f'<span class="ow-cap">{escape(shown)}</span>' if k in (0, last) or rest[:1] == ["label"] else ""
        columns.append(f'<span class="ow-col" tabindex="0" role="img" aria-label="{escape(tip)}" data-tip="{escape(tip)}">'
                       f'<span class="ow-colfill" style="height:{value / top * 100:.2f}%">{cap}</span>'
                       f'<span class="ow-x">{escape(str(name))}</span></span>')
    return (f'<div class="ow-columns"><div class="ow-plot" style="--n:{len(columns)}">{grid}{"".join(columns)}</div>'
            f'<p class="ow-xname">{escape(chart.get("x", ""))}</p></div>')


def chart_html(number, chart):
    if chart["kind"] not in KINDS:
        raise ValueError(f"OpenWave row {number} chart needs a kind: recorded, exact or illustration")
    body = chart_columns(chart) if chart.get("form") == "columns" else chart_bars(chart)
    unit = f'<span class="ow-unit">in {escape(chart["unit"])}</span>' if chart.get("unit") else ""
    return (f'<figure class="ow-graph" aria-labelledby="ow-graph-{number}">'
            f'<figcaption><span class="ow-graph-title" id="ow-graph-{number}">{escape(chart["title"])}</span>'
            f'<span class="ow-kind" data-kind="{chart["kind"]}">{KINDS[chart["kind"]]}</span>{unit}</figcaption>'
            f'{body}<p class="ow-graph-note">{rich(chart["note"])}</p></figure>')


def chart_table(chart):
    head_name = chart.get("x") or "Reading"
    if chart.get("series"):
        rows = "".join(f'<tr><th scope="row">{escape(rest[1])} · {escape(plain(name))}</th><td>{escape(shown)}</td></tr>'
                       for name, value, shown, *rest in chart["bars"])
    else:
        rows = "".join(f'<tr><th scope="row">{escape(plain(str(name)))}</th><td>{escape(shown)}</td></tr>'
                       for name, value, shown, *rest in chart["bars"])
    unit = chart.get("unit") or "Value"
    return (f'<table class="ow-table"><caption>{escape(chart["title"])}</caption>'
            f'<thead><tr><th scope="col">{escape(head_name)}</th><th scope="col">{escape(unit)}</th></tr></thead>'
            f'<tbody>{rows}</tbody></table>')


def lint(number, lesson):
    """The owner's style rules for public text, checked on every lesson in the shared format."""
    texts = [lesson["title"], lesson["picture"], lesson["shows"], lesson.get("open", ""), lesson["caption"]]
    texts += [frame["text"] for frame in lesson["steps"]]
    texts += [item.get("title", "") + " " + item["text"] for item in lesson["details"]]
    if lesson.get("chart"):
        chart = lesson["chart"]
        texts += [chart["title"], chart["note"]] + [str(bar[0]) for bar in chart["bars"]]
    for text in texts:
        words = plain(text)
        if "—" in words or "--" in words:
            raise ValueError(f"OpenWave row {number} uses a dash construction: {words[:80]}")
        found = STATE_WORDS.search(words)
        if found:
            raise ValueError(f"OpenWave row {number} uses the word {found.group(0)!r}: {words[:120]}")
    for frame in lesson["steps"]:
        sentence = plain(frame["text"]).strip()
        if len(re.findall(r"[.!?](?:\s|$)", sentence)) != 1 or not sentence.endswith("."):
            raise ValueError(f"OpenWave row {number} step must be one sentence: {sentence}")


def render(number, lesson, test, header, tabs, sources, audit_revision):
    if len(lesson["steps"]) != 3:
        raise ValueError(f"OpenWave row {number} needs three steps")
    if test["grade"] != "Demonstrated" and not lesson.get("open"):
        raise ValueError(f"OpenWave row {number} is {test['grade']} and must say what is open")
    lint(number, lesson)
    title = lesson["title"]
    frames = "\n".join(
        f'<li class="ow-frame">{drawing(frame["art"], number, index)}<p>{rich(frame["text"])}</p></li>'
        for index, frame in enumerate(lesson["steps"]))
    chart = chart_html(number, lesson["chart"]) if lesson.get("chart") else ""
    shows = "".join(f"<p>{rich(paragraph)}</p>" for paragraph in lesson["shows"].split("\n\n"))
    open_part = ""
    if lesson.get("open"):
        open_part = (f'<section class="ow-part ow-open" aria-labelledby="ow-open">\n<h2 id="ow-open">What is open</h2>\n'
                     f'<p>{rich(lesson["open"])}</p>\n</section>\n')
    replay = test.get("replay", "").strip() or "Replay in the Collider"
    links = [f'<a href="{escape(url(lesson["research"]))}">Research and status</a>',
             f'<a href="{COLLIDER.format(number)}"{EXTERNAL}>{escape(replay)}</a>']
    links += [anchor(text, target) for text, target in lesson.get("links", [])]
    details = []
    for item in lesson["details"]:
        identity = f' id="{item["id"]}"' if item.get("id") else ""
        heading = f'<h3{identity}>{escape(item["title"])}</h3>' if item.get("title") else ""
        paragraph = f'<p{identity if not heading else ""}>{rich(item["text"])}</p>'
        details.append(heading + paragraph)
    if lesson.get("chart"):
        details.append(f'<h3>Chart values</h3>{chart_table(lesson["chart"])}')
    name = test.get("name", "").strip()
    original = (f'<h3>The original OpenWave test</h3><p>{f"<strong>{escape(name)}</strong> · " if name else ""}'
                f'{escape(test["test"].strip())}</p>')
    details.append(original)
    measured = "\n".join(details)
    return f'''<!doctype html>
<!-- Generated by tools/build-openwave-lessons.py. -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{escape(plain(lesson["picture"]))}">
<title>{escape(title)} · OpenWave row {number}</title>
<link rel="stylesheet" href="atlas-theme.css">
<link rel="stylesheet" href="data/reciprocal-seam-v3/tabs.css">
<link rel="stylesheet" href="atlas-visuals.css">
<link rel="stylesheet" href="openwave-lessons.css">
<script defer src="openwave-lessons.js"></script>
</head>
<body class="atlas-page"><main>
{header}
{tabs}
<article class="ow-page" aria-labelledby="ow-title">
<header class="ow-head">
{status_line(number, test["grade"], audit_revision)}
<h1 id="ow-title">{escape(title)}</h1>
<p class="ow-picture">{rich(lesson["picture"])}</p>
</header>
<section class="ow-part" aria-labelledby="ow-did">
<h2 id="ow-did">What the observers did</h2>
<figure class="ow-story">
<ol class="ow-frames">
{frames}
</ol>
<figcaption><span class="ow-kind" data-kind="schematic">Schematic drawing</span> {rich(lesson["caption"])}</figcaption>
</figure>
</section>
<section class="ow-part" aria-labelledby="ow-shows">
<h2 id="ow-shows">What it shows</h2>
{shows}
{chart}
</section>
{open_part}{sources}
<p class="test-links ow-links">{"".join(links)}</p>
<details class="visual-detail ow-measure"><summary>Measurements and controls</summary>
{measured}
</details>
</article>
</main></body>
</html>
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--evaluation", type=Path,
                        default=LOCAL_EVALUATION if LOCAL_EVALUATION.is_file() else None,
                        help="Compare grades with this law evaluation. By default use the adjacent research checkout when available.")
    args = parser.parse_args()
    index_path = ROOT / INDEX
    index = index_path.read_text()
    tests = Tests()
    tests.feed(index)
    if set(tests.rows) != set(range(1, 32)):
        raise SystemExit("The OpenWave index must contain all 31 tests")
    if re.search(r"\b\d+ demonstrated, \d+ partial(?:,| and) \d+ open\b", index, re.I):
        raise SystemExit("Keep grade tallies off the OpenWave index")
    evidence = {}
    if args.evaluation:
        evaluation = json.loads(args.evaluation.read_text())
        if evaluation["candidate"] != "reciprocal_seam":
            raise SystemExit("The Atlas requires the Reciprocal Seam evaluation")
        group = next(g for g in evaluation["requirements"] if g["id"] == "openwave")
        expected = {int(c["id"][3:]): c["status"].capitalize() for c in group["criteria"]}
        actual = {n: r["grade"] for n, r in tests.rows.items()}
        if actual != expected:
            raise SystemExit(f"OpenWave grade mismatch on rows {sorted(n for n in actual.keys() | expected.keys() if actual.get(n) != expected.get(n))}")
        evidence = {int(c["id"][3:]): c["row_review"] for c in group["criteria"]}
    catalogue = json.loads((ROOT / "data/openwave/lessons.json").read_text())
    updated_index, reviews = sync_reviews(index, evidence, catalogue)
    for number, row in re.findall(r'<tr id="row-(\d+)"[^>]*>(.*?)</tr>', index, re.S):
        grade = tests.rows[int(number)]["grade"]
        badge = f'<span class="test-grade" data-grade="{grade}">{grade}</span>'
        if row.count('class="test-grade"') != 1 or badge not in row.split("</td>", 1)[0]:
            raise SystemExit(f"Expected one visible Reciprocal Seam grade on row {number}, matching {grade}")
    # A local reading alone does not forecast OpenWave credit. Standalone
    # builds can check the grade but do not have a current research review.
    for n, row in tests.rows.items():
        graded = row["grade"] in {"Partial", "Demonstrated"}
        if evidence:
            eligible = graded and evidence[n]["expected_mark"] in {"⚠️", "✅"}
            if row["package"] != eligible:
                raise SystemExit(f"Row {n} package link disagrees with the local grade and OpenWave forecast")
        elif row["package"] and not graded:
            raise SystemExit(f"An open row cannot link a submission package (row {n})")
    PACKAGE_ROWS.update(n for n, r in tests.rows.items() if r["package"])
    header = re.search(r'<header class="atlas-masthead">.*?</header>', index, re.S).group()
    tabs = re.search(r'<nav class="rs3-tabs".*?</nav>', index, re.S).group()
    tabs = tabs.replace('aria-current="page"', 'aria-current="location"')
    audit_revision = catalogue["audit_revision"]
    if not re.fullmatch(r"[0-9a-f]{40}", audit_revision):
        raise SystemExit("The OpenWave audit must cite an immutable source revision")
    # A row of the index carries its summary and the Collider replay of the effect. Its explainer links the audit.
    for number, row in re.findall(r'<tr id="row-(\d+)"[^>]*>(.*?)</tr>', index, re.S):
        if row.count(f'href="https://ldc.floatingpragma.ai/?experiment=row-{number}"') != 1:
            raise SystemExit(f"OpenWave index row {number} must link to its Collider replay")
    mismatches = []
    if updated_index != index:
        if args.check:
            mismatches.append(index_path.name)
        else:
            index_path.write_text(updated_index)
    for number, test in tests.rows.items():
        audit_revision = catalogue.get("row_audit_revisions", {}).get(str(number), catalogue["audit_revision"])
        if not re.fullmatch(r"[0-9a-f]{40}", audit_revision):
            raise SystemExit(f"Invalid row {number} audit revision")
        path = ROOT / f"reciprocal-seam-row-{number}.html"
        # Companion notes carry the same grade and immutable audit link.
        notes = ROOT / f"reciprocal-seam-row-{number}-notes.html"
        if notes.is_file():
            saved = notes.read_text()
            updated, count = re.subn(
                rf'<p class="test-links" data-row-standing="{number}">.*?</p>',
                status_line(number, test["grade"], audit_revision), saved, flags=re.S,
            )
            if count != 1:
                raise SystemExit(f"Expected one row standing in {notes.name}")
            if saved != updated:
                if args.check:
                    mismatches.append(notes.name)
                else:
                    notes.write_text(updated)
        sources = source_links(number, catalogue["revision"], catalogue["sources"])
        lesson = catalogue["lessons"].get(str(number))
        if isinstance(lesson, dict):
            page = render(number, lesson, test, header, tabs, sources, audit_revision)
        elif lesson is not None:
            page = render_short(number, lesson, test, header, tabs, sources, audit_revision)
        else:
            page, count = re.subn(
                rf'<p class="test-links" data-row-standing="{number}">.*?</p>',
                status_line(number, test["grade"], audit_revision), path.read_text(), flags=re.S,
            )
            if count != 1:
                raise SystemExit(f"Expected one row standing in {path.name}")
            page, count = re.subn(r'<nav class="test-links ow-sources".*?</nav>', sources, page, flags=re.S)
            if count != 1:
                raise SystemExit(f"Expected one paper and record navigation in {path.name}")
        page = re.sub(rf'<p class="row-review" data-review="{number}">.*?</p>', '', page, flags=re.S)
        page, count = re.subn(rf'<p class="test-links" data-row-standing="{number}">.*?</p>',
                              lambda m: m[0] + reviews[number], page, flags=re.S)
        if count != 1:
            raise SystemExit(f"Expected one row standing in {path.name}")
        if f'href="https://ldc.floatingpragma.ai/?experiment=row-{number}"' not in page:
            raise SystemExit(f"{path.name} must link to its Collider replay")
        LessonAnchors(path.name).feed(page)
        if args.check:
            if not path.is_file() or path.read_text() != page:
                mismatches.append(path.name)
        elif not path.is_file() or path.read_text() != page:
            path.write_text(page)
    if mismatches:
        raise SystemExit("Rebuild changed lessons: " + ", ".join(mismatches))


if __name__ == "__main__":
    main()
