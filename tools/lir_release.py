"""Build the section of index.html that offers the run records of the repair law, release 20261227-lir-v1.

    python3 tools/lir_release.py                     validate the release on the CDN and the records API; no edits
    python3 tools/lir_release.py --write             rewrite the section between the release markers
    python3 tools/lir_release.py --base DIR_OR_URL --no-api-check [--write]
                                                     read release.json and manifest.json from a local copy
                                                     (a folder of the release, or a server of that folder)
    python3 tools/lir_release.py --write --replace OLD-RELEASE
                                                     put the section where the section between the markers
                                                     of OLD-RELEASE stands (once, when the page changes release)

Nothing is downloaded but release.json and manifest.json. The manifest must have the size and SHA-256
that release.json names, every run must carry a passed check and every file a size and a SHA-256, and
the records API must serve the same manifest with the same runs. Every link of the section points at
the public address of the release, whatever --base is: a section written from a local copy equals the
section written from the CDN once the CDN serves the same manifest.

Each run shows its identifier, the title of its run sheet, its screen, the pieces its run sheet calls
supplied, its check, the ZIP and every file with size, SHA-256 and link, the S3 path, the records API
and, for the native archives that the Collider replays, the Collider. A run that cites measurements
published on Earth is marked as a comparison and lists them by address; it quotes only the published
numbers that the comparison scores, and the release stores no laboratory data file.
"""
import argparse
import json
import re
from hashlib import sha256
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen

INDEX = Path(__file__).resolve().parents[1] / "index.html"
RELEASE = "20261227-lir-v1"
BASE = f"https://dovybzrnzxfo1.cloudfront.net/local-replays/level-indexed-repair/{RELEASE}/"
S3 = f"s3://oph-model-sim-universe-20261123/local-replays/level-indexed-repair/{RELEASE}/"
API = "https://ka7e2gruk9.execute-api.us-east-1.amazonaws.com/lir"
REPLAY = "https://ldc.floatingpragma.ai/?view=replay"
BEGIN, END = f"<!-- {RELEASE} -->", f"<!-- end {RELEASE} -->"
# The native archives in the replay view of the Collider (docs/kernel/level-indexed/replay-data.json there).
REPLAYED = ("LIR-01-WHOLE-L0", "LIR-01-WHOLE-L1", "LIR-01-WHOLE-L2", "LIR-01-WHOLE-L3", "LIR-01-WHOLE-L4", "LIR-01-WHOLE-L5",
            "LIR-01-PATCH-202", "LIR-01-PATCH-202-MUTE-FIFTH", "LIR-01-WHOLE-L4-REVERSE-PRIORITY", "LIR-01-WHOLE-L0-PLACEMENT-12")
# The Collider settles nine of them in the browser; it offers the archive of the sphere of size 5 as a download only.
DOWNLOAD_ONLY = ("LIR-01-WHOLE-L5",)
HEX = re.compile(r"[0-9a-f]{64}\Z")
IDENTIFIER = re.compile(r"[A-Z0-9][A-Z0-9-]{0,95}\Z")
FORM_OF_GROUP = {"rule-whole": "rule", "rule-patch": "rule", "rule-instrument": "rule", "sketch": "sketch", "earth-reference": "earth-reference",
                 "check": "check"}
# Words that the text rules of the page exclude. Run sheets are quoted as they are; a hit is reported.
BANNED = re.compile(r"\b(now|still|already|not yet|currently|latest)\b|\u2014|\u2013", re.I)


def check(ok, message):
    if not ok:
        raise ValueError(message)


def reader(base):
    """A function that returns the bytes of a file of the release from a folder, a URL or the CDN."""
    if base and not re.match(r"https?://", base):
        folder = Path(base)
        return lambda name: (folder / name).read_bytes()
    root = (base or BASE).rstrip("/") + "/"

    def fetch(name):
        with urlopen(Request(root + name, headers={"User-Agent": "oph-data-page/1"}), timeout=60) as response:
            return response.read()
    return fetch


