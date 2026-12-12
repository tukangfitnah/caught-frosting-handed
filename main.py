# SPDX-License-Identifier: 0BSD
"""Caught Frosting-Handed: write the bundled fridge scene to /output.

The picture ships next to this script as entry.png. Running the program
copies those exact bytes to /output/entry.png, so every run produces a
byte-identical file. If /output cannot be created (for example when
trying it out on a normal machine), it falls back to ./entry.png.
"""

import os
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "entry.png"
PRIMARY_DIR = Path("/output")


def pick_output_dir() -> Path:
    """Return /output when usable, otherwise the current directory."""
    try:
        PRIMARY_DIR.mkdir(parents=True, exist_ok=True)
    except OSError:
        return Path.cwd()
    if os.access(PRIMARY_DIR, os.W_OK):
        return PRIMARY_DIR
    return Path.cwd()


def copy_atomically(source: Path, target: Path) -> None:
    """Copy via a temp file in the target folder, then rename into place.

    A half-written entry.png is never left behind if the run is cut short,
    and the rename keeps the final bytes exactly the source bytes.
    """
    fd, tmp_name = tempfile.mkstemp(
        dir=target.parent, prefix=".entry-", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "wb") as out, source.open("rb") as src:
            shutil.copyfileobj(src, out, length=64 * 1024)
        os.chmod(tmp_name, 0o644)
        os.replace(tmp_name, target)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def check_gate(path: Path) -> str | None:
    """Return a problem string if the image would fail the entry gate.

    Checks the PNG signature, the 1 MiB size cap, and the 1024x1024
    dimension cap straight from the IHDR header, so a swapped or
    corrupted asset fails loudly here instead of at judging time.
    """
    data = path.read_bytes()
    if len(data) > 1024 * 1024:
        return f"image is {len(data)} bytes, over the 1 MiB cap"
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        return "image is not a PNG with an IHDR header"
    width = int.from_bytes(data[16:20], "big")
    height = int.from_bytes(data[20:24], "big")
    if width > 1024 or height > 1024:
        return f"image is {width}x{height}, over the 1024x1024 cap"
    return None


def main() -> int:
    if not SOURCE.is_file():
        print(f"missing bundled image: {SOURCE}", file=sys.stderr)
        return 1
    problem = check_gate(SOURCE)
    if problem is not None:
        print(problem, file=sys.stderr)
        return 1
    target = pick_output_dir() / "entry.png"
    if target.resolve() == SOURCE.resolve():
        # Fallback landed on the source itself; it is already in place.
        print(f"entry.png already at {target}")
        return 0
    copy_atomically(SOURCE, target)
    print(f"wrote {target} ({target.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
