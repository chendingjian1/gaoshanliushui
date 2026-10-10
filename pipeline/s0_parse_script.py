#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""S0 剧本结构化：把剧本文本解析成 intermediate/shot_analysis.json

剧本格式（一行一个镜头）：
    【镜头01】[8s] 旁白：春秋，楚地。伯牙善鼓琴。
    【镜头02】[7s] 画面：山雾漫过溪涧。
    【镜头03】[7s] 台词(子期)：巍巍乎若泰山。

    - [8s] 时长可省略：有台词按语速自动估算，无台词用 --visual-sec
    - 行首 # 为注释，空行忽略

用法：
    python pipeline/s0_parse_script.py input/script.txt
    python pipeline/s0_parse_script.py input/script.txt --density 3.0 --visual-sec 6
"""
import argparse
import datetime
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OK, WARN, fix_stdout, project_root, resolve, save_json  # noqa: E402

SHOT_RE = re.compile(r"^【\s*镜头\s*(\d+)\s*】\s*(?:\[\s*([\d.]+)\s*s?\s*\])?\s*(.*)$")
KIND_RE = re.compile(r"^(旁白|画面|台词)\s*(?:[（(]\s*([^）)]+?)\s*[）)])?\s*[:：]\s*(.*)$")
# 不计入“发声字符”的符号（标点只影响停顿，不占发声时长）
PUNCT_RE = re.compile(r"[\s，。、；：？！…—～·「」『』“”‘’（）()《》〈〉,.;:?!\"'\-~]")
SPEECH_KINDS = ("旁白", "台词")


def main():
    fix_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("script", help="剧本文件，如 input/script.txt")
    ap.add_argument("--out", default="intermediate/shot_analysis.json")
    ap.add_argument("--density", type=float, default=3.0,
                    help="目标语速（字符/秒），用于估算未标时长的镜头。默认 3.0")
    ap.add_argument("--visual-sec", type=float, default=6.0,
                    help="无台词镜头的默认时长（秒）。默认 6")
    args = ap.parse_args()

    root = project_root()
    src = resolve(args.script)
    if not src.exists():
        print(f"{WARN} 找不到剧本文件：{src}")
        return 1

    shots, warns = [], []
    seen = set()
    for lineno, raw in enumerate(src.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = SHOT_RE.match(line)
        if not m:
            warns.append(f"第 {lineno} 行不符合【镜头N】格式，已跳过：{line[:36]}")
            continue
        sid = int(m.group(1))
        if sid in seen:
            warns.append(f"第 {lineno} 行镜头号 {sid} 重复，后者覆盖前者")
        seen.add(sid)

        dur_in = float(m.group(2)) if m.group(2) else None
        body = m.group(3).strip()
        km = KIND_RE.match(body)
        if km:
            kind = km.group(1)
            speaker = km.group(2) if kind == "台词" else ("旁白" if kind == "旁白" else None)
            text = km.group(3).strip()
        else:
            warns.append(f"第 {lineno} 行镜头 {sid} 缺少 旁白/画面/台词 前缀，按“画面”处理")
            kind, speaker, text = "画面", None, body

        speakable = text if kind in SPEECH_KINDS else ""
        chars = len(PUNCT_RE.sub("", speakable))
        chars_raw = len(speakable.replace(" ", ""))

        if dur_in is not None:
            dur = dur_in
            if chars and chars / dur > args.density:
                warns.append(
                    f"镜头 {sid} 台词 {chars} 字 / {dur}s = {chars/dur:.2f} 字每秒，"
                    f"超过 {args.density} 上限。建议时长 ≥ {round(chars/args.density, 1)}s"
                )
        elif chars:
            dur = max(3.0, round(chars / args.density * 2) / 2)
        else:
            dur = args.visual_sec

        shots.append({
            "id": sid,
            "kind": kind,
            "speaker": speaker,
            "text": text,
            "spoken_text": speakable,
            "chars": chars,
            "chars_raw": chars_raw,
            "duration": round(float(dur), 2),
            "duration_source": "explicit" if dur_in is not None else "estimated",
            "source_line": lineno,
        })

    shots.sort(key=lambda s: s["id"])
    out = {
        "meta": {
            "source": str(src.relative_to(root)) if root in src.parents or src.parent == root else str(src),
            "parsed_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "density_target": args.density,
            "visual_sec_default": args.visual_sec,
            "total_shots": len(shots),
            "total_duration": round(sum(s["duration"] for s in shots), 2),
            "speech_shots": sum(1 for s in shots if s["chars"] > 0),
        },
        "shots": shots,
    }
    p = save_json(args.out, out)

    print(f"{OK} 解析完成 -> {p}")
    print(f"     镜头数 {out['meta']['total_shots']}，"
          f"含台词镜头 {out['meta']['speech_shots']}，"
          f"总时长预估 {out['meta']['total_duration']}s")
    for w in warns:
        print(f"{WARN} {w}")
    if warns:
        print(f"     共 {len(warns)} 条提醒，请先处理再进 S1。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