def metadata(base, api):
    read = reader(base)
    release = json.loads(read("release.json"))
    check(release["release"] == RELEASE, "Wrong release")
    raw = read("manifest.json")
    digest = sha256(raw).hexdigest()
    check(len(raw) == release["manifest"]["bytes"] and digest == release["manifest"]["sha256"], "manifest.json does not match release.json")
    manifest = json.loads(raw)
    check(manifest["release"] == RELEASE and manifest["base_url"] == BASE, "Wrong manifest")
    runs = manifest["runs"]
    ids = [r["id"] for r in runs]
    check(len(set(ids)) == len(ids) and all(IDENTIFIER.match(i) for i in ids), "Run identifiers are not unique or not plain")
    check(set(manifest["groups"]) == {r["group"] for r in runs} and set(FORM_OF_GROUP) >= set(manifest["groups"]), "Unknown group")
    for r in runs:
        c = r["check"]
        check(c["ok"] is True and c["by"] in ("independent reader", "size and digest"), f"{r['id']}: its check did not pass")
        check(r["files"] and all(f["bytes"] >= 0 and HEX.match(f["sha256"]) for f in r["files"] + r.get("sharedFiles", [])),
              f"{r['id']}: a file without size or SHA-256")
        check(r["zip"]["path"] == f"zips/{r['id']}.zip" and HEX.match(r["zip"]["sha256"]), f"{r['id']}: no ZIP")
        check(isinstance(r.get("supplied"), list) and all(isinstance(s, str) and s for s in r["supplied"]), f"{r['id']}: no supplied list")
        check(all(x["run"] in ids for x in r.get("sharedFiles", []) + r.get("sharedHistories", []) + r.get("references", [])), f"{r['id']}: a link to an unknown run")
    check(all(i in ids and next(r for r in runs if r["id"] == i)["histories"] for i in REPLAYED), "A run that the Collider replays has no history here")
    checks = release["checks"]
    check(checks["runs"] == len(runs) and checks["files"] == sum(len(r["files"]) for r in runs)
          and checks["histories"] == sum(len(r["histories"]) for r in runs), "The counts of release.json do not match the manifest")
    if api:  # the records API must serve this very release
        with urlopen(Request(api, headers={"User-Agent": "oph-data-page/1"}), timeout=60) as response:
            served = json.loads(response.read())
        check(served["release"] == RELEASE and served["manifest"]["sha256"] == digest and [r["id"] for r in served["runs"]] == ids,
              "The records API serves another manifest; it rereads the release every two minutes")
    return release, manifest, digest


def fmt(n):
    return f"{n:,}"


def size(b):
    for unit, k in (("GB", 1e9), ("MB", 1e6), ("kB", 1e3)):
        if b >= k:
            return f"{b / k:.2f} {unit}"
    return f"{b} B"


def a(href, text):
    return f'<a href="{escape(href)}">{escape(text)}</a>'


def screen_text(run):
    """The screens of a run. A run with none reads published recordings only, or is a calculation."""
    parts = []
    for m in run["screen"].get("mounts") or []:
        text = f"Level {m['level']}, {m['domain']}"
        if m.get("homes") is not None:
            text += f", {fmt(m['homes'])} homes"
        parts.append(text)
    if parts:
        return "; ".join(parts)
    return "No screen: outside recordings only" if run.get("external_sources") else "No screen"


def file_item(href, name, nbytes, digest, note=""):
    return f'<li>{a(href, name)} · {size(nbytes)}{note}<br><code>{digest}</code></li>'


