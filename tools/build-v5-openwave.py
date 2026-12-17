"""Render the OpenWave tab for the reciprocal seam law from the public RER evaluation.

The reciprocal seam is registered in RER as reciprocal_seam_v5. The tab lives at
reciprocal-seam-openwave.html. The earlier address reciprocal-seam-v5-openwave.html
is a redirect stub written by the same script. The v3 table is kept at
reciprocal-seam-v3-openwave.html and is maintained by tools/build-openwave-lessons.py.

Python 3.10+, standard library. From experiment-atlas run
    python3 tools/build-v5-openwave.py --write
    python3 tools/build-v5-openwave.py --check
The default input is in the sibling reverse-engineering-reality checkout.
Use --evaluation FILE for a separate copy of v5/EVALUATION.json.
"""

import argparse
import json
from collections import Counter
from html import escape
from pathlib import Path, PurePosixPath

ATLAS = Path(__file__).resolve().parents[1]
LAW = "model/candidate_laws/reciprocal_seam_v5"
SOURCE = ATLAS.parent / "reverse-engineering-reality" / LAW / "EVALUATION.json"
OUTPUT = ATLAS / "reciprocal-seam-openwave.html"
ALIAS = ATLAS / "reciprocal-seam-v5-openwave.html"
EARLIER = "reciprocal-seam-v3-openwave.html"
REPO = "https://github.com/FloatingPragma/observer-patch-holography"
BLOB = REPO + "/blob/main/"
V5 = BLOB + LAW
OW = "https://github.com/openwave-labs/openwave"

GROUPS = (
    ("electron", "Electron", 1, 7),
    ("spectrum", "Full particle spectrum", 8, 19),
    ("forces", "Forces", 20, 28),
    ("waves", "Waves and quantum emergence", 29, 31),
)
GRADES = {"demonstrated": "Demonstrated", "partial": "Partial", "open": "Open"}
MARKS = {"⚠️": "Partial credit", "🚧": "No credit", "✅": "Full credit"}
# Only these four scoped replays have a reviewed v5 packet and an Atlas page.
# The local grade and forecast always come from the input, including on these rows.
EXPLAINERS = {4, 13, 14, 30}
REGISTRATIONS = {
    4: ("Longer paths", "?mode=world&view=replays&study=third-observer"),
    13: ("World reader", "?mode=world&view=sky&origin=1597151118"),
    14: ("World reader", "?mode=world&view=sky&origin=1597151118"),
}
CLOCK = "reciprocal-seam-v5-field-clock.html"


