"""Build and check the downloads of the reciprocal seam runs. Python 3.10+.

From experiment-atlas with the OPH checkout alongside as reverse-engineering-reality, run
python3 tools/build-v5-data.py --write
python3 tools/build-v5-data.py --check
Pass --receipts DIR for a separate copy of reciprocal_seam_v5/cloud/receipts.
--cdn also checks public URLs, hashing small bodies and checking the size and
declared SHA-256 for large files. --mirror DIR hashes every local file in full.
"""

import argparse
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen

ATLAS = Path(__file__).resolve().parents[1]
RECEIPTS = (
    ATLAS.parent
    / "reverse-engineering-reality/model/candidate_laws/reciprocal_seam_v5/cloud/receipts"
)
PAGE = ATLAS / "lss202-data.html"
SUMS = "data/v5-13952/SHA256SUMS.txt"
BEGIN = "<!-- BEGIN v5 manifests -->"
END = "<!-- END v5 manifests -->"

JOB = "20261216-v5-r13952-02"
RELEASE = "20261216-recorded-seam-v5"
CAMPAIGN_SHA = "444802462d61062fa3ce4969997db5b008208a4d37e0c8d08a8825509cea250b"
CDN = (
    f"https://dovybzrnzxfo1.cloudfront.net/local-replays/joined-law/{JOB}/observations/"
)
SLICE = "level202-r13952"
RUNS = ["level1", "level2", "level3", "level4", "level8", "level10", SLICE]


def require(test, name):
    if not test:
        raise ValueError(f"Unexpected or incomplete v5 data in {name}")


def load(root):
    """Authenticate the entire list through the immutable campaign checksum."""
    files = {}

    def read(key, digest):
        raw = (root / key).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == digest, key)
        files[key] = {"bytes": len(raw), "sha256": digest}
        obj = json.loads(raw)
        require(obj["release"] == RELEASE and obj["law"] == "reciprocal_seam_v5", key)
        return obj

    campaign = read("campaign.json", CAMPAIGN_SHA)
    require(campaign["job"] == JOB and set(campaign["runs"]) == set(RUNS), JOB)
    plan = read("inputs.json", campaign["inputs"]["sha256"])
    runs = {}
    for name in RUNS:
        tag = campaign["runs"][name]
        path = name + "/manifest.json"
        require(path == tag["manifest"], name)
        run = read(path, tag["sha256"])
        require(run["run"] == name and run["job"] == JOB, name)
        require(run["passes"] == 1 and run["shot"] == 0, name)
        prep = plan["preparation"][name]
        require(all(run[k] == prep[k] for k in ("level", "seed", "owners")), name)
        require(run["summary"]["core"] == run["reporting_owners"], name)
        data = run["files"]
        require(len(data) == tag["files"], path)
        require(sum(f["bytes"] for f in data.values()) == tag["data_bytes"], path)
        for key, stamp in data.items():
            require(key.startswith(name + "/") and key not in files, key)
            require(re.fullmatch(r"[a-zA-Z0-9_/-]+(?:\.[a-z0-9]+)+", key), key)
            require(
                re.fullmatch("[0-9a-f]{64}", stamp["sha256"]) and stamp["bytes"] > 0,
                key,
            )
        files.update(data)
        runs[name] = run
    return runs, files


def size(n):
    for unit in ("B", "kB", "MB", "GB"):
        if n < 999.5:
            return f"{n:.3g}&nbsp;{unit}"
        n /= 1000
    raise ValueError(n)


def row(name, run):
    s = run["summary"]
    journal = run["journal"]
    stamp = "Last reliable" if name == SLICE else "Seal"
    version = (
        journal["last_exact_version"] if name == SLICE else journal["seal_version"]
    )
    caption = "Radius 13,952" if name == SLICE else "Whole sphere"
    data = run["files"]
    total = sum(x["bytes"] for x in data.values())
    complete = "all_observers" in journal
    archive = (
        name
        + "/"
        + (f"{name}-seed{run['seed']}.npz" if complete else journal["journal"])
    )
    label = "All journals" if complete else "Observer 0 journal"
    groups = {
        "": "Observer records",
        "journals/": "Seven journals and counts",
        "catalogue/": "Pair comparisons and formations",
        "material/": "Home records and wiring",
    }
    entries = []
    for folder, title in groups.items():
        prefix = name + "/" + folder
        keys = sorted(
            k
            for k in data
            if k != archive and k.startswith(prefix) and "/" not in k[len(prefix) :]
        )
        if not keys:
            continue
        entries.append(f"<div><h3>{title}</h3><ul>")
        for key in keys:
            n = data[key]["bytes"]
            entries.append(
                f'<li><a href="{CDN}{key}">{key[len(prefix) :]}</a><span title="{n:,} bytes">{size(n)}</span></li>'
            )
        entries.append("</ul></div>")
    listing = "\n".join(entries)
    return f"""<tbody id="v5-{name}"><tr>
<th scope="row" id="reciprocal-seam-v5-{name}"><strong><a href="?run={name}#v5-{name}">Level {run["level"]}</a></strong>{caption}<small>{s["core"]:,} homes</small></th>
<td data-label="Observer 0">{journal["origin_count"]:,} homes<small>{stamp} · {version:,}</small></td>
<td data-label="Odd totals">{s["ties"]:,} pairs<small>{s["group_counts"]["tie_exchange"]:,} swaps</small></td>
<td data-label="Strict pairs">{s["strict"]:,} repaired<small>{s["residual_strict"]:,} at end</small></td>
<td data-label="Downloads"><a href="{CDN}{archive}" title="{archive}">{label} · {size(data[archive]["bytes"])}</a>
<small><a aria-label="Level {run["level"]} manifest" href="{CDN}{name}/manifest.json">Manifest</a> · {len(data)} files · {size(total)}</small></td>
</tr><tr><td class="download-cell" colspan="5">
<details><summary>More Level {run["level"]} downloads · {len(data) - 1} files</summary>
<div class="v5-list">
{listing}
</div></details></td></tr></tbody>"""