def files_block(r, by_id):
    rid = r["id"]
    items = [file_item(f"{BASE}runs/{rid}/{f['name']}", f["name"], f["bytes"], f["sha256"]) for f in r["files"]]
    for f in r.get("sharedFiles", []):
        if f["run"] == rid:
            note = f" · the same bytes as {escape(f['stored'][len(f'runs/{rid}/'):])}"
        else:
            note = f' · stored once, with <a href="#lir-run-{f["run"]}">{f["run"]}</a>'
        items.append(file_item(BASE + f["stored"], f["name"], f["bytes"], f["sha256"], note))
    for h in r.get("sharedHistories", []):
        stored = next(f for f in by_id[h["run"]]["files"] if f"runs/{h['run']}/{f['name']}" == h["stored"])
        items.append(file_item(BASE + h["stored"], stored["name"], stored["bytes"], stored["sha256"],
                               f' · history {escape(h["name"])}, the same history as <a href="#lir-run-{h["run"]}">{h["run"]}</a> and stored with it'))
    count = len(items)
    return (f'<details class="lir-more"><summary>{count} file{"s" if count != 1 else ""} and the S3 path</summary>\n'
            f'<ul class="lir-files">{"".join(items)}</ul>\n'
            f'<p class="release-line">S3 <code>{S3}runs/{rid}/</code></p></details>')


def cited_block(r):
    items = []
    for x in r.get("external_sources") or []:
        facts = [escape(x["version"])] if x.get("version") else []
        if x.get("bytes"):
            facts.append(size(x["bytes"]))
        head = a(x["address"], x["address"]) + (" · " + " · ".join(facts) if facts else "")
        digest = f'<br><code>{x["sha256"]}</code>' if x.get("sha256") else ""
        items.append(f'<li>{head}{digest}<br>{escape(x.get("note") or "")}</li>')
    n = len(items)
    return (f'<details class="lir-more"><summary>Published measurement{"s" if n != 1 else ""} cited by address · {n}</summary>\n'
            f'<ul class="lir-files">{"".join(items)}</ul></details>')


def row(r, by_id):
    rid = r["id"]
    head = f"<strong>{escape(rid)}</strong><span>{escape(r['title'])}</span>"
    compared = r["form"] == "earth-reference" or bool(r.get("external_sources"))
    if compared:
        head += '<span class="lir-mark">Comparison with published measurements</span>'
    if r.get("proposed"):
        head += "<span>Identifier awaiting the confirmation of the run's authors</span>"
    about = [f"<p>{escape(screen_text(r))}</p>",
             f'<p><b>Supplied</b>: {"; ".join(escape(s) for s in r["supplied"])}</p>']
    if compared and r.get("external_sources"):
        about.append(cited_block(r))
    if r.get("parent"):
        about.append(f'<p>Reads the acquisition of <a href="#lir-run-{r["parent"]}">{r["parent"]}</a></p>')
    named = list(dict.fromkeys(x["run"] for x in r.get("references", []) if x["run"] != rid))
    if named:
        about.append("<p>Its records name records of " + ", ".join(f'<a href="#lir-run-{x}">{x}</a>' for x in named) + "</p>")
    c = r["check"]
    if c["by"] == "independent reader":
        h = c.get("histories")
        about.append(f'<p>Check: an independent reader recomputes {fmt(h)} complete histor{"y" if h == 1 else "ies"}</p>' if h else
                     "<p>Check: an independent reader recomputes the counts from the files</p>")
    else:
        about.append("<p>Check: size and SHA-256 of every file</p>")
    z = r["zip"]
    links = [a(f"{API}/{rid}", "Records API"), a(f"{BASE}runs/{rid}/run.json", "run.json")]
    if rid in REPLAYED:
        links.append(a(REPLAY, "Collider (download only)" if rid in DOWNLOAD_ONLY else "Collider replay"))
    get = (f'{a(BASE + z["path"], z["path"].split("/")[-1])} · {size(z["bytes"])}<br><code>{z["sha256"]}</code>'
           f'<p>{" · ".join(links)}</p>{files_block(r, by_id)}')
    return (f'<tr id="lir-run-{rid}"><th scope="row">{head}</th>'
            f'<td data-label="Screen, supplied pieces, check">{"".join(about)}</td>'
            f'<td data-label="Download">{get}</td></tr>')


