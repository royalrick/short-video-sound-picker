#!/usr/bin/env python3
"""Search the adjacent curated library without loading or transmitting the audio."""

import argparse
import hashlib
import json
import math
import os
import sys
from pathlib import Path


def default_library():
    """Resolve independently of the calling project and the host agent."""
    configured = os.environ.get("SOUND_PICKER_LIBRARY")
    if configured:
        return Path(configured).expanduser()
    return Path(__file__).resolve().parents[1] / "assets" / "audio"


def emit(obj):
    print(json.dumps(obj, ensure_ascii=False, separators=(",", ":")))


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def seconds(s):
    value = float(s)
    if not math.isfinite(value) or value < 0:
        raise argparse.ArgumentTypeError("时间需为非负有限值")
    return value


def candidates(p, opts):
    if opts.id and p["id"] != opts.id.upper():
        return None
    if opts.kind and p["kind"] != opts.kind:
        return None
    if (
        opts.category
        and opts.category.casefold() not in (p["category"] + p["group"]).casefold()
    ):
        return None
    if opts.scene and not any(
        opts.scene.casefold() in x.casefold() for x in p["scenes"]
    ):
        return None
    if opts.top and not p["priority"]:
        return None
    if opts.verified_only and p["rights"] != "verified":
        return None
    if opts.max_seconds is not None and p["duration_s"] > opts.max_seconds:
        return None
    if p["active_end_s"] - p["onset_s"] + 1e-7 < opts.min_active:
        return None
    if opts.speech == "dense" and p["speech_fit"] != "dense":
        return None
    if opts.speech == "light" and p["speech_fit"] not in ("light", "dense"):
        return None
    score = 2 * int(p["priority"])
    if opts.speech == "light" and p["speech_fit"] == "dense":
        score += 1
    fields = [p["name"], p["group"], p["category"], *p["tags"], *p["scenes"]]
    text = " ".join(fields).casefold()
    for q in opts.query.casefold().split():
        if q in (p["id"].casefold(), p["name"].casefold()):
            score += 25
        elif q in p["tags"]:
            score += 14
        elif q in p["name"].casefold():
            score += 10
        elif q in text:
            score += 6
        elif q in p["tip"].casefold() or q in Path(p["source"]).stem.casefold():
            score += 3
        else:
            return None
    return score


def result(p, at, detail):
    keys = (
        "id",
        "name",
        "kind",
        "group",
        "path",
        "duration_s",
        "speech_fit",
        "tip",
        "rights",
    )
    r = dict(p) if detail else {k: p[k] for k in keys}
    r["active_span_s"] = round(p["active_end_s"] - p["onset_s"], 4)
    if p["anchor"] == "bed":
        if p["alt_preview_s"] is not None:
            r["alt_preview_s"] = p["alt_preview_s"]
    else:
        offset = p[p["anchor"] + "_s"]
        r["anchor_s"] = offset
        r["anchor"] = p["anchor"]
        if at is not None:
            r["alignment_preview"] = {
                "event_s": at,
                "timeline_in_s": round(max(0, at - offset), 4),
                "source_in_s": round(max(0, offset - at), 4),
            }
    return r


