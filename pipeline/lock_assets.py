#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Git 配合工具：给大文件（视频/音频/关键帧）算 sha256 指纹，写进 assets.lock.json。

为什么需要它：
    生成的 mp4 / png 动辄几十 MB，不该进 Git。但你又必须知道
    “当时那一版到底长什么样”。做法是 —— 大文件不进库，指纹进库。
    assets.lock.json 进 Git 之后，任何一版产物都能被追溯与校验。

用法：
    python pipeline/lock_assets.py                 # 扫描默认目录
    python pipeline/lock_assets.py --scan clips keyframes audio/lines
    python pipeline/lock_assets.py --verify        # 只校验，不覆盖
"""
import argparse
import datetime
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OK, BAD, WARN, fix_stdout, load_json, resolve, save_json  # noqa: E402

DEFAULT_SCAN = ["keyframes", "clips", "audio/lines", "audio/mix", "output"]
EXTS = {".png", ".jpg", ".jpeg", ".webp", ".mp4", ".mov", ".wav", ".mp3", ".m4a", ".ass", ".srt"}


def sha256(p, chunk=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def main():
    fix_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", nargs="*", default=DEFAULT_SCAN)
    ap.add_argument("--lock", default="assets.lock.json")
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()

    root = resolve(".")
    current = {}
    for d in args.scan:
        dp = resolve(d)
        if not dp.exists():
            continue
        for p in sorted(dp.rglob("*")):
            if p.is_file() and p.suffix.lower() in EXTS:
                rel = p.relative_to(root).as_posix()
                current[rel] = {"sha256": sha256(p), "bytes": p.stat().st_size}

    old = (load_json(args.lock, default={}) or {}).get("files", {})

    if args.verify:
        added = [k for k in current if k not in old]
        removed = [k for k in old if k not in current]
        changed = [k for k in current if k in old and current[k]["sha256"] != old[k]["sha256"]]
        print(f"新增 {len(added)} / 变更 {len(changed)} / 丢失 {len(removed)}")
        for k in changed:
            print(f"{WARN} 已变更：{k}")
        for k in removed:
            print(f"{BAD} 已丢失：{k}")
        return 1 if (changed or removed) else 0

    save_json(args.lock, {
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "note": "大文件不进 Git；本文件进 Git，用于追溯每一版产物的指纹。",
        "count": len(current),
        "total_bytes": sum(v["bytes"] for v in current.values()),
        "files": current,
    })
    total_mb = sum(v["bytes"] for v in current.values()) / 1024 / 1024
    print(f"{OK} 已锁定 {len(current)} 个文件 -> {args.lock}（合计 {total_mb:.1f} MB）")
    print(f"     现在可以：git add {args.lock} && git commit -m '[assets] 锁定 S4/S5 产物指纹'")
    print(f"{WARN} 提醒：交付前请重跑一次，确认没有文件在锁后被悄悄改过。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
