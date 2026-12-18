#!/usr/bin/env python3
"""Emit the worst-alarm-cat picture after checking it really is a JPEG.

The gag in ``entry.jpg`` needs no caption: an enormous ginger tabby is
flat on its back, dead to the world and drooling, while one oversized
paw pins the little twin-bell clock on its belly down like a snooze
button.  The clock is doing its absolute best -- bells blurred from
rattling, sweat spraying, a couple of springs already sprung onto the
bedding -- and it is losing badly.  There are no words and no digits
anywhere in the frame.

This script is deliberately boring by comparison.  It re-reads the
shipped JPEG, walks its marker segments to prove the file is complete
and inside the competition gates, and then copies the exact same bytes
to the required output name.  Nothing is re-encoded, resized, or
otherwise reinterpreted, so repeated runs are byte-for-byte identical.
Only the Python standard library is used.
"""

import os
import struct
import sys
import tempfile
from pathlib import Path

# Competition gates for the submitted picture.
BYTE_LIMIT = 1_048_576        # one mebibyte, inclusive
EDGE_LIMIT = 1024             # neither side may exceed this many pixels
SOURCE_NAME = "entry.jpg"     # artwork shipped next to this script
OUTPUT_NAME = "entry.png"     # name the grader expects, JPEG bytes or not

# Start-of-frame markers.  0xC4 (Huffman tables), 0xC8 (reserved) and
# 0xCC (arithmetic conditioning) sit in the same numeric range but are
# ordinary segments, so they are intentionally absent from this set.
FRAME_MARKERS = frozenset(
    (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
     0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF)
)
SCAN_MARKER = 0xDA            # start of scan: entropy data follows
END_MARKER = 0xD9             # end of image
START_MARKER = 0xD8           # start of image, only legal at offset 0


class PictureProblem(ValueError):
    """Raised when the shipped picture fails any structural check."""


def _segment_length(blob: bytes, at: int) -> int:
    """Return the declared length of the segment whose marker is at ``at``.

    JPEG segment lengths count their own two bytes but not the marker,
    and a segment must fit entirely inside the file.  Both facts are
    enforced here so later parsing can trust the offsets it computes.
    """
    if at + 4 > len(blob):
        raise PictureProblem("file ends inside a segment header")
    declared = struct.unpack_from(">H", blob, at + 2)[0]
    if declared < 2:
        raise PictureProblem(f"segment at byte {at} declares length {declared}")
    if at + 2 + declared > len(blob):
        raise PictureProblem(f"segment at byte {at} runs past end of file")
    return declared


def _read_frame_header(blob: bytes, at: int, declared: int) -> tuple[int, int]:
    """Validate a start-of-frame segment and return ``(width, height)``.

    Layout after the marker: length (2), sample precision (1), height
    (2), width (2), component count (1), then three bytes per colour
    component.  The declared length must agree with the component
    count, precision must be the usual eight bits, and neither edge may
    be zero or beyond the competition limit.
    """
    if declared < 8:
        raise PictureProblem("start-of-frame segment is too short")
    precision = blob[at + 4]
    height, width = struct.unpack_from(">HH", blob, at + 5)
    components = blob[at + 9]
    if precision != 8:
        raise PictureProblem(f"unsupported sample precision {precision}, want 8")
    if not 1 <= components <= 4:
        raise PictureProblem(f"implausible component count {components}")
    if declared != 8 + 3 * components:
        raise PictureProblem(
            f"frame header length {declared} disagrees with "
            f"{components} component(s)"
        )
    if width == 0 or height == 0:
        raise PictureProblem("picture declares a zero-length edge")
    if width > EDGE_LIMIT or height > EDGE_LIMIT:
        raise PictureProblem(
            f"picture is {width}x{height}, over the {EDGE_LIMIT}px gate"
        )
    return width, height


def _skip_entropy(blob: bytes, at: int) -> int:
    """Walk entropy-coded scan data starting at ``at``.

    Inside a scan, a literal 0xFF byte is stuffed as ``FF 00`` and
    restart markers ``FF D0``..``FF D7`` may appear; any other ``FF xx``
    pair ends the scan and begins the next marker segment (progressive
    files contain several scans).  Returns the offset of that next
    marker, or raises if the data simply runs out.
    """
    cursor = at
    while cursor < len(blob):
        if blob[cursor] != 0xFF:
            cursor += 1
            continue
        if cursor + 1 >= len(blob):
            raise PictureProblem("file ends on a dangling 0xFF in scan data")
        following = blob[cursor + 1]
        if following == 0x00 or 0xD0 <= following <= 0xD7:
            cursor += 2          # stuffed byte or restart: still scanning
            continue
        if following == 0xFF:
            cursor += 1          # fill byte before a real marker
            continue
        return cursor            # a genuine marker resumes here
    raise PictureProblem("scan data never reaches another marker")