def main():
    ap = argparse.ArgumentParser(
        description="从本地 WAV 素材库返回少量 JSON 候选。条件组合使用时须同时满足。"
    )
    ap.add_argument(
        "--library",
        type=Path,
        default=default_library(),
        help="含 audio-catalog.json 的素材库根目录",
    )
    ap.add_argument(
        "--presets",
        action="store_true",
        help="仅查仓库内的选音模板，不代表本地一定有对应音频",
    )
    ap.add_argument("--kind", choices=["bgm", "sfx", "ambience"])
    ap.add_argument("--id", help="按编号精确查找")
    ap.add_argument("--category", help="主类或子类，支持部分名称")
    ap.add_argument("--scene", help="场景名称，支持部分名称")
    ap.add_argument(
        "--query", "-q", default="", help="关键词，多个词用空格分隔，全部匹配"
    )
    ap.add_argument(
        "--speech",
        choices=["dense", "light", "any"],
        default="any",
        help="密集口播、稀疏口播、不限",
    )
    ap.add_argument(
        "--min-active",
        type=seconds,
        default=0,
        help="最小首尾有效跨度（秒），包含内部停顿",
    )
    ap.add_argument("--max-seconds", type=seconds, help="文件总时长上限（秒）")
    ap.add_argument("--at", type=seconds, help="给单次音效预估落点，单位为时间线秒")
    ap.add_argument("--top", action="store_true", help="只查常用素材")
    ap.add_argument(
        "--verified-only",
        action="store_true",
        help="只返回授权状态已核验的条目，按本地元数据过滤",
    )
    ap.add_argument("--detail", action="store_true", help="输出匹配条目的完整元数据")
    ap.add_argument("--limit", type=int, default=3)
    ap.add_argument(
        "--verify",
        action="store_true",
        help="检查所有文件是否存在、哈希、重复和路径，忽略筛选",
    )
    args = ap.parse_args()
    if args.limit < 1:
        ap.error("limit 至少为 1")
    if args.presets:
        if (
            args.verify
            or args.max_seconds is not None
            or args.min_active
            or args.at is not None
            or args.verified_only
        ):
            ap.error("模板没有文件、授权和实际时间数据。请改为查询本地库。")
        templates = json.loads(
            (Path(__file__).resolve().parents[1] / "assets" / "presets.json").read_text(
                encoding="utf-8"
            )
        )
        results = []
        for code, fields in templates.items():
            candidate = dict(fields, id=code)
            score = candidates(
                dict(candidate, tip="", source="", active_end_s=0, onset_s=0), args
            )
            if score is not None:
                results.append((score, candidate))
        results.sort(key=lambda pair: -pair[0])
        emit(
            {
                "mode": "presets",
                "matched": len(results),
                "results": [p for _, p in results[: args.limit]],
            }
        )
        return 0
    root = args.library.expanduser().resolve()
    index = root / "audio-catalog.json"
    if not index.is_file():
        emit(
            {
                "error": "missing_catalog",
                "library": str(root),
                "hint": "将可用的 WAV 放入 assets/audio 后运行 scripts/build.py，或使用 --library 指定索引目录。只查标签模板可加 --presets。",
            }
        )
        return 2
    catalog = json.loads(index.read_text(encoding="utf-8"))
    if catalog.get("schema") != "short-video-audio/v1":
        raise ValueError("索引格式不支持")
    assets = catalog["assets"]
    if not assets or len(assets) != catalog["count"]:
        raise ValueError("索引条数异常")
    for field in ("id", "path", "sha256"):
        if len({a[field] for a in assets}) != len(assets):
            raise ValueError("索引重复字段 " + field)
    found = []
    errors = []
    for p in assets:
        score = 0 if args.verify else candidates(p, args)
        if score is None:
            continue
        rel = Path(p["path"])
        path = (root / rel).resolve()
        if (
            rel.is_absolute()
            or root not in path.parents
            or path.suffix.lower() != ".wav"
        ):
            errors.append([p["id"], "unsafe_path"])
        elif not path.is_file() or path == root:
            errors.append([p["id"], "missing"])
        elif args.verify and sha256(path) != p["sha256"]:
            errors.append([p["id"], "hash_mismatch"])
        else:
            found.append((score, p))
    if args.verify:
        emit({"checked": len(assets), "ok": len(found), "errors": errors})
        return int(bool(errors))
    found.sort(key=lambda item: (-item[0], item[1]["id"]))
    out = {
        "root": str(root),
        "matched": len(found),
        "results": [result(p, args.at, args.detail) for _, p in found[: args.limit]],
    }
    if errors:
        out["errors"] = errors
    if not found:
        out["note"] = (
            "没有符合条件的已核验授权记录。"
            if args.verified_only
            else "无匹配。可减少关键词或放宽场景，保留用户明确要求。"
        )
    emit(out)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyError, OSError, ValueError, TypeError) as exc:
        emit({"error": str(exc)})
        sys.exit(2)
