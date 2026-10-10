#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""门控与进度看板。唯一进度真源 = manifest.json + 磁盘上的实际文件。

用法：
    python pipeline/gate_check.py                  # 进度看板
    python pipeline/gate_check.py --gate pre_gen   # 提交生成前门控
    python pipeline/gate_check.py --gate pre_deliver
退出码 0 = 通过，1 = 没过。
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OK, BAD, WARN, fix_stdout, load_json, resolve, hr  # noqa: E402


def kf_done(seg, root):
    """关键帧是否完成：文件存在，或状态已进入关键帧之后。"""
    if seg.get("keyframe") and resolve(seg["keyframe"]).exists():
        return True
    return seg.get("status") in ("keyframe_done", "clip_done", "audio_done")


def clip_done(seg, root):
    if seg.get("clip") and resolve(seg["clip"]).exists():
        return True
    return seg.get("status") in ("clip_done", "audio_done")


def main():
    fix_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default="manifest.json")
    ap.add_argument("--gate", choices=["pre_gen", "pre_deliver"], default=None)
    ap.add_argument("--final", default="output/final.mp4")
    args = ap.parse_args()

    mf = load_json(args.manifest)
    if not mf:
        print(f"{BAD} 读不到 {args.manifest}。先跑 s3_segment.py 生成清单。")
        return 1

    segs = mf.get("segments", [])
    root = Path(".").resolve()
    spec = mf.get("spec", {})
    gates = mf.get("gates", {})
    fails, warns = [], []

    print(f"项目：{mf.get('episode', '?')}")
    print(f"规格：{spec.get('width')}x{spec.get('height')} @{spec.get('fps')}fps  "
          f"{spec.get('aspect', '')}")
    hr("=")

    # ---------------- 进度看板 ----------------
    n_kf = sum(1 for s in segs if kf_done(s, root))
    n_clip = sum(1 for s in segs if clip_done(s, root))
    total_dur = sum(float(s.get("duration", 0)) for s in segs)

    print(f"{'段号':<8}{'时长':>7}{'关键帧':>8}{'片段':>7}{'配音':>7}  内容")
    for s in segs:
        kf = "OK" if kf_done(s, root) else "--"
        cl = "OK" if clip_done(s, root) else "--"
        au = f"{len(s.get('audio_lines') or [])}" if s.get("audio_lines") else "--"
        print(f"{s['id']:<8}{float(s.get('duration',0)):>6.1f}s{kf:>8}{cl:>7}{au:>7}  "
              f"{str(s.get('content',''))[:34]}")
    hr("=")
    print(f"段落 {len(segs)}  |  总时长 {total_dur:.1f}s  |  "
          f"关键帧 {n_kf}/{len(segs)}  |  片段 {n_clip}/{len(segs)}")
    print(f"风格锚已确认：{'是' if gates.get('style_confirmed') else '否'}  |  "
          f"角色 {len(mf.get('characters', []))} 个")

    # ---------------- pre_gen ----------------
    if args.gate == "pre_gen":
        if not gates.get("style_confirmed"):
            fails.append("风格锚未确认（gates.style_confirmed=false）。S1 未过门，禁止批量生成。")
        chars = mf.get("characters", [])
        if not chars:
            warns.append("characters 为空：如果全片无固定角色可以忽略；否则先建角色定妆图。")
        for c in chars:
            ref = c.get("ref")
            if not ref or not resolve(ref).exists():
                fails.append(f"角色「{c.get('name','?')}」定妆图缺失：{ref or '(未登记)'}")
            if not c.get("confirmed"):
                warns.append(f"角色「{c.get('name','?')}」尚未标记 confirmed=true")
        if not segs:
            fails.append("segments 为空，先跑 s3_segment.py")
        rule = mf.get("segment_rules", {})
        mx, md = rule.get("max_sec", 15.0), rule.get("max_density", 3.0)
        for s in segs:
            if float(s.get("duration", 0)) > mx + 1e-6:
                fails.append(f"{s['id']} 时长 {s['duration']}s > {mx}s")
            if float(s.get("density", 0)) > md + 1e-6:
                fails.append(f"{s['id']} 密度 {s['density']} > {md}")
            if not kf_done(s, root) and not s.get("keyframe_image_1"):
                fails.append(f"{s['id']} 既无关键帧文件、也无 keyframe_image_1 身份锚记录")
        print(f"{WARN} 提示：本门控不检查画面内容合规性。提交任何生成前请人工过一遍画面描写。")

    # ---------------- pre_deliver ----------------
    if args.gate == "pre_deliver":
        for s in segs:
            if not kf_done(s, root):
                fails.append(f"{s['id']} 关键帧未完成")
            if not clip_done(s, root):
                fails.append(f"{s['id']} 片段未完成")
            if not (s.get("audio_lines") or []):
                fails.append(f"{s['id']} 无配音记录（audio_lines 为空）")
        if not resolve(args.final).exists():
            fails.append(f"成片不存在：{args.final}")
        print(f"{WARN} 提示：脚本验不了口型、逐字、身份漂移、旁白落点归属 —— 必须人眼人耳复核。")

    # ---------------- 结论 ----------------
    hr("=")
    for w in warns:
        print(f"{WARN} {w}")
    if fails:
        print()
        for f in fails:
            print(f"{BAD} {f}")
        print(f"\n{BAD} 门控未通过（{len(fails)} 项）。")
        return 1
    print(f"{OK} {'门控通过' if args.gate else '看板读取完成'}。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
