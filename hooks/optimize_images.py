#!/usr/bin/env python3
"""Downscale large photos and remove GPS metadata.

Usage:
  optimize_images.py --staged     images staged for the next commit (pre-commit hook)
  optimize_images.py [FILE ...]   given files (default: all tracked images below site/)

- Images over 1 MiB and wider than 2000 px are resized to 2000 px width.
  JPEGs are saved with quality 82 and without EXIF, PNGs stay PNG.
- GPS data is removed from all other JPEGs without recompressing them.

Running the script again changes nothing. Originals of changed files are kept in
.git/image-originals/.
"""

import io
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageOps

MAX_WIDTH = 2000
MIN_BYTES = 1024 * 1024
QUALITY = 82
SUFFIXES = {".jpg", ".jpeg", ".png"}

GPS_IFD = 0x8825
ORIENTATION = 0x0112
EXIF_HEADER = b"Exif\0\0"
TIFF_TYPE_SIZES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 8: 2, 9: 4, 10: 8, 11: 4, 12: 8}


def git(*args):
    return subprocess.check_output(["git", *args], text=True)


def images(names):
    return [Path(n) for n in names.split("\0") if Path(n).suffix.lower() in SUFFIXES]


def backup(path):
    """Keep the first original of a file; add a number if another version follows."""
    folder = Path(git("rev-parse", "--git-common-dir").strip()) / "image-originals"
    target = folder / path.name if path.is_absolute() else folder / path
    target.parent.mkdir(parents=True, exist_ok=True)
    candidate, number = target, 1
    while candidate.exists():
        candidate = target.with_name(f"{target.stem}-{number}{target.suffix}")
        number += 1
    shutil.copy2(path, candidate)


def has_gps(raw):
    exif = Image.open(io.BytesIO(raw)).getexif()
    return bool(exif.get_ifd(GPS_IFD)) or b"GPSLatitude" in raw


def reencode(raw):
    """Apply the EXIF rotation, limit the width and save without metadata."""
    image = Image.open(io.BytesIO(raw))
    icc = image.info.get("icc_profile")
    is_png = image.format == "PNG"
    image = ImageOps.exif_transpose(image)
    if is_png and image.mode == "P":
        image = image.convert("RGBA")
    elif not is_png:
        image = image.convert("RGB")
    if image.width > MAX_WIDTH:
        height = round(image.height * MAX_WIDTH / image.width)
        image = image.resize((MAX_WIDTH, height), Image.LANCZOS)
    out = io.BytesIO()
    if is_png:
        image.save(out, "PNG", optimize=True, icc_profile=icc)
    else:
        image.save(out, "JPEG", quality=QUALITY, progressive=True, icc_profile=icc)
    return out.getvalue()


def drop_gps_segments(raw):
    """Rewrite the EXIF segment without GPS and drop XMP; None for multi-picture files."""
    exif = Image.open(io.BytesIO(raw)).getexif()
    if GPS_IFD in exif:
        del exif[GPS_IFD]
    exif_bytes = exif.tobytes()
    if not exif_bytes.startswith(EXIF_HEADER):
        exif_bytes = EXIF_HEADER + exif_bytes

    segments = []
    exif_written = False
    pos = 2
    while raw[pos] == 0xFF and raw[pos + 1] != 0xDA:
        marker = raw[pos + 1]
        length = int.from_bytes(raw[pos + 2 : pos + 4], "big")
        data = raw[pos + 4 : pos + 2 + length]
        pos += 2 + length
        if marker == 0xE2 and data.startswith(b"MPF\0"):
            return None
        if marker == 0xE1:
            if not data.startswith(EXIF_HEADER) or exif_written:
                continue
            data = exif_bytes
            exif_written = True
        segments.append(bytes([0xFF, marker]) + (len(data) + 2).to_bytes(2, "big") + data)
    return b"\xff\xd8" + b"".join(segments) + raw[pos:]


def blank_gps_in_place(raw):
    """Zero the GPS block of iPhone multi-picture files, keeping all byte offsets valid."""
    out = bytearray(raw)
    found = 0
    while (found := raw.find(EXIF_HEADER, found)) >= 0:
        tiff = found + len(EXIF_HEADER)
        found = tiff
        order = {b"MM": "big", b"II": "little"}.get(raw[tiff : tiff + 2])
        if order is None:
            continue

        def number(at, size, order=order):
            return int.from_bytes(raw[at : at + size], order)

        ifd = tiff + number(tiff + 4, 4)
        for i in range(number(ifd, 2)):
            entry = ifd + 2 + 12 * i
            if number(entry, 2) != GPS_IFD:
                continue
            gps = tiff + number(entry + 8, 4)
            count = number(gps, 2)
            for j in range(count):
                tag = gps + 2 + 12 * j
                size = TIFF_TYPE_SIZES[number(tag + 2, 2)] * number(tag + 4, 4)
                if size > 4:
                    value = tiff + number(tag + 8, 4)
                    out[value : value + size] = bytes(size)
            out[gps : gps + 2 + 12 * count] = bytes(2 + 12 * count)
    if len(out) != len(raw):
        raise ValueError("unexpected GPS block layout")
    return bytes(out)


def same_picture(a, b):
    first, second = Image.open(io.BytesIO(a)), Image.open(io.BytesIO(b))
    return (
        first.getexif().get(ORIENTATION) == second.getexif().get(ORIENTATION)
        and first.tobytes() == second.tobytes()
    )


def strip_gps(raw):
    if Image.open(io.BytesIO(raw)).format == "PNG":
        return reencode(raw)
    out = drop_gps_segments(raw) or blank_gps_in_place(raw)
    # Fall back to a fresh JPEG when the lossless edit did not work out.
    return out if not has_gps(out) and same_picture(raw, out) else reencode(raw)


def optimize(path):
    raw = path.read_bytes()
    width = Image.open(io.BytesIO(raw)).width
    if len(raw) > MIN_BYTES and width > MAX_WIDTH:
        out, action = reencode(raw), "resized"
    elif has_gps(raw):
        out, action = strip_gps(raw), "GPS removed"
    else:
        return False
    if has_gps(out):
        raise RuntimeError(f"{path}: GPS data is still present")
    backup(path)
    path.write_bytes(out)
    print(f"{path}: {action}, {len(raw) / 1e6:.2f} -> {len(out) / 1e6:.2f} MB")
    return True


def optimize_staged():
    staged = images(git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"))
    unstaged = set(images(git("diff", "--name-only", "-z")))
    mixed = [str(p) for p in staged if p in unstaged]
    if mixed:
        sys.exit("Image differs from its staged version, run git add first: " + ", ".join(mixed))
    changed = [p for p in staged if optimize(p)]
    if not changed:
        return
    # "git commit FILE" uses a temporary index, so changes cannot be staged from here.
    if Path(os.environ.get("GIT_INDEX_FILE", "index")).name.startswith("next-index"):
        sys.exit("Images were optimized. Please run the same commit again.")
    subprocess.run(["git", "add", "--", *map(str, changed)], check=True)


def main():
    if sys.argv[1:] == ["--staged"]:
        optimize_staged()
        return
    paths = [Path(p) for p in sys.argv[1:]] or images(git("ls-files", "-z", "site"))
    changed = sum(optimize(p) for p in paths)
    print(f"{changed} image(s) changed")


if __name__ == "__main__":
    main()