def render(runs, files):
    table = "\n".join(row(name, runs[name]) for name in RUNS)
    html = f"""<table class="run-table" aria-labelledby="v5-runs">
<thead><tr><th scope="col">Run</th><th scope="col">Observer 0</th><th scope="col">Odd totals</th><th scope="col">Strict pairs</th><th scope="col">Downloads</th></tr></thead>
{table}
</table>
<h2 id="v5-check">Check a download</h2>
<p>Release <code>{RELEASE}</code> · campaign <code>{JOB}</code>. Each manifest gives file names, exact byte counts and SHA-256 digests. The totals above exclude the manifests and use decimal units.</p>
<p class="test-links"><a href="{CDN}campaign.json">Campaign manifest</a><a href="{CDN}inputs.json">Inputs and source digests</a><a href="{SUMS}" download>All {len(files)} SHA-256 checksums</a></p>"""
    links = re.findall('href="' + re.escape(CDN) + '([^"]+)"', html)
    require(sorted(links) == sorted(files), "download list")
    sums = "".join(
        f"{stamp['sha256']}  {key}\n" for key, stamp in sorted(files.items())
    )
    return html, sums


def check_cdn(entry):
    key, stamp = entry
    n = stamp["bytes"]
    small = n <= 1024**2
    request = Request(CDN + key, method="GET" if small else "HEAD")
    try:
        remote = urlopen(request, timeout=45)
    except OSError as error:
        raise SystemExit(f"Cannot verify {request.full_url} ({error})") from error
    with remote as response:
        require(response.status == 200 and response.url == request.full_url, key)
        require(int(response.headers["Content-Length"]) == n, key)
        if small:
            data = response.read(n + 1)
            require(
                len(data) == n and hashlib.sha256(data).hexdigest() == stamp["sha256"],
                key,
            )
        else:
            require(response.headers.get("x-amz-meta-sha256") == stamp["sha256"], key)
    return int(small)


def check_file(path, stamp):
    require(path.stat().st_size == stamp["bytes"], path)
    h = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(2**20):
            h.update(block)
    require(h.hexdigest() == stamp["sha256"], path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument(
        "--write", action="store_true", help="regenerate v5 list and checksums"
    )
    mode.add_argument(
        "--check", action="store_true", help="check both outputs (default)"
    )
    p.add_argument("--receipts", type=Path, default=RECEIPTS)
    p.add_argument(
        "--cdn", action="store_true", help="also check public links and digests"
    )
    p.add_argument("--mirror", type=Path, help="hash the complete local archive")
    args = p.parse_args()
    runs, files = load(args.receipts)
    body, sums = render(runs, files)
    page = PAGE.read_text(encoding="utf-8")
    require(page.count(BEGIN) == page.count(END) == 1, PAGE)
    before, rest = page.split(BEGIN)
    _, after = rest.split(END)
    built = f"{before}{BEGIN}\n{body}\n{END}{after}"
    # The v5 block ends at its own marker; the earlier laws follow it on the page.
    region = built.split('<div id="data-v5">', 1)[1].split("<!-- END data-v5 -->", 1)[0]
    for anchor in re.findall(r'href="(?:\?[^"]*)?#([^"]+)"', region):
        require(built.count(f' id="{anchor}"') == 1, "#" + anchor)
    if args.cdn:
        # The release marker is published last. Stop before fan-out if unavailable.
        marker = "campaign.json"
        small = check_cdn((marker, files[marker]))
        members = ((key, stamp) for key, stamp in files.items() if key != marker)
        with ThreadPoolExecutor(4) as pool:
            small += sum(pool.map(check_cdn, members))
        print(
            f"CDN · {small} bodies hashed, {len(files) - small} sizes and SHA-256 headers checked"
        )
    if args.mirror:
        for name, stamp in files.items():
            check_file(args.mirror / name, stamp)
        print(f"Local mirror · {len(files)} bodies hashed")
    for path, content in [(ATLAS / SUMS, sums), (PAGE, built)]:
        if args.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        else:
            require(path.read_text(encoding="utf-8") == content, path)
    print(JOB, CAMPAIGN_SHA, f"{len(files)} authenticated links")


if __name__ == "__main__":
    main()
