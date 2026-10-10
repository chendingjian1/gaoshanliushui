#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""验收工具 A：容器层体检（分辨率 / 帧率 / 时长 / 音轨），并与 manifest 对账。

⚠️ 本脚本读不出「画面内容」和「语音内容」。口型、逐字、身份漂移、旁白落点归属
   必须人眼人耳复核 —— 脚本只负责把“结构性错误”先挡掉。

用法：
    python pipeline/verify_media.py clips/*.mp4
    python pipeline/verify_media.py --final output/final.mp4
    python pipeline/verify_media.py --dir clips
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (OK, BAD, WARN, fix_stdout, load_json, resolve,  # noqa: E402
                    ffprobe_info, hr)


def guess_expected(name, segs):
    for s in segs:
        if s["id"] in name:
            return float(s.get("duration", 0))
    return None


def main():
    fix_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--dir", default=None)
    ap.add_argument("--segments", default="intermediate/segments.json")
    ap.add_argument("--final", default=None)
    ap.add_argument("--tol", type=float, default=0.15, help="时长容差（秒）")
    args = ap.parse_args()

    targets = [Path(f) for f in args.files]
    if args.dir:
        targets += sorted(resolve(args.dir).glob("*.mp4"))
    if args.final:
        targets.append(resolve(args.final))
    targets = [t if t.is_absolute() else resolve(t) for t in targets]
    if not targets:
        print(f"{WARN} 没有指定文件。用法：python pipeline/verify_media.py --dir clips")
        return 1

    seg_json = load_json(args.segments, default={}) or {}
    segs = seg_json.get("segments", [])
    spec = (load_json("manifest.json", default={}) or {}).get("spec", {})

    rows, problems = [], []
    for p in targets:
        info = ffprobe_info(p)
        if not info:
            problems.append(f"{p.name}: 读不出信息（ffprobe 没装？或文件损坏）")
            continue
        exp = guess_expected(p.name, segs)
        drift = None if exp is None else round((info["duration"] or 0) - exp, 3)
        if exp is not None and drift is not None and abs(drift) > args.tol:
            problems.append(f"{p.name}: 时长 {(info['duration'] or 0):.2f}s "
                            f"与清单 {exp:.2f}s 差 {drift:+.2f}s（容差 {args.tol}s）")
        if spec.get("width") and (info["width"], info["height"]) != (spec["width"], spec["height"]):
            problems.append(f"{p.name}: 尺寸 {info['width']}x{info['height']} "
                            f"≠ 规格 {spec['width']}x{spec['height']}")
        if spec.get("fps") and info["fps"] and abs(info["fps"] - spec["fps"]) > 0.01:
            problems.append(f"{p.name}: 帧率 {info['fps']} ≠ 规格 {spec['fps']}")
        rows.append((p.name, info, exp, drift))

    hr("=")
    print(f"{'文件':<16}{'时长':>9}{'清单':>9}{'偏差':>9}{'尺寸':>12}{'帧率':>8}{'音轨':>6}  编码")
    for name, i, exp, d in rows:
        size = f"{i['width']}x{i['height']}"
        drift = f"{d:+.2f}" if d is not None else "--"
        print(f"{name[:15]:<16}{(i['duration'] or 0):>8.2f}s"
              f"{(exp if exp else 0):>9.2f}{drift:>9}{size:>12}"
              f"{(i['fps'] or 0):>8}{('有' if i['has_audio'] else '无'):>5}  {i['video_codec']}")
    hr("=")
    total = sum((i["duration"] or 0) for _, i, _, _ in rows)
    print(f"共 {len(rows)} 个文件，合计 {total:.2f}s")
    for pr in problems:
        print(f"{BAD} {pr}")
    print()
    print(f"{WARN} 待人工复核（脚本查不到）：口型 / 逐字 / 身份漂移 / 旁白落点归属 / 画面色调连续")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
