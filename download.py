"""Download one settled Level 6 sphere on macOS or Linux.

Run the same command again to resume .part files in ./LAW/RUN/.
Completed files are checked and never overwritten.
"""

import argparse
from contextlib import ExitStack
import fcntl
from hashlib import sha256
from http.client import HTTPException
import json
import os
import stat
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen


BASE = "https://dovybzrnzxfo1.cloudfront.net/local-replays/unison-spindle/20261219-settled-v1/"
MANIFESTS = {
    "spindle": (70189, "2e5993c450b0fe3d861177b4992964e2c9023c7af82fb331f8b653e8235db46a"),
    "loom": (70057, "05c3cd77a8f4f4060208e38d824f693c764ef03990442e6cdf31e28b18e8497f"),
}
RUNS = ("L6-1807", "L6-2807", "L6-3807", "L6-41007")
FILES = ("home.json", "pass.npz", "versions.npz", "receipts.json")
CHUNK = 64 * 1024**2


def fetch(url, size, start=None):
    """Read the small manifest or one exact, bounded byte range."""
    headers = {"Accept-Encoding": "identity"}
    length = size
    if start is not None:
        length = min(CHUNK, size - start)
        span = f"{start}-{start + length - 1}"
        headers["Range"] = "bytes=" + span
    for attempt in range(5):
        try:
            with urlopen(Request(url, headers=headers), timeout=90) as response:
                h = response.headers
                if start is None:
                    if response.status != 200:
                        raise OSError("Expected the complete manifest")
                elif response.status != 206 or h.get("Content-Range") != f"bytes {span}/{size}":
                    raise OSError(f"Expected HTTP 206 for bytes {span}/{size}")
                if h.get("Content-Encoding", "identity") != "identity" or h.get(
                    "Content-Length"
                ) != str(length):
                    raise OSError("Unexpected encoding or length")
                data = response.read(length + 1)
                if len(data) != length:
                    raise OSError(f"Expected {length} bytes, received {len(data)}")
                return data
        except (OSError, HTTPException) as exc:
            if isinstance(exc, HTTPError):
                exc.close()
            if attempt == 4:
                raise
            delay = 2**attempt
            print(f"{exc}. Retrying in {delay}s", file=sys.stderr, flush=True)
            time.sleep(delay)


def manifest(law, run):
    size, expected = MANIFESTS[law]
    raw = fetch(BASE + law + "/manifest.json", size)
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"SHA-256 mismatch for {law}/manifest.json")
    index = json.loads(raw)
    row = index["runs"][run]
    if index["key"] != law or not row["settled"] or set(row["files"]) != set(FILES):
        raise ValueError("Unexpected release metadata")
    return row["files"]


def directory(stack, law, run):
    """Walk only the two allowed names, without following directory links."""
    parent = None
    for name in (law, run):
        try:
            os.mkdir(name, dir_fd=parent)
        except FileExistsError:
            pass
        parent = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
        stack.callback(os.close, parent)
    try:
        fcntl.flock(parent, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise ValueError(f"Another download is using {law}/{run}") from None
    return parent


def verify(stream, name, size, expected):
    print(f"Checking {name} ({size:,} bytes)", flush=True)
    stream.seek(0)
    digest = sha256()
    for block in iter(lambda: stream.read(1024**2), b""):
        digest.update(block)
    if stream.tell() != size or digest.hexdigest() != expected:
        raise ValueError(f"{name} failed verification. Move it aside before retrying.")


def download(folder, url, name, spec):
    size, expected = spec["bytes"], spec["sha256"]
    part = name + ".part"
    flags = os.O_NOFOLLOW | os.O_NONBLOCK
    try:
        fd = os.open(name, flags | os.O_RDONLY, dir_fd=folder)
    except FileNotFoundError:
        fd = os.open(part, flags | os.O_CREAT | os.O_RDWR | os.O_APPEND, 0o600, dir_fd=folder)
        target = part
    else:
        target = name
    with os.fdopen(fd, "rb" if target == name else "a+b") as stream:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError(f"Expected a regular file at {target}")
        if target == name:
            verify(stream, name, size, expected)
            return
        if info.st_nlink != 1 or info.st_uid != os.geteuid() or info.st_size > size:
            raise ValueError(f"Cannot safely resume {part}")
        position = info.st_size
        print(f"{name} starting at {position:,} of {size:,} bytes", flush=True)
        while position < size:
            data = fetch(url, size, position)
            if stream.write(data) != len(data):
                raise OSError(f"Short write to {part}")
            before = position
            position += len(data)
            del data
            if position == size or position // 1024**3 != before // 1024**3:
                print(f"{name} {position / size:.1%} ({position:,} bytes)", flush=True)
        stream.flush()
        os.fsync(fd)
        verify(stream, part, size, expected)
        # A hard link publishes the verified file atomically and fails if name exists.
        if not os.path.samestat(info, os.stat(part, dir_fd=folder, follow_symlinks=False)):
            raise ValueError(f"{part} changed during the download")
        os.link(part, name, src_dir_fd=folder, dst_dir_fd=folder, follow_symlinks=False)
        os.unlink(part, dir_fd=folder)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("law", choices=MANIFESTS)
    parser.add_argument("run", choices=RUNS)
    args = parser.parse_args()
    path = f"{args.law}/{args.run}/"
    try:
        files = manifest(args.law, args.run)
        print(f"{path}  {sum(v['bytes'] for v in files.values()):,} bytes total", flush=True)
        with ExitStack() as stack:
            folder = directory(stack, args.law, args.run)
            for name in FILES:
                download(folder, BASE + path + name, name, files[name])
                print(f"Verified {name}  {files[name]['sha256']}", flush=True)
        print(f"All four files verified in {path}")
    except KeyboardInterrupt:
        parser.exit(130, "\nStopped. Run the same command to resume.\n")
    except (OSError, HTTPException, ValueError) as exc:
        parser.exit(1, f"{path} {exc}\n")


if __name__ == "__main__":
    main()
