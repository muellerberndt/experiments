"""Download the shared Level 13 primary rows using bounded HTTP ranges. Python 3.9+."""

import argparse
from hashlib import sha256
from pathlib import Path
import time
from urllib.request import Request, urlopen

URL = "https://dovybzrnzxfo1.cloudfront.net/local-replays/joined-law/20261213-v4-r13952-01/observations/level13/material/rows.u8"
SIZE = 64_424_509_440
DIGEST = "1586a86685e20e63bc4d1e9a2a98aed0387a7b672bee2acf3f1fcfae9af0c343"
BLOCK = 64 * 1024 * 1024


def read(start, end):
    for attempt in range(5):
        try:
            req = Request(URL, headers={"Range": f"bytes={start}-{end}"})
            with urlopen(req, timeout=120) as response:
                expected = f"bytes {start}-{end}/{SIZE}"
                if (
                    response.status != 206
                    or response.headers.get("Content-Range") != expected
                ):
                    raise ValueError(f"Expected {expected}")
                data = response.read(end - start + 2)
                if len(data) != end - start + 1:
                    raise OSError("Incomplete range")
                return data
        except OSError:
            if attempt == 4:
                raise
            time.sleep(2**attempt)


def download(path):
    temp = path.with_name(path.name + ".part")
    if path.exists():
        raise FileExistsError(path)
    h = sha256()
    with temp.open("a+b") as f:
        f.seek(0)
        while block := f.read(BLOCK):
            h.update(block)
        if f.tell() > SIZE:
            raise ValueError("Partial file is larger than the archive")
        while f.tell() < SIZE:
            data = read(f.tell(), min(f.tell() + BLOCK, SIZE) - 1)
            f.write(data)
            f.flush()
            h.update(data)
            print(f"{f.tell():,} / {SIZE:,} bytes", flush=True)
    if h.hexdigest() != DIGEST:
        raise ValueError(f"Digest mismatch. Inspect {temp} before trying again.")
    if path.exists():
        raise FileExistsError(path)
    temp.rename(path)
    print(DIGEST, path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=Path("rows.u8"))
    args = parser.parse_args()
    download(args.output)
