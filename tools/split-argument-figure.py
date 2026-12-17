"""Cut the figure "The argument in eight pictures" into its eight panels.

Python 3.10+ with Playwright. From experiment-atlas run
    python3 tools/split-argument-figure.py data/story/oph-argument.svg
after replacing the figure with a newer copy from the theory repository
(assets/oph-argument.svg). The panels go to oph-argument-1.svg ... -8.svg beside it.
"""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

SPLIT = """() => {
  const root = document.querySelector('svg');
  const items = [...root.children].filter(e => !['defs', 'style'].includes(e.tagName));
  const cards = items.filter(e => e.tagName === 'rect' && e.getAttribute('rx') === '10'
    && +e.getAttribute('width') === 400);
  const defs = [...root.children].filter(e => ['defs', 'style'].includes(e.tagName)).map(e => e.outerHTML).join('');
  return cards.map(card => {
    const b = card.getBBox();
    const inside = items.filter(e => {
      const r = e.getBBox(), x = r.x + r.width / 2, y = r.y + r.height / 2;
      return x > b.x && x < b.x + b.width && y > b.y && y < b.y + b.height && r.width < 500;
    });
    const box = [b.x - 1, b.y - 1, b.width + 2, b.height + 2];
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${box[2]}" height="${box[3]}" viewBox="${box.join(' ')}">`
      + defs + inside.map(e => e.outerHTML.replaceAll(' xmlns="http://www.w3.org/2000/svg"', '')).join('\\n') + '</svg>\\n';
  });
}"""


def main():
    source = Path(sys.argv[1]).resolve()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(source.as_uri())
        panels = page.evaluate(SPLIT)
        browser.close()
    if len(panels) != 8:
        raise SystemExit(f"Expected eight panels, found {len(panels)}")
    for n, panel in enumerate(panels, 1):
        target = source.with_name(f"{source.stem}-{n}.svg")
        target.write_text(panel.replace("<defs xmlns=\"http://www.w3.org/2000/svg\">", "<defs>"), encoding="utf-8")
        print(target.name, len(panel))


if __name__ == "__main__":
    main()
