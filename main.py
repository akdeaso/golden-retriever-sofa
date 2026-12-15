#!/usr/bin/env python3
"""Write the golden-retriever sofa entry image to the output directory.

The artwork (entry.png, shipped beside this file) is an editorial cartoon:
a golden retriever sits upright and smug in the middle of a teal sofa
cushion he has torn into a nest, white fluff drifting to every edge of the
frame. The evidence is stuck on the culprit -- a fluff wig on his head, a
fluff beard on his muzzle, a strip of torn cushion fabric dangling from
his mouth -- and the burst cushion gapes open exactly around where he sits.
He did not destroy it. He improved it. It is a nest now, Brenda.
"""

import os
import struct
import sys
from pathlib import Path

MAX_BYTES = 1_048_576  # 1 MiB gate
MAX_DIM = 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def png_dimensions(data: bytes) -> tuple[int, int]:
    if len(data) < 24 or not data.startswith(PNG_SIGNATURE):
        raise ValueError("entry.png is not a PNG file")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def png_chunk_types(data: bytes) -> list[bytes]:
    """Return the ordered chunk type tags of a PNG byte string.

    Walking the chunk table catches a truncated or spliced file that
    still carries a plausible header: every chunk must fit inside the
    data, and the walk must land exactly on the final IEND chunk.
    """
    types: list[bytes] = []
    offset = len(PNG_SIGNATURE)
    while offset < len(data):
        if offset + 8 > len(data):
            raise ValueError("entry.png ends inside a chunk header")
        length = struct.unpack(">I", data[offset : offset + 4])[0]
        tag = data[offset + 4 : offset + 8]
        end = offset + 12 + length
        if end > len(data):
            raise ValueError(f"entry.png chunk {tag!r} overruns the file")
        types.append(tag)
        offset = end
        if tag == b"IEND":
            break
    if not types or types[0] != b"IHDR":
        raise ValueError("entry.png does not start with an IHDR chunk")
    if types[-1] != b"IEND":
        raise ValueError("entry.png has no closing IEND chunk")
    if offset != len(data):
        raise ValueError("entry.png carries trailing bytes after IEND")
    return types


def main() -> int:
    here = Path(__file__).resolve().parent
    source = here / "entry.png"
    data = source.read_bytes()
    if len(data) > MAX_BYTES:
        raise ValueError(f"entry.png is {len(data)} bytes, over the 1 MiB gate")
    width, height = png_dimensions(data)
    if width > MAX_DIM or height > MAX_DIM:
        raise ValueError(f"entry.png is {width}x{height}, over 1024x1024")
    chunks = png_chunk_types(data)
    if b"IDAT" not in chunks:
        raise ValueError("entry.png holds no IDAT image data")

    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / "entry.png"
    staging = output_dir / ".entry.png.tmp"
    staging.write_bytes(data)
    os.replace(staging, destination)
    if destination.read_bytes() != data:
        raise ValueError("written entry.png does not match the source image")
    print(f"wrote {destination} ({len(data)} bytes, {width}x{height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
