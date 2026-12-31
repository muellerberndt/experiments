"""Build the section of index.html that offers the runs whose records the papers cite from the repository.

    python3 tools/paper_runs.py --tag r2088             read the register and check every link; no edits
    python3 tools/paper_runs.py --tag r2088 --write     rewrite the section between its markers
    python3 tools/paper_runs.py --tag r2088 --repo DIR  read the tag from a local clone of the repository

The register of runs is the long table of the executable-model paper. A row whose records carry an
identifier belongs to the data release, which tools/lir_release.py writes. A row whose records link
pages of the repository is shown here with its label, screen, supplied pieces and those links. Every
link is pinned to the tag of the paper release, so run this after each release of the papers.
"""
import argparse
import re
import subprocess
from pathlib import Path
from urllib.request import Request, urlopen

from lir_release import END as RELEASE_END, INDEX, a, check, style_report

REPO = "https://github.com/FloatingPragma/observer-patch-holography"
RAW = "https://raw.githubusercontent.com/FloatingPragma/observer-patch-holography"
PAPER = "paper/executable_observer_construction"
LAW = "model/candidate_laws/level_indexed_repair"
BEGIN, END = "<!-- paper-runs -->", "<!-- end paper-runs -->"
FORMS = {"Rule.": "The rule", "Rule, prepared.": "The rule on a prepared screen"}
ROW = re.compile(r"R(\d+) & \\textbf\{([^}]*)\} (.*?)\\rf\{Preparation:\}.*?\\rf\{Supplied:\}(.*?)\\rf\{Records:\}(.*)")
LINK = re.compile(r"\\lirref\{([^{}]*)\}\{([^{}]*)\}")


def source(tag, repo):
    """Two functions of a path at the tag: its text, and whether it exists."""
    if repo:
        def git(*words):
            return subprocess.run(["git", "-C", repo, *words], capture_output=True, text=True)
        return lambda path: git("show", f"{tag}:{path}").stdout, lambda path: git("cat-file", "-e", f"{tag}:{path}").returncode == 0

    def request(path, method):
        return urlopen(Request(f"{RAW}/{tag}/{path}", method=method, headers={"User-Agent": "oph-data-page/1"}), timeout=60)

    def exists(path):
        try:
            return request(path, "HEAD").status == 200
        except OSError:
            return False
    return lambda path: request(path, "GET").read().decode(), exists


def plain(tex):
    """The words of a register cell without TeX."""
    text = re.sub(r"\\\((.*?)\\\)", lambda m: m.group(1).replace("{,}", ","), tex)
    text = re.sub(r"\s+", " ", text.replace("~", " ")).strip().rstrip(".")
    check(text and not re.search(r"[\\{}$&<>]", text), f"TeX is left in {text!r}")
    return text


def register(tex):
    """The rows of the register that link pages of the repository: number, form, screen, supplied, links."""
    table = tex[tex.index(r"\label{tab:archive}"):]
    table = table[:table.index(r"\end{longtable}")]
    rows = []
    for cell in re.split(r"\n(?=R\d+ &)", table)[1:]:
        cell = re.sub(r"\s+", " ", cell)
        if not LINK.search(cell.split(r"\rf{Records:}")[-1]):
            continue
        m = ROW.match(cell)
        check(m and m.group(2) in FORMS, f"A row of the register reads differently: {cell[:80]}")
        rows.append((int(m.group(1)), FORMS[m.group(2)], plain(m.group(3)), plain(m.group(4)), LINK.findall(m.group(5))))
    numbers = [r[0] for r in rows]
    check(numbers and numbers == list(range(numbers[0], numbers[-1] + 1)), f"The labels are not consecutive: {numbers}")
    return rows


def row(tag, number, form, screen, supplied, links):
    items = "".join(f'<li>{a(f"{REPO}/blob/{tag}/{LAW}/{path}", plain(words))} · '
                    f'{a(f"{REPO}/tree/{tag}/{LAW}/{path.rpartition("/")[0]}", "folder")}</li>' for path, words in links)
    return (f'<tr id="paper-run-R{number}"><th scope="row"><strong>R{number}</strong><span>{form}</span></th>'
            f'<td data-label="Screen, supplied pieces"><p>{screen}</p><p><b>Supplied</b>: {supplied}</p></td>'
            f'<td data-label="Records"><ul class="lir-files">{items}</ul></td></tr>')


def section(tag, rows):
    first, last = rows[0][0], rows[-1][0]
    body = "\n".join(row(tag, *r) for r in rows)
    return f"""{BEGIN}
<section class="visual-section candidate" id="paper-runs" aria-labelledby="paper-runs-title">
<h2 id="paper-runs-title">Runs R{first} to R{last} of the papers</h2>
<p class="law-line">The labels are those of the register of runs in the {a(f"{REPO}/blob/{tag}/{PAPER}.pdf", "executable-model paper")}, release {tag}. The data release above holds the records of R1 to R{first - 1}. The records of R{first} to R{last} are in the {a(f"{REPO}/tree/{tag}/{LAW}", "repository")}.</p>
<article class="visual-card release" id="paper-runs-records">
<h3>Records in the repository</h3>
<details id="paper-runs-table"><summary>R{first} to R{last} · {len(rows)} runs</summary>
<table class="run-table">
<caption>Each link opens a result page, and the folder beside it holds the files of that page. The paper states what each run read.</caption>
<thead><tr><th scope="col">Run</th><th scope="col">Screen, supplied pieces</th><th scope="col">Records</th></tr></thead>
<tbody>{body}
</tbody>
</table></details>
<details><summary>Download all of them</summary>
<p>Some programs read records of a neighbouring folder, so this takes the whole folder of the law, about 450 MB on disk with the data of Git.</p>
<pre><code>git clone --depth 1 --branch {tag} --filter=blob:none --sparse {REPO}.git
cd observer-patch-holography
git sparse-checkout set {LAW}</code></pre>
</details>
</article>
</section>
{END}"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tag", required=True, help="the tag of the paper release, for example r2088")
    ap.add_argument("--repo", help="a local clone of the repository that holds the tag (default: GitHub)")
    ap.add_argument("--write", action="store_true", help="write the section into index.html")
    ap.add_argument("--index", type=Path, default=INDEX, help="the page to write (default: %(default)s)")
    args = ap.parse_args()
    read, exists = source(args.tag, args.repo)
    rows = register(read(PAPER + ".tex"))
    links = [path for r in rows for path, _ in r[4]]
    missing = [path for path in links if not exists(f"{LAW}/{path}")]
    check(not missing, f"The tag {args.tag} has no {missing}")
    html = section(args.tag, rows)
    hits, _ = style_report(html)
    print(f"R{rows[0][0]} to R{rows[-1][0]}: {len(links)} pages, all at {args.tag}" + (f"; text check: {hits}" if hits else ""))
    if not args.write:
        return
    page = args.index.read_text()
    if BEGIN in page:
        check(page.count(BEGIN) == 1 and page.count(END) == 1, "index.html has no single pair of markers")
        start, stop = page.index(BEGIN), page.index(END) + len(END)
        page = page[:start] + html + page[stop:]
    else:
        check(page.count(RELEASE_END) == 1, "index.html has no single end of the data release")
        page = page.replace(RELEASE_END, f"{RELEASE_END}\n{html}")
    args.index.write_text(page)
    print(f"{args.index.name} written")


if __name__ == "__main__":
    main()
