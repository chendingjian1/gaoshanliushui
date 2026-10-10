#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P2 旁白落点规划 + 混音脚本生成。

落点铁律：每条语音只锚定在「画面即其语义所指」的那一只镜头里，
          且必须整体落在该镜头的时间窗内（镜头窗 = 段内前面镜头的时长累加）。

做法：先把每个镜头在段内的时间窗算出来，再把该镜头的配音放进它自己的窗里；
      装不下时给出所需 atempo（加速倍数）并明确告警 —— 不靠"哪段有空窗就近塞"。

产出：
    audio/mix/plan.json     逐条落点表（承载段 / 承载镜头 / 镜头窗 / 段内入点 / 是否加速 / 是否越窗）
    audio/mix/mix.sh        一次性混出整条音轨的 ffmpeg 脚本
用法：
    python pipeline/narration_timing.py
    python pipeline/narration_timing.py --intro-sec 4 --outro-sec 6 --lead-in 0.4
"""
import argparse
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (OK, BAD, WARN, fix_stdout, load_json, resolve,  # noqa: E402
                    save_json, ffprobe_info, which)


def main():
    fix_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("--segments", default="intermediate/segments.json")
    ap.add_argument("--manifest", default="manifest.json")
    ap.add_argument("--lines-dir", default="audio/lines")
    ap.add_argument("--intro-sec", type=float, default=0.0, help="片头字幕卡时长")
    ap.add_argument("--outro-sec", type=float, default=0.0, help="片尾字幕卡时长")
    ap.add_argument("--lead-in", type=float, default=0.35, help="语音相对本镜头起点的提前量")
    ap.add_argument("--loudness", default="-16", help="目标响度 LUFS")
    args = ap.parse_args()

    seg_json = load_json(args.segments)
    mf = load_json(args.manifest, default={}) or {}
    if not seg_json:
        print(f"{BAD} 读不到 {args.segments}")
        return 1
    ffmpeg = which("ffmpeg")
    if not ffmpeg:
        print(f"{BAD} 找不到 ffmpeg（需要它读 wav 时长、并最终混音）")
        return 1

    lines_dir = resolve(args.lines_dir)
    plan, problems, warnings = [], [], []
    t_cursor = args.intro_sec

    for seg in seg_json["segments"]:
        seg_start = t_cursor
        seg_dur = float(seg["duration"])
        in_seg = 0.0                       # 镜头在段内的游标
        for sh in seg["shot_detail"]:
            shot_len = float(sh["duration"])
            win_start, win_end = in_seg, in_seg + shot_len
            in_seg = win_end
            if sh["chars"] <= 0:
                continue

            path = lines_dir / f"SHOT-{sh['id']:02d}.wav"
            if not path.exists():
                problems.append(f"{seg['id']} / 镜头{sh['id']} 缺配音："
                                f"{path.relative_to(resolve('.')) if resolve('.').as_posix() in path.as_posix() else path}")
                continue
            info = ffprobe_info(path)
            src_dur = info["duration"] if info else None
            if not src_dur:
                problems.append(f"{seg['id']} / 镜头{sh['id']} 读不出音频时长")
                continue

            start_in = win_start + args.lead_in
            avail = win_end - start_in           # 本镜头窗内还剩多少可用时间
            atempo = 1.0
            if src_dur > avail + 1e-3:
                atempo = round(src_dur / avail, 3) if avail > 0 else 99.0
                warnings.append(
                    f"{seg['id']} / 镜头{sh['id']}：本镜头窗 {shot_len:.1f}s 装不下 "
                    f"{src_dur:.2f}s 配音，需加速到 {atempo}x。"
                    f"（根治办法是把这只镜头的时长加长到 ≥ "
                    f"{round(start_in - win_start + src_dur + 0.1, 1)}s，或把台词拆句）")
            eff = src_dur / atempo if atempo else src_dur
            start_abs = round(seg_start + start_in, 3)
            end_abs = round(start_abs + eff, 3)
            seg_end_abs = round(seg_start + seg_dur, 3)
            fits_shot = end_abs <= round(seg_start + win_end, 3) + 1e-3
            fits_seg = end_abs <= seg_end_abs + 1e-3
            if not fits_seg:
                problems.append(
                    f"{seg['id']} / 镜头{sh['id']} 越出本段：绝对 {end_abs:.2f}s > "
                    f"段尾 {seg_end_abs:.2f}s")

            plan.append({
                "shot": sh["id"], "segment": seg["id"], "speaker": sh["speaker"],
                "text": sh["text"],
                "file": path.relative_to(resolve(".")).as_posix(),
                "holder": {"segment": seg["id"], "shot": sh["id"],
                           "shot_window_in_segment": [round(win_start, 3), round(win_end, 3)],
                           "shot_window_abs": [round(seg_start + win_start, 3),
                                               round(seg_start + win_end, 3)]},
                "src_duration": round(src_dur, 3),
                "atempo": atempo,
                "effective_duration": round(eff, 3),
                "start_in_segment": round(start_in, 3),
                "start_abs": start_abs, "end_abs": end_abs,
                "segment_start": round(seg_start, 3), "segment_end": seg_end_abs,
                "fits_in_shot": fits_shot, "fits_in_segment": fits_seg,
                "speedup_flag": abs(atempo - 1.0) > 1e-3,
            })
        t_cursor = seg_start + seg_dur

    total_sec = round(t_cursor + args.outro_sec, 3)
    p = save_json("audio/mix/plan.json", {
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "spec": mf.get("spec", {}),
        "timeline": {"intro_sec": args.intro_sec, "video_sec": round(t_cursor, 3),
                     "outro_sec": args.outro_sec, "total_sec": total_sec,
                     "loudness_lufs": args.loudness},
        "rule": "每条语音锚定在自己的镜头窗内；不得越窗、不得越段。",
        "lines": plan,
    })

    # ---------- 混音脚本 ----------
    outs = [l for l in plan if l["fits_in_segment"]]
    if outs:
        parts, inputs = [], []
        for i, l in enumerate(outs):
            inputs += ["-i", l["file"]]
            chain = []
            if abs(l["atempo"] - 1.0) > 1e-3:
                chain.append(f"atempo={l['atempo']:.4f}")
            chain.append(f"adelay={int(round(l['start_abs'] * 1000))}:all=1")
            parts.append(f"[{i}:a]" + ",".join(chain) + f"[a{i}]")
        labels = "".join(f"[a{i}]" for i in range(len(outs)))
        if len(outs) > 1:
            parts.append(f"{labels}amix=inputs={len(outs)}:normalize=0:dropout_transition=0[mix]")
            mix_label = "[mix]"
        else:
            mix_label = "[a0]"
        parts.append(f"{mix_label}apad,atrim=0:{total_sec},"
                     f"loudnorm=I={args.loudness}:TP=-1.5:LRA=11,"
                     f"aformat=sample_rates=48000:channel_layouts=stereo[out]")

        sh = ["#!/usr/bin/env bash",
              "# 由 narration_timing.py 自动生成 —— 不要手改，改脚本重跑。",
              "set -euo pipefail",
              'FFMPEG="${FFMPEG:-ffmpeg}"',
              "mkdir -p audio/mix",
              "$FFMPEG -y \\"]
        for i in range(0, len(inputs), 2):
            sh.append(f'  {inputs[i]} "{inputs[i+1]}" \\')
        sh.append('  -filter_complex "')
        for part in parts[:-1]:
            sh.append(f"    {part};")
        sh.append(f"    {parts[-1]}\" \\")
        sh.append('  -map "[out]" -c:a pcm_s16le audio/mix/mix.wav')
        sh.append('echo "OK -> audio/mix/mix.wav"')
        mix_path = resolve("audio/mix/mix.sh")
        mix_path.parent.mkdir(parents=True, exist_ok=True)
        mix_path.write_text("\n".join(sh) + "\n", encoding="utf-8")
        print(f"{OK} 混音脚本 -> {mix_path}")
        print("     跑法（Git Bash）：bash audio/mix/mix.sh")

    print(f"{OK} 落点表 -> {p}")
    print(f"     时间轴：片头 {args.intro_sec}s + 正文 {round(t_cursor,2)}s "
          f"+ 片尾 {args.outro_sec}s = {total_sec}s")
    print()
    print(f"{'镜头':<6}{'承载段':<8}{'承载镜头':<9}{'镜头窗(绝对)':>17}{'入点':>8}{'时长':>7}{'加速':>6}  台词")
    for l in plan:
        w = l["holder"]["shot_window_abs"]
        print(f"{l['shot']:<6}{l['segment']:<8}{('镜头'+str(l['holder']['shot'])):<9}"
              f"{f'{w[0]:.1f}-{w[1]:.1f}s':>17}{l['start_abs']:>7.2f}s"
              f"{l['effective_duration']:>6.2f}s{l['atempo']:>6.2f}  {l['text'][:20]}")

    for w in warnings:
        print(f"{WARN} {w}")
    if problems:
        print()
        for pr in problems:
            print(f"{BAD} {pr}")
        return 1
    print(f"\n{OK} 每条语音都落在自己的镜头窗与段内。")
    print(f"{WARN} 脚本只能验“装得下、锚得对”；验不了“配得妙”——请对着关键帧逐条人耳核对画面归属。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
