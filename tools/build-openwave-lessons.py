"""Publish the short OpenWave lessons that use the shared visual format."""

import argparse
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
LOCAL_EVALUATION = ROOT.parent / "reverse-engineering-reality/model/candidate_laws/reciprocal_seam/EVALUATION.json"
RESEARCH = "https://github.com/FloatingPragma/observer-patch-holography/blob/main/model/candidate_laws/reciprocal_seam/"
M10 = "https://github.com/openwave-labs/openwave/blob/e1b8e71aad787f7918c3dfb083d44cc372adcc97/MODELS.md#oph-m10"


class Tests(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = {}
        self.current = None
        self.test = None

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "tr" and attrs.get("id", "").startswith("row-"):
            self.current = int(attrs["id"].removeprefix("row-"))
            if self.current in self.rows:
                raise ValueError(f"Duplicate OpenWave index row {self.current}")
            self.rows[self.current] = {"grade": attrs["data-grade"], "test": ""}
        if tag == "span" and "openwave-criterion" in attrs.get("class", "").split():
            self.test = self.rows[self.current]

    def handle_endtag(self, tag):
        if tag == "span":
            self.test = None
        if tag == "tr":
            self.current = None

    def handle_data(self, data):
        if self.test is not None:
            self.test["test"] += data


def audit_link(number, revision):
    return (f"https://github.com/FloatingPragma/observer-patch-holography/blob/{revision}"
            f"/model/candidate_laws/reciprocal_seam/openwave/solutions/row_{number:02d}.md")


def status_line(number, grade, audit_revision):
    evidence_label = "Evidence at the December audit" if number == 4 else "Audited evidence and open steps"
    official = "Partial" if number == 4 else "Not yet tested"
    return (
        f'<p class="test-links" data-row-standing="{number}">'
        f'<a href="reciprocal-seam-openwave.html#row-{number}">OpenWave row {number}</a>'
        f'<span class="test-grade" data-grade="{grade}">{grade} on Reciprocal Seam</span>'
        f'<a href="{M10}">Official M10 · {official} on Interval Echo</a>'
        f'<a href="{audit_link(number, audit_revision)}">{evidence_label}</a></p>'
    )


def source_links(number, revision, sources):
    paper, page, section, label, record, *paper_pin = sources[str(number)]
    paper_revision = paper_pin[0] if paper_pin else revision
    paper_url = f"https://cdn.jsdelivr.net/gh/FloatingPragma/observer-patch-holography@{paper_revision}/paper/{paper}.pdf#page={page}"
    record_url = f"https://github.com/FloatingPragma/observer-patch-holography/blob/{revision}/model/candidate_laws/reciprocal_seam/{record}"
    return (f'<nav class="test-links ow-sources" aria-label="Paper and experiment records">'
            f'<a href="{escape(paper_url)}">Paper · {escape(section)} (PDF, p. {page})</a>'
            f'<a href="{escape(record_url)}">Records · {escape(label)}</a></nav>')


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


def render(number, lesson, test, header, tabs, sources, audit_revision):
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--evaluation", type=Path,
                        default=LOCAL_EVALUATION if LOCAL_EVALUATION.is_file() else None,
                        help="Compare grades with this law evaluation. By default use the adjacent research checkout when available.")
    args = parser.parse_args()
    index = (ROOT / "reciprocal-seam-openwave.html").read_text()
    tests = Tests()
    tests.feed(index)
    if set(tests.rows) != set(range(1, 32)):
        raise SystemExit("The OpenWave index must contain all 31 tests")
    grades = [row["grade"] for row in tests.rows.values()]
    summary = ", ".join(f"{grades.count(grade)} {grade}" for grade in ("Demonstrated", "Partial", "Open"))
    pattern = r'(<strong id="grade-counts">)[^<]*(</strong>)'
    rebuilt, matches = re.subn(pattern, lambda m: m[1] + summary + m[2], index)
    tallies = re.findall(r"\b\d+ demonstrated, \d+ partial(?:,| and) \d+ open\b", rebuilt, re.I)
    if len(tallies) != 1:
        raise SystemExit("Keep one grade tally on the OpenWave index")
    if matches != 1:
        raise SystemExit("The OpenWave index needs one grade summary")
    if rebuilt != index:
        if args.check:
            raise SystemExit("The OpenWave grade summary is out of date")
        (ROOT / "reciprocal-seam-openwave.html").write_text(rebuilt)
        index = rebuilt
    if args.evaluation:
        evaluation = json.loads(args.evaluation.read_text())
        if evaluation["candidate"] != "reciprocal_seam":
            raise SystemExit("The Atlas requires the Reciprocal Seam evaluation")
        group = next(g for g in evaluation["requirements"] if g["id"] == "openwave")
        expected = {int(c["id"][3:]): c["status"].capitalize() for c in group["criteria"]}
        actual = {n: r["grade"] for n, r in tests.rows.items()}
        if actual != expected:
            raise SystemExit(f"OpenWave grade mismatch on rows {sorted(n for n in actual.keys() | expected.keys() if actual.get(n) != expected.get(n))}")
    header = re.search(r'<header class="atlas-masthead">.*?</header>', index, re.S).group()
    tabs = re.search(r'<nav class="rs3-tabs".*?</nav>', index, re.S).group()
    tabs = tabs.replace('aria-current="page"', 'aria-current="location"')
    catalogue = json.loads((ROOT / "data/openwave/lessons.json").read_text())
    audit_revision = catalogue["audit_revision"]
    if not re.fullmatch(r"[0-9a-f]{40}", audit_revision):
        raise SystemExit("The OpenWave audit must cite an immutable source revision")
    # A row of the index carries its summary and the Collider replay of the effect. Its explainer links the audit.
    for number, row in re.findall(r'<tr id="row-(\d+)"[^>]*>(.*?)</tr>', index, re.S):
        if row.count(f'href="https://ldc.floatingpragma.ai/?experiment=row-{number}"') != 1:
            raise SystemExit(f"OpenWave index row {number} must link to its Collider replay")
    mismatches = []
    for number, test in tests.rows.items():
        path = ROOT / f"reciprocal-seam-row-{number}.html"
        sources = source_links(number, catalogue["revision"], catalogue["sources"])
        if str(number) in catalogue["lessons"]:
            page = render(number, catalogue["lessons"][str(number)], test, header, tabs, sources, audit_revision)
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
        if f'href="https://ldc.floatingpragma.ai/?experiment=row-{number}"' not in page:
            raise SystemExit(f"{path.name} must link to its Collider replay")
        if args.check:
            if not path.is_file() or path.read_text() != page:
                mismatches.append(path.name)
        else:
            path.write_text(page)
    if mismatches:
        raise SystemExit("Rebuild changed lessons: " + ", ".join(mismatches))


if __name__ == "__main__":
    main()
