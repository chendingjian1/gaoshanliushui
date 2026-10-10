#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""S3 段落切分：把镜头表打包成“段落”，产出 intermediate/segments.json 并回填 manifest.json

三条硬约束（超线即拆段）：
    1) 单段时长        <= 15.0 秒
    2) 单段镜头数      <= 3
    3) 单段台词密度    <= 3.0 字符/秒   (去标点字数 / 段时长)

用法：
    python pipeline/s3_segment.py
    python pipeline/s3_segment.py --max-sec 14 --max-shots 3 --density 2.8
    python pipeline/s3_segment.py --break-after 2,4,9     # 在这几个镜头号后强制断段
"""
import argparse
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OK, WARN, fix_stdout, load_json, save_json  # noqa: E402


def main():
    fix_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="intermediate/shot_analysis.json")
    ap.add_argument("--manifest", default="manifest.json")
    ap.add_argument("--max-sec", type=float, default=15.0)
    ap.add_argument("--max-shots", type=int, default=3)
    ap.add_argument("--density", type=float, default=3.0)
    ap.add_argument("--break-after", default="",
                    help="逗号分隔的镜头号，强制在其后断段，如 2,4,9")
    args = ap.parse_args()

    sa = load_json(args.shots)
    if not sa or not sa.get("shots"):
        print(f"{WARN} 读不到镜头表 {args.shots}，请先跑 s0_parse_script.py")
        return 1
    shots = sa["shots"]

    force = set()
    if args.break_after.strip():
        force = {int(x) for x in args.break_after.replace("，", ",").split(",") if x.strip()}

    segs, cur = [], []

    def flush():
        if cur:
            segs.append(list(cur))
            cur.clear()

    for s in shots:
        trial = cur + [s]
        dur = sum(x["duration"] for x in trial)
        if cur and (len(trial) > args.max_shots or dur > args.max_sec + 1e-6):
            flush()
            trial = [s]
        cur.append(s)
        if s["id"] in force:
            flush()
    flush()

    out_segments, problems, notes = [], [], []
    for i, group in enumerate(segs, 1):
        dur = round(sum(x["duration"] for x in group), 2)
        chars = sum(x["chars"] for x in group)
        density = round(chars / dur, 2) if dur else 0.0
        speakers = []
        for x in group:
            if x["chars"] and x["speaker"] and x["speaker"] not in speakers:
                speakers.append(x["speaker"])
        sid = f"SEG-{i:02d}"

        if dur > args.max_sec + 1e-6:
            problems.append(f"{sid} 时长 {dur}s 超过 {args.max_sec}s")
        if len(group) > args.max_shots:
            problems.append(f"{sid} 镜头数 {len(group)} 超过 {args.max_shots}")
        if chars and density > args.density:
            need = round(chars / args.density, 1)
            problems.append(
                f"{sid} 台词密度 {density} 字/秒 超过 {args.density}"
                f"（{chars} 字 / {dur}s，需 ≥ {need}s 或拆段）")
        if len(speakers) > 1:
            notes.append(f"{sid} 段内有 {len(speakers)} 个说话人 {speakers}；"
                         f"需要同框时注意角色一致性风险（建议改成单人镜头或侧影入画）")

        out_segments.append({
            "id": sid,
            "shots": [x["id"] for x in group],
            "shot_detail": [
                {"id": x["id"], "kind": x["kind"], "speaker": x["speaker"],
                 "text": x["text"], "chars": x["chars"], "duration": x["duration"]}
                for x in group
            ],
            "duration": dur,
            "shots_count": len(group),
            "speech_chars": chars,
            "density": density,
            "speakers": speakers,
            "content": " / ".join(
                (f"{x['kind']}:{x['text'][:18]}" if x["text"] else f"[{x['kind']}]")
                for x in group),
            "status": "planned",
            "keyframe": None,
            "keyframe_image_1": None,
            "clip": None,
            "audio_lines": [],
        })

    seg_json = {
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "rules": {"max_sec": args.max_sec, "max_shots": args.max_shots,
                  "max_density": args.density},
        "total_segments": len(out_segments),
        "total_duration": round(sum(s["duration"] for s in out_segments), 2),
        "segments": out_segments,
    }
    p1 = save_json("intermediate/segments.json", seg_json)

    mf = load_json(args.manifest, default={}) or {}
    mf.setdefault("episode", Path.cwd().name)
    mf.setdefault("spec", {"width": 1080, "height": 1920, "fps": 25, "aspect": "9:16"})
    mf.setdefault("gates", {})
    mf.setdefault("characters", [])
    mf.setdefault("voice_map", {})
    mf["segments"] = out_segments
    mf["segment_rules"] = seg_json["rules"]
    mf["updated_at"] = datetime.datetime.now().isoformat(timespec="seconds")
    p2 = save_json(args.manifest, mf)

    print(f"{OK} 切分完成 -> {p1}")
    print(f"{OK} 回填清单 -> {p2}")
    print(f"     共 {len(out_segments)} 段，总时长 {seg_json['total_duration']}s")
    print("     " + "-" * 56)
    print(f"     {'段号':<8}{'时长':>7}{'镜头':>6}{'字数':>6}{'密度':>7}  内容")
    for s in out_segments:
        flag = "!" if s["density"] > args.density else " "
        print(f"     {s['id']:<8}{s['duration']:>6.1f}s{s['shots_count']:>6}"
              f"{s['speech_chars']:>6}{s['density']:>6.2f}{flag}  {s['content'][:36]}")
    for n in notes:
        print(f"{WARN} {n}")
    if problems:
        print()
        for pr in problems:
            print(f"[FAIL] {pr}")
        print("     先修掉上面的问题，再往 S4 走。")
        return 1
    print(f"\n{OK} 三条硬约束全部通过，可以进 S4。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
