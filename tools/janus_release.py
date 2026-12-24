"""Build the Janus download cards of index.html from the public metadata of the release.

    python3 tools/janus_release.py                    # validate against the CDN, no edits
    python3 tools/janus_release.py --metadata PATH    # a local copy of release.json and manifest.json
    python3 tools/janus_release.py --write            # rewrite the section between the release markers

Nothing is downloaded but release.json and manifest.json. The manifest must have the size
and SHA-256 that release.json names, every run in it must carry a passed check of its
delivery, and the release must name its checks against the law's own code with no
author differing.
"""
import argparse
from hashlib import sha256
from html import escape
import json
from pathlib import Path
from urllib.request import urlopen

INDEX = Path(__file__).resolve().parents[1] / "index.html"
RELEASE = "20261224-janus-v1"
BASE = f"https://dovybzrnzxfo1.cloudfront.net/local-replays/janus/{RELEASE}/"
BEGIN = f"<!-- {RELEASE} -->"
END = f"<!-- end {RELEASE} -->"
COLLIDER = "https://ldc.floatingpragma.ai/"
API = "https://ka7e2gruk9.execute-api.us-east-1.amazonaws.com/janus"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def metadata(folder):
    def read(name):
        if folder:
            return (folder / name).read_bytes()
        with urlopen(BASE + name, timeout=60) as response:
            return response.read()

    release = json.loads(read("release.json"))
    check(release["release"] == RELEASE, "Wrong release")
    raw = read("manifest.json")
    check(len(raw) == release["manifest"]["bytes"] and sha256(raw).hexdigest() == release["manifest"]["sha256"],
          "manifest.json does not match release.json")
    manifest = json.loads(raw)
    check(manifest["release"] == RELEASE and manifest["base_url"] == BASE, "Wrong manifest")
    audit = release["audit"]
    check(audit["authors_differing"] == 0 and audit["authors_checked"] == sum(s["authors"] for r in manifest["runs"] for s in r["seeds"]),
          "Not every author of every run was checked against the law's code")
    check({"specified", "larger", "contacts", "frames"} <= set(release["scope"]), "The release does not state its scope")
    for run in manifest["runs"]:
        c = run["check"]
        check(c["ok"] is True and c["journals"] == c["journals_equal"], f"{run['run']}: the delivery check did not pass")
        if run["settled"]:
            check(c["homes_checked"] == c["digests_equal"] == c["last_versions_equal"] == run["homes_in_this_run"],
                  f"{run['run']}: not every home was checked")
    if not folder:  # the records API must serve this very release
        with urlopen(API, timeout=60) as response:
            served = json.loads(response.read())
        check(served["release"] == RELEASE and served["manifest"]["sha256"] == release["manifest"]["sha256"]
              and [r["run"] for r in served["runs"]] == [r["run"] for r in manifest["runs"]],
              "The records API does not serve this manifest yet; it rereads the release every two minutes")
    return release, manifest


def fmt(n):
    return f"{n:,}"


def size(b):
    for unit, k in (("GB", 1e9), ("MB", 1e6), ("kB", 1e3)):
        if b >= k:
            return f"{b / k:.2f} {unit}"
    return f"{b} B"


def table(runs, caption, columns):
    head = "".join(f'<th scope="col">{escape(name)}</th>' for name, _ in columns)
    rows = []
    for r in runs:
        z = r["zip"]
        cells = "".join(f'<td data-label="{escape(name)}">{value(r)}</td>' for name, value in columns)
        rows.append(
            f'<tr id="janus-run-{r["run"]}"><th scope="row"><a href="{BASE}{r["run"]}/kernel.json">{r["run"]}</a></th>{cells}'
            f'<td data-label="ZIP"><a href="{BASE}{z["path"]}">{z["path"].split("/")[-1]}</a> · {size(z["bytes"])}<br><code>{z["sha256"]}</code></td></tr>')
    return (f'<table class="run-table">\n<caption>{caption}</caption>\n<thead><tr><th scope="col">Run</th>{head}<th scope="col">ZIP and SHA-256</th></tr></thead>\n'
            f'<tbody>{chr(10).join(rows)}\n</tbody>\n</table>')


def group(title, runs, caption, columns):
    if not runs:
        return ""
    total = sum(r["zip"]["bytes"] for r in runs)
    return f'<details><summary>{title} · {len(runs)} ZIP{"s" if len(runs) > 1 else ""} · {size(total)}</summary>\n{table(runs, caption, columns)}</details>\n'