def inspect_jpeg(blob: bytes) -> tuple[int, int]:
    """Prove ``blob`` is one complete JPEG and return its dimensions.

    Checks, in order: non-empty and inside the byte gate, start-of-image
    at the front, a single well-formed frame header inside the pixel
    gate, at least one scan, and an end-of-image marker as the very
    last two bytes with nothing trailing after it.
    """
    if not blob:
        raise PictureProblem(f"{SOURCE_NAME} is empty")
    if len(blob) > BYTE_LIMIT:
        raise PictureProblem(
            f"{SOURCE_NAME} is {len(blob)} bytes, over the 1 MiB gate"
        )
    if len(blob) < 4 or blob[0] != 0xFF or blob[1] != START_MARKER:
        raise PictureProblem(f"{SOURCE_NAME} does not start with a JPEG signature")
    if blob[-2] != 0xFF or blob[-1] != END_MARKER:
        raise PictureProblem(f"{SOURCE_NAME} is truncated: no end-of-image marker")

    dimensions: tuple[int, int] | None = None
    scans_seen = 0
    cursor = 2
    while cursor < len(blob):
        if blob[cursor] != 0xFF:
            raise PictureProblem(f"expected a marker at byte {cursor}")
        # Collapse any fill 0xFF bytes sitting in front of the marker.
        marker_at = cursor
        while marker_at + 1 < len(blob) and blob[marker_at + 1] == 0xFF:
            marker_at += 1
        if marker_at + 1 >= len(blob):
            raise PictureProblem("file ends inside a marker")
        marker = blob[marker_at + 1]

        if marker == END_MARKER:
            if marker_at != len(blob) - 2:
                raise PictureProblem("bytes trail after the end-of-image marker")
            break
        if marker == START_MARKER:
            raise PictureProblem("second start-of-image marker inside the file")
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:
            cursor = marker_at + 2     # standalone markers have no payload
            continue

        declared = _segment_length(blob, marker_at)
        payload_end = marker_at + 2 + declared
        if marker in FRAME_MARKERS:
            if dimensions is not None:
                raise PictureProblem("more than one start-of-frame segment")
            dimensions = _read_frame_header(blob, marker_at, declared)
            cursor = payload_end
        elif marker == SCAN_MARKER:
            if dimensions is None:
                raise PictureProblem("scan data appears before any frame header")
            if declared < 6:
                raise PictureProblem("start-of-scan segment is too short")
            scans_seen += 1
            cursor = _skip_entropy(blob, payload_end)
        else:
            cursor = payload_end       # tables, comments, app segments...

    if dimensions is None:
        raise PictureProblem("no start-of-frame segment found")
    if scans_seen == 0:
        raise PictureProblem("no scan data found: header without a picture")
    return dimensions


def load_picture() -> tuple[bytes, int, int]:
    """Read the artwork beside this script and validate it."""
    source = Path(__file__).resolve().parent / SOURCE_NAME
    try:
        blob = source.read_bytes()
    except FileNotFoundError:
        raise PictureProblem(f"missing artwork file: {source}") from None
    except OSError as exc:
        raise PictureProblem(f"cannot read {source}: {exc}") from None
    width, height = inspect_jpeg(blob)
    return blob, width, height


def output_directory() -> Path:
    """Resolve where the picture must land.

    ``MAKEFUN_OUTPUT_DIR`` wins when it is set to something non-blank;
    an unset or whitespace-only variable falls back to ``/output``,
    matching the grader's default mount point.
    """
    configured = os.environ.get("MAKEFUN_OUTPUT_DIR", "").strip()
    return Path(configured) if configured else Path("/output")


def write_picture(blob: bytes, destination_dir: Path) -> Path:
    """Write ``blob`` into ``destination_dir`` atomically.

    The bytes first go to a temporary file in the same directory and
    are then renamed over the target, so a crash or a full disk can
    never leave a half-written ``entry.png`` behind for the grader to
    pick up.  Directory problems (a file squatting on the path, no
    permission, ...) surface as one clear ``PictureProblem`` instead of
    a raw traceback.
    """
    try:
        destination_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise PictureProblem(
            f"cannot create output directory {destination_dir}: {exc}"
        ) from None
    if not destination_dir.is_dir():
        raise PictureProblem(f"output path is not a directory: {destination_dir}")

    destination = destination_dir / OUTPUT_NAME
    handle, temporary_name = tempfile.mkstemp(
        dir=destination_dir, prefix=".entry-", suffix=".tmp"
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(blob)
            stream.flush()
            os.fsync(stream.fileno())
        # mkstemp creates the file mode 0600; the grader may run as a
        # different user, so make the finished picture world-readable
        # before it takes its final name.
        temporary.chmod(0o644)
        os.replace(temporary, destination)
    except OSError as exc:
        temporary.unlink(missing_ok=True)
        raise PictureProblem(f"cannot write {destination}: {exc}") from None
    return destination


def main() -> int:
    try:
        blob, width, height = load_picture()
        destination = write_picture(blob, output_directory())
    except PictureProblem as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {destination} ({width}x{height}, {len(blob)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
