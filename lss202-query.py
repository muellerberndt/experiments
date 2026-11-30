"""Use the original LSS202 decoders with a public HTTPS archive."""

import argparse
import io
import json
import os
from urllib.request import Request, urlopen


class HTTPSArchive(io.RawIOBase):
    """Read an archive by byte range and require a stable object identity."""

    def __init__(self, url):
        super().__init__()
        self.url = url
        self.position = 0
        with urlopen(Request(url, method="HEAD"), timeout=30) as response:
            self.size = int(response.headers["Content-Length"])
            self.etag = response.headers.get("ETag")
        if not self.etag or self.etag.startswith("W/"):
            raise OSError("The archive must provide a strong ETag")

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=os.SEEK_SET):
        position = {os.SEEK_SET: 0, os.SEEK_CUR: self.position, os.SEEK_END: self.size}[
            whence
        ] + offset
        if position < 0:
            raise OSError("Seek before the start of the archive")
        self.position = position
        return position

    def readinto(self, buffer):
        count = min(len(buffer), self.size - self.position)
        if count <= 0:
            return 0
        first = self.position
        last = first + count - 1
        request = Request(self.url, headers={"Range": f"bytes={first}-{last}", "If-Match": self.etag})
        with urlopen(request, timeout=30) as response:
            if (
                response.status != 206
                or response.headers.get("Content-Range") != f"bytes {first}-{last}/{self.size}"
                or response.headers.get("ETag") != self.etag
            ):
                raise OSError("The archive returned an unexpected byte range or ETag")
            data = response.read(count)
        if len(data) != count:
            raise OSError("The archive returned an incomplete byte range")
        buffer[:count] = data
        self.position += count
        return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("law", choices=["interval-echo", "mamenas-visser"])
    parser.add_argument("archive", help="Public HTTPS archive URL or local NPZ path")
    parser.add_argument("--owner", action="append", type=int, default=[])
    parser.add_argument("--sweep", action="append", type=int, default=[])
    args = parser.parse_args()
    if args.law == "interval-echo" and len(args.owner) > 1:
        parser.error("Interval Echo accepts one owner per query")

    try:
        source = (
            io.BufferedReader(HTTPSArchive(args.archive))
            if args.archive.startswith("https://")
            else open(args.archive, "rb")
        )
        with source as stream:
            if args.law == "interval-echo":
                from model.experiments.interval_echo_consensus.lss202.__main__ import Archive

                archive = Archive(stream)
                owner = args.owner[0] if args.owner else int(archive.meta["center"])
                records = archive.query(owner, args.sweep or [archive.meta["sweeps"]])
            else:
                from model.experiments.mamenas_visser_formation.lss202_records import RecordArchive

                archive = RecordArchive(stream)
                records = archive.query(args.owner, args.sweep)
    except (KeyError, OSError, ValueError) as exc:
        parser.exit(1, f"Record query failed. {exc}\n")
    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    main()