def section(release, manifest):
    runs = manifest["runs"]
    spheres = [r for r in runs if r["kind"] == "sphere" and r["settled"] and "every-journal" not in r["run"]]
    every = [r for r in runs if "every-journal" in r["run"]]
    slices = [r for r in runs if r["kind"] == "slice"]
    named = [r for r in runs if r["kind"] == "sphere" and not r["settled"]]
    primary = lambda r: next(o for o in r["observers"] if o["primary"])
    homes = ("Homes", lambda r: fmt(r["homes_in_this_run"]))
    last = ("Last version of a home", lambda r: f'{fmt(r["last_version"][0])} to {fmt(r["last_version"][1])}' if r["last_version"][0] != r["last_version"][1] else fmt(r["last_version"][0]))
    reach = ("Seals from", lambda r: f'{fmt(r["radius"])} contacts')
    levels = lambda rs: f'Levels {min(r["level"] for r in rs)} to {max(r["level"] for r in rs)}'
    law = release["law"]
    seeds = ", ".join(str(s) for s in manifest["seeds"])
    parts = []
    if spheres:
        parts.append(f"settled spheres, {levels(spheres)}")
    if slices:
        parts.append(f'the Level 202 slice around observer 0, seals from {fmt(max(r["radius"] for r in slices))} contacts')
    if named:
        parts.append(f"named observers on {levels(named)}")
    line = "; ".join(parts)
    line = line[0].upper() + line[1:]
    audit = release["audit"]
    body = (
        group("Settled spheres", spheres, f"Every home holds every seal. Seeds {seeds} in each run.", [homes, last])
        + group("Level 202 slice · observer 0", slices, f"A slice is never settled. Seeds {seeds} in each run.",
                [reach, ("Seals observer 0 holds", lambda r: fmt(primary(r)["seals_held"])), ("Its last version", lambda r: fmt(primary(r)["last_version"]))])
        + group("Larger spheres · named observers", named, f"Seals delivered to home 0, the centre of face 0 and the last home. Seeds {seeds} in each run.", [homes, reach])
        + group("Small spheres · the journal of every home", every, f"Seeds {seeds} in each run.", [homes])
    )
    m = release["manifest"]
    return f"""{BEGIN}
<section class="visual-section candidate" id="data-janus" aria-labelledby="janus-title">
<h2 id="janus-title">Janus v1 · reference repair law</h2>
<p class="law-line"><a href="{law['url']}/">Law, analysis and scorecard</a> · <a href="{BASE}README.md">README</a> · <a href="{COLLIDER}">Replay in the Collider</a> · <a href="{API}">Records API</a></p>
<p class="law-line">{line}. The law is specified on 20 and 80 homes. Larger screens carry the same moves to further subdivisions of the same screen.</p>
<article class="visual-card release" id="janus-downloads">
<h3>Downloads and SHA-256</h3>
{body}</article>
<details><summary>Verify</summary>
<p><a href="{BASE}manifest.json">manifest.json</a> · <a href="{BASE}release.json">Release</a> · <a href="{BASE}platform.json">Platform</a> · <a href="{BASE}kernel/janus_kernel.c">Kernel source</a></p>
<pre><code>openssl dgst -sha256 manifest.json janus-*.zip</code></pre>
<p class="release-line">SHA-256 of manifest.json<br><code>{m['sha256']}</code></p><p>In one run folder</p><pre><code>sha256sum -c SHA256SUMS</code></pre>
<p>Checked against the law’s own code: <a href="{BASE}{audit['parity']}">records of the reference</a> · <a href="{BASE}{audit['contacts']}">contacts</a> · <a href="{BASE}{audit['authors']}">every author</a></p>
</details></section>
{END}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--metadata", type=Path)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    release, manifest = metadata(args.metadata)
    html = section(release, manifest)
    print(f"{len(manifest['runs'])} runs, {size(manifest['zip_bytes'])} in ZIPs, manifest {release['manifest']['sha256']}")
    if not args.write:
        return
    page = INDEX.read_text()
    a, b = page.index(BEGIN), page.index(END) + len(END)
    INDEX.write_text(page[:a] + html + page[b:])
    print("index.html written")


if __name__ == "__main__":
    main()