def group(key, title, runs, caption, by_id):
    total = sum(r["zip"]["bytes"] for r in runs)
    rows = "\n".join(row(r, by_id) for r in runs)
    return (f'<details id="lir-group-{key}"><summary>{escape(title)} · {len(runs)} run{"s" if len(runs) != 1 else ""} · {size(total)}</summary>\n'
            f'<table class="run-table">\n<caption>{escape(caption)}</caption>\n'
            '<thead><tr><th scope="col">Run</th><th scope="col">Screen, supplied pieces, check</th><th scope="col">Download</th></tr></thead>\n'
            f"<tbody>{rows}\n</tbody>\n</table></details>\n")


OPEN_TARGET = """<script>
(function () {
  function show() {
    var id = decodeURIComponent(location.hash.slice(1)), t = id && document.getElementById(id);
    for (var e = t; e; e = e.parentElement) if (e.tagName === 'DETAILS') e.open = true;
    if (t) t.scrollIntoView();
  }
  addEventListener('hashchange', show);
  show();
})();
</script>"""


def sizes(levels):
    """0, 1, 2 -> '0 to 2'; 0, 1, 4 -> '0, 1 and 4'."""
    if len(levels) > 2 and levels == list(range(levels[0], levels[-1] + 1)):
        return f"{levels[0]} to {levels[-1]}"
    return ", ".join(map(str, levels[:-1])) + " and " + str(levels[-1]) if len(levels) > 1 else str(levels[0])


def histories_sentence(runs):
    """Where the complete histories lie, and how many of them add a supplied controller or detector."""
    held = [r for r in runs if r["histories"]]
    groups = {r["group"] for r in held}
    if not groups <= {"rule-whole", "rule-patch", "rule-instrument"}:
        raise SystemExit(f"complete histories in the groups {sorted(groups)}: review the sentence on the histories")
    # a history covers the complete sphere of size L when it holds all 20 * 4**L homes of it
    whole = sorted({h["level"] for r in held for h in r["histories"] if h["homes"] == 20 * 4 ** h["level"]})
    bounded = sorted({h["level"] for r in held for h in r["histories"] if h["homes"] < 20 * 4 ** h["level"]})
    reach = []
    if whole:
        reach.append(f"the complete sphere{'s' if len(whole) > 1 else ''} of size {sizes(whole)}")
    if bounded:
        reach.append(f"bounded regions of the sphere{'s' if len(bounded) > 1 else ''} of size {sizes(bounded)}")
    added = sum(len(r["histories"]) for r in held if r["group"] == "rule-instrument")
    total = sum(len(r["histories"]) for r in held)
    if not added:
        return f"The complete histories hold the rule alone on {' and on '.join(reach)}."
    return (f"The complete histories hold the rule on {' and on '.join(reach)}: {fmt(total - added)} of them the rule alone, "
            f"{fmt(added)} the rule with a supplied controller or a mounted detector, which their entries name.")


