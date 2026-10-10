#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P4-A 生成 concat 拼接列表。

铁律：列表里必须写绝对路径（相对路径会按列表文件所在目录解析 -> Impossible to open）。
顺序：片头 -> SEG-01..SEG-NN -> 片尾，全部可配置缺省跳过。

用法：
    python pipeline/build_concat_list.py
    python pipeline/build_concat_list.py --intro output/00_intro.mp4 --outro output/99_outro.mp4
    python pipeline/build_concat_list.py --exclude SEG-04        # 排除作废段
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OK, BAD, WARN, fix_stdout, load_json, resolve, ffprobe_info  # noqa: E402


def main():
    fix_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("--segments", default="intermediate/segments.json")
    ap.add_argument("--clips-dir", default="clips")
    ap.add_argument("--intro", default="output/00_intro.mp4")
    ap.add_argument("--outro", default="output/99_outro.mp4")
    ap.add_argument("--exclude", default="", help="排除的段号，逗号分隔")
    ap.add_argument("--out", default="build/concat.txt")
    args = ap.parse_args()

    seg_json = load_json(args.segments)
    if not seg_json:
        print(f"{BAD} 读不到 {args.segments}")
        return 1

    exclude = {x.strip() for x in args.exclude.replace("，", ",").split(",") if x.strip()}
    clips_dir = resolve(args.clips_dir)

    ordered, missing, meta = [], [], []
    def add(p, label):
        p = resolve(p)
        if not p.exists():
            if label != "片头" and label != "片尾":
                missing.append(f"{label}: {p}")
            return
        info = ffprobe_info(p) or {}
        ordered.append(p)
        meta.append({"file": str(p).replace("\\", "/"), "label": label,
                     "duration": info.get("duration"),
                     "size": f"{info.get('width')}x{info.get('height')}",
                     "fps": info.get("fps"), "audio": info.get("has_audio")})

    add(args.intro, "片头")
    for seg in seg_json["segments"]:
        if seg["id"] in exclude:
            continue
        add(f"{args.clips_dir}/{seg['id']}.mp4", seg["id"])
    add(args.outro, "片尾")

    if not ordered:
        print(f"{BAD} 一段都没找到。先确认 clips/ 下有 SEG-XX.mp4")
        return 1

    # 一致性检查：分辨率 / 帧率 / 音轨有无 必须统一，否则 -c copy 会拼接错位或失败
    warns = []
    shapes = {(m["size"], m["fps"]) for m in meta}
    if len(shapes) > 1:
        warns.append(f"分辨率/帧率不一致：{sorted(shapes)} —— concat -c copy 会出问题，"
                     f"必须统一（Kdenlive 用同一个项目配置导出所有段）")
    audios = {bool(m["audio"]) for m in meta}
    if len(audios) > 1:
        warns.append("有的段有音轨、有的没有 —— 必须统一（本产线所有段都应为无声，"
                     "音轨在最后一步整体叠上去）")

    # 第一段自带音轨时，后续段必须有音轨才不会错位；这里只提示
    lines = ["# 由 build_concat_list.py 生成 —— 不要手改，改脚本重跑。",
             "# 绝对路径；配合 -f concat -safe 0 使用。"]
    for p in ordered:
        lines.append(f"file '{p.as_posix()}'")
    out = resolve(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 顺手生成拼接脚本
    list_name = out.name
    sh = ["#!/usr/bin/env bash",
          "# 由 build_concat_list.py 自动生成 —— 不要手改。",
          "set -euo pipefail",
          'FFMPEG="${FFMPEG:-ffmpeg}"',
          'mkdir -p output',
          f"$FFMPEG -y -f concat -safe 0 -i build/{list_name} -c copy output/final_silent.mp4",
          "# 若上面报错，说明各段编码/尺寸不一致，改用重编码版：",
          "# $FFMPEG -y -f concat -safe 0 -i build/" + list_name +
          " -c:v libx264 -crf 16 -pix_fmt yuv420p -r 25 output/final_silent.mp4",
          'echo "OK -> output/final_silent.mp4"']
    shp = out.with_name("concat.sh")
    shp.write_text("\n".join(sh) + "\n", encoding="utf-8")

    total = sum((m["duration"] or 0) for m in meta)
    print(f"{OK} 列表 -> {out}（{len(ordered)} 项，合计 {total:.2f}s）")
    print()
    print(f"{'序号':<5}{'标签':<9}{'时长':>8}{'尺寸':>12}{'帧率':>7}  音轨")
    for i, m in enumerate(meta, 1):
        print(f"{i:<5}{m['label']:<9}{(m['duration'] or 0):>7.2f}s{m['size']:>12}"
              f"{(m['fps'] or 0):>7}{('有' if m['audio'] else '无'):>4}")
    for m in missing:
        print(f"{BAD} 缺件：{m}")
    for w in warns:
        print(f"{WARN} {w}")
    if missing or warns:
        return 1
    print(f"\n{OK} 列表可用。执行：bash build/concat.sh  或直接跑手册里的 concat 命令")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
