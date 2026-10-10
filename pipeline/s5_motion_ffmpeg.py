#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""S5 备选路线：用 FFmpeg 给静帧加运镜，批量出草稿片段。

主路线是 Kdenlive 手工运镜（质量更稳）。本脚本用于：
    - 先批量出一版草稿，好整体看节奏
    - 不想逐个点工程时，直接出片
注意：zoompan 有整数像素抖动，细看边缘会有轻微“呼吸”感。要精修请回 Kdenlive。

用法：
    python pipeline/s5_motion_ffmpeg.py --dry-run
    python pipeline/s5_motion_ffmpeg.py --supersample 3 --zoom 1.12
    python pipeline/s5_motion_ffmpeg.py --only SEG-03
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OK, BAD, WARN, fix_stdout, load_json, resolve, run, which  # noqa: E402

# 预设运镜：(缩放表达式模板, x 表达式, y 表达式)
# on = 当前输出帧序号；f = 总帧数；zmax = 目标缩放
PRESETS = {
    "zoom_in":  ("min(1+{step}*on,{zmax})", "iw/2-(iw/zoom)/2", "ih/2-(ih/zoom)/2"),
    "zoom_out": ("max({zmax}-{step}*on,1)", "iw/2-(iw/zoom)/2", "ih/2-(ih/zoom)/2"),
    "pan_lr":   ("{zfix}", "(iw-iw/zoom)*on/{f}", "ih/2-(ih/zoom)/2"),
    "pan_rl":   ("{zfix}", "(iw-iw/zoom)*(1-on/{f})", "ih/2-(ih/zoom)/2"),
    "pan_ud":   ("{zfix}", "iw/2-(iw/zoom)/2", "(ih-ih/zoom)*on/{f}"),
    "push_diag": ("min(1+{step}*on,{zmax})", "(iw-iw/zoom)*on/{f}", "(ih-ih/zoom)*on/{f}"),
}
CYCLE = ["zoom_in", "pan_lr", "zoom_out", "pan_ud", "push_diag", "pan_rl"]


def build_vf(preset, frames, zoom, w, h, ss):
    z, xe, ye = PRESETS[preset]
    zfix = 1 + (zoom - 1) * 0.5
    step = (zoom - 1) / max(frames, 1)
    zexpr = z.format(step=f"{step:.7f}", zmax=zoom, f=frames, zfix=f"{zfix:.4f}")
    xexpr = xe.format(f=frames, zmax=zoom)
    yexpr = ye.format(f=frames, zmax=zoom)
    return (f"scale={w*ss}:{h*ss}:flags=lanczos,"
            f"zoompan=z='{zexpr}':x='{xexpr}':y='{yexpr}':d={frames}:"
            f"s={w}x{h}:fps=25,setsar=1")


def main():
    fix_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("--segments", default="intermediate/segments.json")
    ap.add_argument("--kf-dir", default="keyframes")
    ap.add_argument("--out-dir", default="clips")
    ap.add_argument("--preset", default="cycle", choices=list(PRESETS) + ["cycle"])
    ap.add_argument("--zoom", type=float, default=1.12, help="最大缩放，1.08~1.15 之间最自然")
    ap.add_argument("--supersample", type=int, default=3, help="先放大再裁剪，越大越不抖、越吃内存")
    ap.add_argument("--fps", type=int, default=25)
    ap.add_argument("--w", type=int, default=1080)
    ap.add_argument("--h", type=int, default=1920)
    ap.add_argument("--only", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    seg_json = load_json(args.segments)
    if not seg_json:
        print(f"{BAD} 读不到 {args.segments}")
        return 1
    ffmpeg = which("ffmpeg")
    if not ffmpeg:
        print(f"{BAD} 找不到 ffmpeg")
        return 1

    only = {x.strip() for x in args.only.replace("，", ",").split(",") if x.strip()}
    kf_dir, out_dir = resolve(args.kf_dir), resolve(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    ok, miss = 0, []
    for i, seg in enumerate(seg_json["segments"]):
        sid = seg["id"]
        if only and sid not in only:
            continue
        kf = seg.get("keyframe") or f"{args.kf_dir}/{sid}.png"
        kf_path = resolve(kf)
        if not kf_path.exists():
            miss.append(f"{sid}: 缺关键帧 {kf_path}")
            continue
        preset = seg.get("motion") or (CYCLE[i % len(CYCLE)] if args.preset == "cycle"
                                       else args.preset)
        frames = max(1, int(round(float(seg["duration"]) * args.fps)))
        vf = build_vf(preset, frames, args.zoom, args.w, args.h, args.supersample)
        out = out_dir / f"{sid}.mp4"
        cmd = [ffmpeg, "-y", "-i", str(kf_path), "-vf", vf,
               "-frames:v", str(frames), "-r", str(args.fps),
               "-c:v", "libx264", "-preset", "medium", "-crf", "16",
               "-pix_fmt", "yuv420p", "-an", str(out)]
        print(f"  {sid}  {seg['duration']}s  x{frames} 帧  [{preset}]  -> {out.name}")
        if args.dry_run:
            print(f"        vf = {vf}")
            continue
        rc, so, se = run(cmd, timeout=900)
        if rc != 0 or not out.exists():
            miss.append(f"{sid}: ffmpeg 失败 {se.strip()[:120]}")
        else:
            ok += 1

    print()
    print(f"{OK} 成功 {ok} 段 -> {out_dir}")
    for m in miss:
        print(f"{BAD} {m}")
    if args.supersample < 2:
        print(f"{WARN} supersample<2 时画面抖动会很明显，建议 3。")
    return 1 if miss else 0


if __name__ == "__main__":
    raise SystemExit(main())