def section(release, manifest, digest):
    runs = manifest["runs"]
    by_id = {r["id"]: r for r in runs}
    order = list(dict.fromkeys(r["group"] for r in runs))
    c = release["checks"]
    law = release["law"]
    body = "".join(group(key, manifest["groups"][key], [r for r in runs if r["group"] == key],
                         manifest["forms"][FORM_OF_GROUP[key]], by_id) for key in order)
    tools = " · ".join(a(BASE + t["path"], t["path"].split("/")[-1]) for t in release.get("tools", []))
    return f"""{BEGIN}
<section class="visual-section candidate" id="data-lir" aria-labelledby="lir-title">
<h2 id="lir-title">The repair law · {escape(law["name"])} v{escape(law["version"])}</h2>
<p class="law-line">{a(BASE + "README.md", "README")} · {a(API, "Records API")} · {a(REPLAY, "Replay in the Collider")} · {a(BASE + "manifest.json", "manifest.json")}</p>
<p class="law-line">Release {RELEASE}, revision {manifest["revision"]}: {fmt(len(runs))} runs, {fmt(c["histories"])} complete histories, {size(manifest["bytes"])} of record files. {histories_sentence(runs)} Every run lists the pieces it supplies.</p>
<p class="law-line">Three kinds of readings stay apart on this page. The readings of a run rest on the pieces that its entry lists as supplied. An outcome that a run infers for another apparatus is an inference of that run, on the same pieces. Measurements published by laboratories and surveys on Earth appear only in the comparisons, which cite them by address and quote only the published numbers they score; the release stores no laboratory data file.</p>
<p class="law-line">A count of credits is a register's own clock reading and no duration. A count of homes is no volume.</p>
<article class="visual-card release" id="lir-downloads">
<h3>Downloads and SHA-256</h3>
{body}</article>
<details><summary>Verify</summary>
<p>{a(BASE + "manifest.json", "manifest.json")} · {a(BASE + "release.json", "release.json")} · {a(BASE + "SHA256SUMS", "SHA256SUMS")} · {tools}</p>
<p class="release-line">SHA-256 of manifest.json<br><code>{digest}</code></p>
<pre><code>python3 tools/verify_release.py --local .
python3 tools/read_history.py runs/LIR-01-WHOLE-L0/level-0.npz --register 0
openssl dgst -sha256 zips/LIR-01-WHOLE-L0.zip</code></pre>
<p>The same files in S3, for an account with read access to the bucket</p>
<pre><code>aws s3 cp --recursive {S3} {RELEASE}/</code></pre>
<p>Checks of the release: an independent reader recomputes {fmt(c["histories"])} histories with {fmt(c["payments"])} payments, {fmt(c["payments_paired"])} of them paired with their credits; size and SHA-256 hold for all {fmt(c["files"])} record files.</p>
</details>
{OPEN_TARGET}
</section>
{END}"""


def style_report(html):
    """Banned words and the count of the law's name in the visible text of the section."""
    text = re.sub(r"<script>.*?</script>", " ", html, flags=re.S)
    text = re.sub(r"<code>.*?</code>|<[^>]+>", " ", text, flags=re.S)
    hits = sorted({m.group(0) for m in BANNED.finditer(text)})
    named = len(re.findall(r"level-indexed repair", text, flags=re.I))
    return hits, named


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", help="a folder of the release, or the address of a server of it (default: the CDN)")
    ap.add_argument("--api", default=API, help="the records API to ask for its manifest (default: %(default)s)")
    ap.add_argument("--no-api-check", action="store_true", help="skip the records API, for a local copy")
    ap.add_argument("--write", action="store_true", help="write the section into index.html")
    ap.add_argument("--replace", metavar="OLD-RELEASE", help="put the section where the markers of OLD-RELEASE stand")
    ap.add_argument("--index", type=Path, default=INDEX, help="the page to write (default: %(default)s)")
    args = ap.parse_args()
    release, manifest, digest = metadata(args.base, None if args.no_api_check else args.api)
    html = section(release, manifest, digest)
    hits, named = style_report(html)
    print(f"{len(manifest['runs'])} runs, {size(manifest['zip_bytes'])} in ZIPs, manifest {digest}"
          + ("" if args.no_api_check else ", served by the records API"))
    if hits or named != 1:
        print(f"text check: words {hits or 'none'}; the name of the law appears {named} times in the visible text")
    if not args.write:
        return
    page = args.index.read_text()
    old = (f"<!-- {args.replace} -->", f"<!-- end {args.replace} -->") if args.replace else (BEGIN, END)
    check(page.count(old[0]) == 1 and page.count(old[1]) == 1, f"index.html has no single pair of markers {old[0]}")
    if args.replace:
        check(BEGIN not in page, "index.html holds this release; write it without --replace")
    start, stop = page.index(old[0]), page.index(old[1]) + len(old[1])
    args.index.write_text(page[:start] + html + page[stop:])
    print(f"{args.index.name} written")


if __name__ == "__main__":
    main()
