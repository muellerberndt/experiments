"""Build the Spindle and Loom download cards from public metadata only.

    python3 tools/settled_release.py                    # validate, no edits
    python3 tools/settled_release.py --metadata PATH    # local copy of the CDN tree
    python3 tools/settled_release.py --write            # after verifying the objects

The final command updates index.html only for a complete release. No archive is
downloaded or published here. Use the default public source for the final check.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.request import urlopen


INDEX = Path(__file__).resolve().parents[1] / "index.html"
RELEASE = "20261219-settled-v1"
BASE = f"https://dovybzrnzxfo1.cloudfront.net/local-replays/unison-spindle/{RELEASE}/"
LAWS = {"spindle": "reference law", "loom": "control"}
SEEDS = (1801, 2801, 3801, 41001)
FILES = ("home.json", "pass.npz", "versions.npz", "receipts.json")
# The public CDN rejects whole-object requests above 50 GB.
RANGE_ONLY = 50_000_000_000
BEGIN = f"<!-- {RELEASE} -->"
END = f"<!-- end {RELEASE} -->"
ARCHIVE = '<section aria-labelledby="archive-title"'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def metadata(folder):
    def read(name):
        if folder:
            return (folder / name).read_bytes()
        with urlopen(BASE + name, timeout=30) as response:
            return response.read(1024 * 1024)

    release = json.loads(read("release.json"))
    check(release["release"] == RELEASE, "Wrong release")
    check(sha256(read("platform.json")).hexdigest() == release["platform_json"]["sha256"],
          "Platform metadata does not match release.json")
    result = {}
    for law in LAWS:
        meta = release["laws"][law]
        name = f"{law}/manifest.json"
        raw = read(name)
        check(meta["manifest"] == name and meta["bytes"] == len(raw)
              and sha256(raw).hexdigest() == meta["sha256"], f"Stale or mismatched {name}")
        manifest = json.loads(raw)
        check(manifest["key"] == law and len(manifest["runs"]) == meta["runs"],
              f"Wrong law or run count in {name}")
        result[law] = manifest, meta["sha256"]
    return result


def validate(data):
    runs = data["spindle"][0]["runs"]
    top = max(r["level"] for r in runs.values())
    check(0 <= top <= 6, "Unexpected level")
    expected = {f"L{level}-{base+level}" for level in range(top+1) for base in SEEDS}
    for law, (manifest, _) in data.items():
        check(manifest["runs"].keys() == expected, f"Incomplete {law} bookings")
        check(sorted(manifest["files_per_run"]) == sorted(FILES), f"Unexpected {law} file list")
        for key, run in manifest["runs"].items():
            n = 20 * 4 ** run["level"]
            counts = run["final_load_counts"]
            check(key == f'L{run["level"]}-{run["seed"]}' and run["homes"] == n
                  and run["settled"] and sum(counts.values()) == n
                  and min(counts["double"], counts["vacancy"]) == 0,
                  f"Invalid settlement for {law}/{key}")
            check(re.fullmatch("[a-f0-9]{64}", run["active_sha256"])
                  and [r["receiver"] for r in run["receipts"]] == [0, n-1]
                  and all(r["active_sha256"] == run["active_sha256"]
                          and r["last_repair"] == run["active_writes"] for r in run["receipts"]),
                  f"Receiver disagreement for {law}/{key}")
            check(run["files"].keys() == set(FILES)
                  and all(f["bytes"] > 0 and re.fullmatch("[a-f0-9]{64}", f["sha256"])
                          for f in run["files"].values()), f"Invalid files for {law}/{key}")
            check(run["files"]["home.json"] == runs[key]["files"]["home.json"],
                  f"Different integer histories for {key}")
        covered = []
        for name, archive in manifest["zips"].items():
            check(all(name in (f"{law}-{key}.zip", f"{law}-{key.split('-')[0]}.zip")
                      for key in archive["runs"])
                  and archive["path"] == f"{law}/zips/{name}" and archive["bytes"] > 0
                  and re.fullmatch("[a-f0-9]{64}", archive["sha256"]) and archive["runs"],
                  f"Invalid ZIP metadata for {name}")
            covered.extend(archive["runs"])
        for name, skipped in manifest.get("zips_not_written", {}).items():
            key, = skipped["runs"]
            files = manifest["runs"][key]["files"]
            check(name == f"{law}-{key}.zip" and skipped["bytes"] == sum(f["bytes"] for f in files.values()),
                  f"Invalid individual downloads for {law}/{key}")
            covered.append(key)
        check(sorted(covered) == sorted(expected), f"Missing or duplicate download membership for {law}")
    return top


def size(n):
    if n < 1000:
        return f"{n} B"
    for unit in ("kB", "MB", "GB", "TB"):
        n /= 1000
        if n < 1000:
            return f"{n:.2f} {unit}"
    raise ValueError("Unexpected archive size")


def section(law, manifest, digest, top):
    title = "Unison " + law.title()
    runs, zips = manifest["runs"], manifest["zips"]
    separate = manifest.get("zips_not_written", {})
    total = size(sum(z["bytes"] for z in zips.values()))
    theory = "https://github.com/FloatingPragma/observer-patch-holography/tree/main/model/candidate_laws"
    headers = '<thead><tr><th scope="col">Run</th><th scope="col">Homes</th><th scope="col">Active writes</th><th scope="col">Strict repairs</th></tr></thead>'

    def row(key, label):
        r = runs[key]
        return f'''<tr id="{law}-run-{key}"><th scope="row">{label}</th><td data-label="Homes">{r['homes']:,}</td><td data-label="Active writes">{r['active_writes']:,}</td><td data-label="Strict repairs">{r['strict_repairs']:,}</td></tr>'''

    html = [f'''<section class="visual-section candidate" id="data-{law}" aria-labelledby="settled-{law}-title">
<h2 id="settled-{law}-title">{title} · {LAWS[law]}</h2>
<p class="law-line">{len(runs)} settled spheres, Levels 0 to {top} · <a href="{theory}/unison_{law}/">Law and analysis</a></p>
<article class="visual-card release" id="settled-{law}">
<h3>Downloads and SHA-256</h3>
<details><summary>{len(zips)} ZIPs · {total}</summary>
<table class="run-table">
<caption>Each run links to the receipts of home 0 and the last home.</caption>
{headers}''']
    for name, archive in sorted(zips.items()):
        html.append(f'''<tbody><tr><th colspan="4" scope="rowgroup"><a href="{BASE}{archive['path']}">{name}</a> · {size(archive['bytes'])}<br><code>{archive['sha256']}</code></th></tr>''')
        for key in sorted(archive["runs"]):
            html.append(row(key, f'<a href="{BASE}{law}/{key}/receipts.json">{key}</a>'))
        html.append("</tbody>")
    html.append("</table></details>")
    verify = ""
    if separate:
        amount = size(sum(item["bytes"] for item in separate.values()))
        html.append(f'''<details><summary>Level 6 · {len(separate)} runs · {amount}</summary>
<p class="release-line">Over 50 GB · <a href="download.py" download>download.py</a> for macOS or Linux. Each command resumes and verifies one run.</p>
<table class="run-table">{headers}''')
        for item in sorted(separate.values(), key=lambda x: x["runs"]):
            key, = item["runs"]
            html.append("<tbody>" + row(key, key))
            html.append('<tr><td colspan="4" style="grid-column:1/-1">')
            for name in FILES:
                file = runs[key]["files"][name]
                if file["bytes"] > RANGE_ONLY:
                    link = f'{name} · <code>python3 download.py {law} {key}</code>'
                else:
                    link = f'<a aria-label="{key} {name}" href="{BASE}{law}/{key}/{name}">{name}</a>'
                html.append(f'''<p class="release-line">{link} · {size(file['bytes'])}<br><code>{file['sha256']}</code></p>''')
            html.append("</td></tr></tbody>")
        html.append("</table></details>")
        verify = f'<p>In one run folder</p><pre><code>openssl dgst -sha256 {" ".join(FILES)}</code></pre>'
    html.append(f'''</article>
<details><summary>Verify</summary>
<p><a href="{BASE}{law}/manifest.json">manifest.json</a> · <a href="{BASE}release.json">Release</a> · <a href="{BASE}platform.json">Platform</a></p>
<pre><code>openssl dgst -sha256 manifest.json {law}-*.zip</code></pre>
<p class="release-line">SHA-256 of manifest.json<br><code>{digest}</code></p>{verify}
</details></section>''')
    return "\n".join(html)


def render(page, data, top):
    """Keep the slice, earlier bundles, run anchors and archive intact."""
    block = "\n".join([BEGIN, *(section(law, *data[law], top) for law in LAWS), END])
    if BEGIN in page:
        left, rest = page.split(BEGIN, 1)
        return left + block + rest.split(END, 1)[1]
    nav = '<nav aria-label="Laws" class="test-links">'
    left, rest = page.split(nav, 1)
    content = rest.split("</header>", 1)[1]
    current, archive = content.split(ARCHIVE, 1)
    cut = current.index('<section aria-labelledby="spindle-title"')
    previous = current[cut:]
    for law in LAWS:
        marker = f'id="data-{law}"'
        check(previous.count(marker) == 1, f"Missing original {law} section")
        previous = previous.replace(marker, f'id="previous-{law}"')
    return (left + nav + '<a href="#data-spindle">Spindle</a><a href="#data-loom">Loom</a>'
            '<a href="#data-slice202">Level 202 slice</a><a href="#archive">Archive</a></nav>\n'
            '</header>\n' + block + current[:cut] +
            '\n<details><summary>Earlier Spindle and Loom downloads · Levels 1 and 2</summary>\n'
            + previous + '\n</details>\n' + ARCHIVE + archive)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", type=Path, help="Root of a local release tree")
    parser.add_argument("--write", action="store_true", help="Update index.html after object verification")
    args = parser.parse_args()
    try:
        data = metadata(args.metadata)
        top = validate(data)
        original = INDEX.read_text()
        page = render(original, data, top)
        check(page == render(page, data, top), "Rendering is not idempotent")
        ids = re.findall(r'\bid="([^"]+)"', page)
        check(len(set(ids)) == len(ids) and set(re.findall(r'\bid="([^"]+)"', original)) <= set(ids),
              "Duplicate or missing HTML anchors")
        for law, (manifest, digest) in data.items():
            files = len(manifest.get("zips_not_written", {})) * len(FILES)
            print(law, len(manifest["runs"]), "runs,", len(manifest["zips"]), "ZIPs,", files, "individual files,", digest)
        if args.write:
            check(top == 6, f"Only Levels 0–{top} are available. No update made.")
            INDEX.write_text(page)
        print("index.html matches" if page == INDEX.read_text() else "In-memory preview only")
    except (OSError, KeyError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