def read(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if (
        data["candidate"] != "reciprocal_seam_v5"
        or data["schema"] != "oph.law_evaluation.v2"
    ):
        raise ValueError(f"Expected a Reciprocal Seam v5 evaluation in {path}")
    (group,) = [g for g in data["requirements"] if g["id"] == "openwave"]
    rows = sorted(group["criteria"], key=lambda r: r["upstream_number"])
    if len(rows) != 31:
        raise ValueError("Expected exactly 31 OpenWave criteria")
    for n, row in enumerate(rows, 1):
        review = row["row_review"]
        src = review["source"]
        if not (
            row["upstream_number"] == n
            and row["id"] == f"OW-{n:02d}"
            and row["status"] in GRADES
            and review["expected_mark"] in MARKS
            and all(
                v.strip()
                for v in (
                    row["title"],
                    row["requires"],
                    review["reading"],
                    review["limit"],
                )
            )
            and src in row["evidence"]
            and src.startswith(LAW + "/")
            and ".." not in PurePosixPath(src).parts
        ):
            raise ValueError(f"Missing or inconsistent v5 review for row {n}")
        # A section link points directly to one test in a shared review.
        source_file = PurePosixPath(src.partition("#")[0]).relative_to(LAW)
        if path == SOURCE and not (path.parent / source_file).is_file():
            raise ValueError(f"Missing evidence file for {row['id']}: {src}")
    return rows, group["source_revision"]


def collider(label, endpoint):
    return (
        f'<a class="external-link" href="https://ldc.floatingpragma.ai/v5/{escape(endpoint)}"'
        f' target="_blank" rel="noopener" title="External site, opens in a new tab">{label}</a>'
    )


def render_row(row, models):
    n = row["upstream_number"]
    grade = GRADES[row["status"]]
    review = row["row_review"]
    mark = review["expected_mark"]
    title = escape(row["title"])
    source = BLOB + escape(review["source"])
    test = next(url for url in row["sources"] if "/MODELS.md#L" in url)
    # Use the evaluation's common rubric revision even for a row with older review links.
    test = models + "#" + escape(test.split("#")[-1])
    destination = source
    links = [f'<a href="{source}">Evidence for {row["id"]}</a>']
    if experiment := review.get("ldc_experiment"):
        url = experiment["url"]
        root = "https://ldc.floatingpragma.ai/v5/"
        if not url.startswith(root) or not ("#" in url or "?" in url):
            raise ValueError(f"Expected a stored v5 experiment for {row['id']}")
        links.insert(0, collider(escape(experiment["label"]), url.removeprefix(root)))
    if n in EXPLAINERS and grade in ("Partial", "Demonstrated") and mark in ("⚠️", "✅"):
        destination = f"reciprocal-seam-v5-openwave-{n:02d}.html"
        if not (ATLAS / destination).is_file():
            raise ValueError(f"Missing explainer for {row['id']}")
        links.append(f'<a href="{REPO}/tree/main/openwave/{n}/v5">Held package</a>')
        if n in REGISTRATIONS:
            links.append(collider(*REGISTRATIONS[n]))
    if n in (3, 14, 15):
        links.append(f'<a href="{CLOCK}">Two-neighbour clock</a>')
    followups = {
        4: ("row_04/PAIR_REVIEW", "Independent review"),
        13: ("baryons/REJOIN", "The companion test"),
        14: ("baryons/REACTION", "What charge can fix"),
        15: ("baryons/REVERSE", "An independent return test"),
        23: ("action/return_kernel", "Reading three distances"),
        26: ("world/rim", "The boundary detector"),
        27: ("row_27/exterior_clocks", "A clock and a light ray"),
    }
    if n in followups:
        path, label = followups[n]
        links.append(f'<a href="{V5}/openwave/{path}.md">{label}</a>')
    if n in (14, 26):
        path, label = (
            ("FIELD", "Ten detector settings")
            if n == 14
            else ("EXIT", "Six outside listeners")
        )
        links.append(f'<a href="{BLOB}{LAW}/openwave/world/{path}.md">{label}</a>')
    return f"""<tr id="row-{n}" role="row" data-grade="{grade}">
<td class="row-number" role="cell"><span class="number-label">{row["id"]}</span><span class="test-grade" data-grade="{grade}">{grade}</span></td>
<th class="criterion" role="rowheader" scope="row"><a href="{destination}">{title}</a>
<span class="forecast">Forecast <span aria-hidden="true">{mark}</span> {MARKS[mark]}</span>
<details class="benchmark-detail"><summary>What the test asks<span class="for-reader"> for {row["id"]}</span></summary>
<p>{escape(row["requires"])}</p><a href="{test}">OpenWave criterion {n}</a></details></th>
<td class="evidence" role="cell"><p class="row-summary">{escape(review["reading"])}</p>
<p class="next"><strong>Next</strong> {escape(review["limit"])}</p>
<p class="benchmark-links">{" · ".join(links)}</p></td>
</tr>"""


def render(rows, revision):
    models = f"{OW}/blob/{revision}/MODELS.md"
    nav, sections = [], []
    for key, title, first, last in GROUPS:
        nav.append(f'<a href="#{key}">{title}</a>')
        items = "\n".join(render_row(r, models) for r in rows[first - 1 : last])
        sections.append(f"""<section id="{key}" aria-labelledby="{key}-title">
<h2 id="{key}-title">{title}</h2>
<table class="openwave-tests" role="table" aria-labelledby="{key}-title">
<thead role="rowgroup"><tr role="row">
<th role="columnheader" scope="col">Row / local grade</th>
<th role="columnheader" scope="col"><a href="{models}#simplest-test-per-criterion">OpenWave criterion</a> and forecast</th>
<th role="columnheader" scope="col"><a href="{V5}/openwave/README.md">Experimental evidence</a></th>
</tr></thead><tbody role="rowgroup">
{items}
</tbody></table>
</section>""")
    grades = Counter(r["status"] for r in rows)
    buttons = ['<button type="button" value="all" aria-pressed="true">All</button>']
    for status, grade in GRADES.items():
        if grades[status]:
            buttons.append(
                f'<button type="button" value="{grade}" aria-pressed="false">{grade}</button>'
            )
    tables = "\n".join(sections)
    return f"""<!doctype html>
<!-- Generated by tools/build-v5-openwave.py from reciprocal_seam_v5/EVALUATION.json, the reciprocal seam law. -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>OpenWave · Observer Patch Holography experiments</title>
<meta name="description" content="Internal evaluation, not the official OpenWave assessment: our own grades and forecasts for the 31 OpenWave tests on the reciprocal seam law. The OpenWave team has not reviewed or verified them.">
<link rel="canonical" href="https://floatingpragma.ai/experiments/reciprocal-seam-openwave.html">
<link rel="stylesheet" href="atlas-theme.css">
<link rel="stylesheet" href="data/reciprocal-seam-v3/tabs.css">
<link rel="stylesheet" href="atlas-visuals.css">
<link rel="stylesheet" href="openwave-index.css?v=4">
<script defer src="openwave-index.js?v=3"></script>
<style>
.openwave-tests .forecast {{ display:block; margin-top:.35rem; color:var(--ink); font-size:.87rem; font-weight:400 }}
.openwave-tests .criterion {{ overflow-wrap:anywhere }}
.openwave-tests .benchmark-detail {{ font-size:.88rem; font-weight:400 }}
.openwave-tests .benchmark-detail p {{ margin:.35rem 0 }}
.openwave-tests .next {{ margin:.35rem 0 0 }}
.openwave-tests .next strong {{ margin-right:.25rem; color:var(--muted); font:500 .83rem var(--mono) }}
.openwave-tests .benchmark-links {{ line-height:1.8; margin:.42rem 0 0 }}
.benchmark-overview .openwave-intro {{ margin-block:1rem }}
.benchmark-overview .visual-controls button {{ min-height:2.7rem }}
.benchmark-overview :focus-visible {{ outline:2px solid var(--accent); outline-offset:3px }}
</style>
</head>
<body class="atlas-page">
<main>
<header class="atlas-masthead"><div class="atlas-brand"><a href="index.html"><svg class="atlas-mark" viewBox="0 0 15 14" aria-hidden="true" fill="currentColor" shape-rendering="crispEdges"><path d="M6 0h3v2H6z M5 2h5v2H5z M4 4h3v2H4z M8 4h3v2H8z M3 6h3v2H3z M9 6h3v2H9z M2 8h3v2H2z M10 8h3v2h-3z M1 10h3v2H1z M11 10h3v2h-3z M0 12h3v2H0z M12 12h3v2h-3z"/></svg>Observer Patch Holography experiments</a></div><nav class="atlas-utilities" aria-label="Atlas resources"><a href="lss202-data.html">Simulation Data</a><a href="https://ldc.floatingpragma.ai/" class="external-link" target="_blank" rel="noopener" title="External site, opens in a new tab">Large Defect Collider</a></nav></header>
<nav class="rs3-tabs" aria-label="Atlas sections"><a href="index.html">Overview</a><a href="reciprocal-seam-history.html">Universe History</a><a href="reciprocal-seam-gravity.html">Gravity and Dark Matter</a><a href="reciprocal-seam-openwave.html" aria-current="page">OpenWave</a></nav>
<article class="benchmark-overview" aria-labelledby="v5-title">
<header class="atlas-intro"><h1 id="v5-title">OpenWave</h1>
<p class="benchmark-lead">We grade the 31 OpenWave tests on the reciprocal seam law. The 3+1D field under study is the world observers reconstruct holographically from their records on the settled sphere. Explore it in {collider("LDC Holographic world", "?mode=world")}.</p>
<p>A detector tells an observer which outcomes it can distinguish. Each observer keeps its own <a href="{CLOCK}">clock</a>. Shared spacetime describes the events they can compare. The <a href="{V5}/openwave/world/README.md">evidence</a> distinguishes archived observations from fresh experiments at reconstructed locations.</p>
<aside class="openwave-notice" role="note" aria-labelledby="openwave-notice-title">
<p class="notice-title" id="openwave-notice-title">Internal evaluation, not the official OpenWave assessment</p>
<p>We graded <a href="{OW}">OpenWave’s criteria</a> ourselves on the <a href="{V5}/README.md">reciprocal seam law</a>. The OpenWave team has not reviewed or verified these grades or forecasts. OpenWave’s official assessment of OPH is its M10 column, on Interval Echo.</p>
<p class="notice-links"><a href="{OW}/blob/main/MODELS.md#oph-m10">Official OPH (M10) assessment</a> · <a href="{OW}/blob/main/MODELS.md">OpenWave model comparison table</a> · <a href="{OW}/blob/main/openwave/xperiments/m10_oph/__M10_model_briefing.md">M10 model briefing</a></p>
</aside></header>
<nav class="openwave-sections" aria-label="Benchmark groups">{" ".join(nav)} <a href="#row-26">Gravity tests (26–27)</a> <a href="#earlier-laws">Earlier laws</a></nav>
<div class="visual-controls" role="group" data-bench-filter hidden aria-label="Filter by local grade"><span class="filter-label">Show local grades</span>
{" ".join(buttons)}
<output class="for-reader" data-filter-status aria-live="polite"></output></div>
<details class="openwave-intro"><summary>Why can a local Partial carry a no-credit forecast?</summary>
<p>The <strong>local grade</strong> describes the evidence. Demonstrated means the result holds on the stated preparation. Partial means the experiment establishes one part of the reading. Open means a decisive measurement or implication is missing.</p>
<p>The <strong>forecast</strong> estimates what OpenWave would credit. A reading fixed by a declaration, or a missing reading, earns no credit (🚧). A reading produced with a supplied part may earn partial credit (⚠️). Full credit (✅) requires the process to supply the reading on its own. All linked packages are on hold.</p>
<p>In the <a href="{V5}/openwave/world/README.md">holographic reconstruction</a>, seven receivers compare the opening records of named homes. Later releases on prepared copies are simulated follow-ups. The receivers’ individual counts do not supply a common elapsed time. {collider("Explore the Collider world", "?mode=world")}</p>
</details>
{tables}
<footer class="openwave-intro">
<p><a href="{V5}/EVALUATION.json">Evaluation data</a> · <a href="{V5}/SCORECARD.md#openwave-empirical-criteria">Research scorecard</a> · <a href="{V5}/SPEC.md">The reciprocal seam law</a></p>
<p id="earlier-laws"><strong>Earlier laws.</strong> <a href="{EARLIER}">OpenWave table for v3</a> · <a href="{BLOB}model/candidate_laws/reciprocal_seam_v4/SCORECARD.md#openwave-empirical-criteria">v4 scorecard</a></p>
<p><small>Criteria adapted from <a href="{models}#simplest-test-per-criterion">OpenWave</a> © 2025 The OpenWave Authors. <a href="data/openwave/LICENSE">Apache License 2.0</a> · <a href="data/openwave/NOTICE">Attribution notice</a>.</small></p>
</footer>
</article>
</main>
</body>
</html>
"""


ALIAS_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>OpenWave · Observer Patch Holography experiments</title>
<link rel="canonical" href="https://floatingpragma.ai/experiments/reciprocal-seam-openwave.html">
<script>
  const target = new URL("reciprocal-seam-openwave.html", window.location.href);
  target.search = window.location.search;
  target.hash = window.location.hash;
  window.location.replace(target.href);
</script>
<noscript><meta http-equiv="refresh" content="0; url=reciprocal-seam-openwave.html"></noscript>
</head>
<body><p><a href="reciprocal-seam-openwave.html">Open the OpenWave tab</a></p></body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true", help="generate the v5 table")
    action.add_argument(
        "--check", action="store_true", help="verify the generated page is current"
    )
    parser.add_argument("--evaluation", type=Path, default=SOURCE)
    args = parser.parse_args()
    content = render(*read(args.evaluation)).encode("utf-8")
    if not (ATLAS / CLOCK).is_file():
        parser.error(f"Missing {CLOCK}")
    if not (ATLAS / EARLIER).is_file():
        parser.error(f"Missing {EARLIER}")
    alias = ALIAS_PAGE.encode("utf-8")
    if args.write:
        OUTPUT.write_bytes(content)
        ALIAS.write_bytes(alias)
    elif not OUTPUT.exists() or OUTPUT.read_bytes() != content:
        parser.error(f"{OUTPUT.name} is stale. Run tools/build-v5-openwave.py --write")
    elif not ALIAS.exists() or ALIAS.read_bytes() != alias:
        parser.error(f"{ALIAS.name} is stale. Run tools/build-v5-openwave.py --write")
    print(
        f"{OUTPUT.name} {'written' if args.write else 'checked'} against {args.evaluation}"
    )


if __name__ == "__main__":
    main()
