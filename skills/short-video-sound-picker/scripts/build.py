#!/usr/bin/env python3
"""Build a local JSON catalog and a self-contained browser UI for existing WAVs."""

import argparse
import json
import math
import os
import re
import struct
import sys
import tempfile
from array import array
from pathlib import Path

from search import default_library, emit, sha256

ASSETS = Path(__file__).resolve().parents[1] / "assets"
KINDS = {"bgm": "BGM 背景音乐", "sfx": "音效", "ambience": "环境氛围"}


def samples(block, width):
    if width == 1:
        return (v - 128 for v in block)
    if width == 3:
        return (
            int.from_bytes(block[i : i + 3], "little", signed=True)
            for i in range(0, len(block), 3)
        )
    values = array({2: "h", 4: "i"}[width])
    values.frombytes(block)
    if sys.byteorder != "little":
        values.byteswap()
    return values


def pcm_header(stream):
    """Locate integer PCM, including WAVE_FORMAT_EXTENSIBLE on older Python."""
    riff, size, form = struct.unpack("<4sI4s", stream.read(12))
    if riff != b"RIFF" or form != b"WAVE":
        raise ValueError("expected a RIFF/WAVE file")
    end = size + 8
    fmt = None
    while stream.tell() + 8 <= end:
        kind, length = struct.unpack("<4sI", stream.read(8))
        start = stream.tell()
        if start + length > end:
            raise ValueError("chunk exceeds RIFF size")
        if kind == b"fmt ":
            header = stream.read(min(40, length))
            tag, channels, rate, _, stride, bits = struct.unpack_from("<HHIIHH", header)
            if tag == 0xFFFE and header[24:40] == bytes.fromhex(
                "0100000000001000800000aa00389b71"
            ):
                tag = 1
            if (
                tag != 1
                or bits not in (8, 16, 24, 32)
                or not 1 <= channels <= 64
                or not 1 <= rate <= 768000
                or stride != channels * (bits // 8)
            ):
                raise ValueError("expected integer PCM WAV")
            fmt = rate, channels, bits
        elif kind == b"data" and fmt:
            return (*fmt, length)
        stream.seek(start + length + (length % 2))
    raise ValueError("missing fmt or data chunk")


def analyze(path):
    """Measure channel-combined RMS energy in ~5 ms windows, without writing audio."""
    levels = array("d")
    frames = 0
    with path.open("rb") as f:
        rate, ch, bits, remaining = pcm_header(f)
        block_size = max(1, round(rate * 0.005))
        width = bits // 8
        scale = 1 << (bits - 1)
        while remaining:
            n = min(remaining, block_size * width * ch)
            raw = f.read(n)
            if len(raw) != n:
                raise ValueError("truncated WAV")
            remaining -= n
            if len(raw) % (width * ch):
                raise ValueError("partial frame")
            frames += len(raw) // (width * ch)
            power = sum(x * x for x in samples(raw, width)) / (len(raw) // width)
            levels.append(math.sqrt(power) / scale)
    peak = max(levels, default=0)
    if not peak:
        raise ValueError("silent or empty WAV")
    first = next(i for i, a in enumerate(levels) if a >= peak * 0.025)
    last = next(i for i in range(len(levels) - 1, -1, -1) if levels[i] >= peak * 0.025)
    hit = levels.index(peak)
    step = block_size / rate
    duration = frames / rate
    bars = [0] * 120
    for i, a in enumerate(levels):
        j = i * len(bars) // len(levels)
        bars[j] = max(bars[j], round(100 * (a / peak) ** 0.65))
    if len(levels) < 120:
        bars = [
            round(100 * (levels[i * len(levels) // 120] / peak) ** 0.65)
            for i in range(120)
        ]
    return {
        "duration_s": round(duration, 6),
        "sample_rate_hz": rate,
        "channels": ch,
        "bits": bits,
        "onset_s": round(first * step, 6),
        "active_end_s": round(min(duration, (last + 1) * step), 6),
        "strongest_s": round((hit * step + min(duration, (hit + 1) * step)) / 2, 6),
    }, bars


def metadata(relative, label, presets, digest):
    if not isinstance(label, dict):
        raise TypeError("labels.json values must be objects")
    preset = label.get("preset")
    if preset is not None and preset not in presets:
        raise ValueError(f"unknown preset {preset}")
    m = {**presets.get(preset, {}), **label}
    path = Path(relative)
    base = path.parts[0].casefold() if len(path.parts) > 1 else ""
    default = (
        "bgm"
        if "bgm" in base or "配乐" in base
        else "ambience"
        if "环境" in base or base in ("ambience", "ambient")
        else "sfx"
    )
    kind = m.get("kind", default)
    if kind not in KINDS:
        raise ValueError("invalid kind")
    record = {
        "id": label.get("id", "W" + digest[:10].upper()),
        "path": relative,
        "source": relative,
        "sha256": digest,
        "kind": kind,
        "preset": preset,
        "name": label.get("name", path.stem),
        "category": m.get("category", KINDS[kind]),
        "group": m.get("group", path.parent.name or "未分类"),
        "scenes": m.get("scenes", []),
        "tags": m.get("tags", []),
        "priority": m.get("priority", False),
        "speech_fit": m.get("speech_fit", "unknown"),
        "rights": m.get("rights", "unverified"),
        "tip": m.get("tip", ""),
        "anchor": m.get("anchor", "onset") if kind == "sfx" else "bed",
        "alt_preview_s": None,
    }
    if not isinstance(record["id"], str) or not re.fullmatch(
        r"[A-Z0-9][A-Z0-9_-]{0,63}", record["id"]
    ):
        raise ValueError(f"invalid id for {relative}")
    for k in ("name", "category", "group", "tip"):
        if not isinstance(record[k], str):
            raise TypeError(f"invalid {k}")
    if not record["category"] or record["category"] in (
        "全部素材",
        "常用精选",
        "我的收藏",
    ):
        raise ValueError("empty or reserved category")
    for k in ("tags", "scenes"):
        if not isinstance(record[k], list) or not all(
            isinstance(x, str) and x for x in record[k]
        ):
            raise ValueError(f"{k} must be a list of nonempty strings")
    if not isinstance(record["priority"], bool):
        raise TypeError("priority must be boolean")
    for k, allowed in (
        ("speech_fit", ("unknown", "dense", "light", "pause")),
        ("rights", ("verified", "unverified")),
        ("anchor", ("onset", "strongest", "bed")),
    ):
        if record[k] not in allowed:
            raise TypeError(f"invalid {k}")
    return record


def render(records, waves):
    scenes = list(dict.fromkeys(s for r in records for s in r["scenes"]))
    items = [
        dict(
            id=r["id"],
            code=r["id"],
            sec=r["duration_s"],
            wave=bars,
            cat=r["category"],
            top=r["priority"],
            at=r["alt_preview_s"] or 0,
            **{
                k: r[k]
                for k in (
                    "group",
                    "name",
                    "path",
                    "source",
                    "tip",
                    "scenes",
                    "tags",
                    "kind",
                )
            },
        )
        for r, bars in zip(records, waves)
    ]
    # Never interpolate literal markup from local filenames into script text.
    js = json.dumps(
        {"scenes": scenes, "items": items}, ensure_ascii=True, separators=(",", ":")
    ).replace("<", "\\u003c")
    return (
        (ASSETS / "player.html")
        .read_text(encoding="utf-8")
        .replace("/*CATALOG*/ null", js)
    )


def save(path, content):
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as f:
        scratch = Path(f.name)
        try:
            f.write(content)
            f.close()
            os.replace(scratch, path)
        finally:
            scratch.unlink(missing_ok=True)


def build(root, force=False):
    if not root.is_dir():
        raise ValueError("library directory does not exist")
    index = root / "audio-catalog.json"
    page = root / "preview.html"
    for output in (index, page):
        if output.is_symlink() or (output.exists() and not force):
            raise ValueError(
                f"refusing to replace {output.name}. Back up generated files before --force. Symlinks are never replaced."
            )
    presets = json.loads((ASSETS / "presets.json").read_text(encoding="utf-8"))
    label_file = root / "labels.json"
    if label_file.is_symlink():
        raise ValueError("labels.json must be a regular file")
    labels = (
        json.loads(label_file.read_text(encoding="utf-8-sig"))
        if label_file.exists()
        else {}
    )
    if not isinstance(labels, dict):
        raise TypeError("expected a JSON object in labels.json")
    records = []
    waves = []
    seen = {}
    skipped = []
    used = set()
    for file in sorted(root.rglob("*")):
        if file.suffix.lower() != ".wav" or any(
            part.startswith(".") for part in file.relative_to(root).parts
        ):
            continue
        relative = file.relative_to(root).as_posix()
        if (
            file.is_symlink()
            or not file.is_file()
            or root not in file.resolve().parents
        ):
            skipped.append([relative, "not a local regular WAV"])
            continue
        try:
            digest = sha256(file)
            if digest in seen:
                skipped.append([relative, "duplicate of " + seen[digest]])
                continue
            measured, bars = analyze(file)
        except (struct.error, ValueError, EOFError, OSError) as e:
            skipped.append([relative, str(e) or "invalid WAV"])
            continue
        entry = metadata(relative, labels.get(relative, {}), presets, digest)
        alt = labels.get(relative, {}).get("alt_preview_s")
        if alt is not None:
            if type(alt) not in (int, float) or not 0 <= alt < measured["duration_s"]:
                raise ValueError(f"invalid alt_preview_s for {relative}")
            entry["alt_preview_s"] = alt
        if entry["id"] in used:
            raise ValueError(f"duplicate ID for {relative}")
        used.add(entry["id"])
        records.append({**entry, **measured})
        waves.append(bars)
        seen[digest] = relative
    if not records:
        emit({"error": "no readable non-silent PCM WAVs", "skipped": skipped})
        return 1
    catalog = {
        "schema": "short-video-audio/v1",
        "count": len(records),
        "path_base": "catalog_parent",
        "assets": records,
    }
    html = render(records, waves)
    save(index, json.dumps(catalog, ensure_ascii=False, indent=2) + "\n")
    save(page, html)
    emit(
        {
            "count": len(records),
            "skipped": skipped,
            "unused_labels": sorted(set(labels) - set(seen.values())),
        }
    )
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--library",
        type=Path,
        default=default_library(),
        help="默认使用 Skill 内的 assets/audio 目录",
    )
    ap.add_argument(
        "--force",
        action="store_true",
        help="replace generated audio-catalog.json and preview.html",
    )
    args = ap.parse_args()
    try:
        sys.exit(build(args.library.expanduser().resolve(), args.force))
    except (ValueError, OSError, TypeError, KeyError) as e:
        emit({"error": str(e)})
        sys.exit(2)
