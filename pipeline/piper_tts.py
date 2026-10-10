#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P1-A 配音合成：用 Piper 逐条生成语音，并统一到 48kHz / 单声道。

分工：
    Piper   负责“念出来”（本地、离线、零 Key）
    FFmpeg  负责“统一采样率 + 变调/变速区分角色”
    Audacity 负责后面的降噪、压缩、响度（见手册 9.3）

voice_map 写法（manifest.json）：
    "voice_map": {
      "default": {"model": "zh_CN-huayan-medium.onnx", "length_scale": 1.05,
                  "pitch": 0, "atempo": 1.0},
      "旁白":  {"model": "zh_CN-huayan-medium.onnx", "length_scale": 1.10,
               "pitch": -2.0, "atempo": 0.96},
      "子期":  {"model": "zh_CN-huayan-medium.onnx", "length_scale": 1.02,
               "pitch": -4.0, "atempo": 1.02}
    }
    pitch 单位=半音；atempo 为变速倍数（保持音高不变）。

用法：
    python pipeline/piper_tts.py --dry-run          # 先看要跑什么
    python pipeline/piper_tts.py                    # 正式合成
    python pipeline/piper_tts.py --only 5,7         # 只重做某几个镜头
环境变量 PIper 路径可用：set PIPER=C:\\piper\\piper.exe
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (OK, BAD, WARN, fix_stdout, load_json, resolve, run,  # noqa: E402
                    save_json, which, ffprobe_info)


def build_filter(rate, pitch, atempo):
    """拼 ffmpeg 音频滤镜：先变速不变调(atemo)，再变调并补回时长。"""
    chain = []
    sr = int(rate or 22050)
    if abs(atempo - 1.0) > 1e-3:
        chain.append(f"atempo={atempo:.4f}")
    if abs(pitch) > 1e-3:
        k = 2 ** (pitch / 12.0)
        chain.append(f"asetrate={int(sr * k)}")
        chain.append(f"aresample={sr}")
        chain.append(f"atempo={1.0 / k:.4f}")
    return ",".join(chain)


def main():
    fix_stdout()
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="intermediate/shot_analysis.json")
    ap.add_argument("--manifest", default="manifest.json")
    ap.add_argument("--piper", default=None, help="piper 可执行文件完整路径")
    ap.add_argument("--voices-dir", default=None, help="存放 .onnx 音色模型的目录")
    ap.add_argument("--raw-dir", default="audio/lines_raw")
    ap.add_argument("--out-dir", default="audio/lines")
    ap.add_argument("--only", default="", help="只做这些镜头号，逗号分隔")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    sa = load_json(args.shots)
    mf = load_json(args.manifest, default={}) or {}
    if not sa:
        print(f"{BAD} 读不到 {args.shots}")
        return 1

    vmap = mf.get("voice_map", {}) or {}
    default_vc = vmap.get("default", {"model": "zh_CN-huayan-medium.onnx",
                                      "length_scale": 1.05, "pitch": 0, "atempo": 1.0})
    only = {int(x) for x in args.only.replace("，", ",").split(",") if x.strip()}

    piper = args.piper or which("piper")
    ffmpeg = which("ffmpeg")
    voices_dir = resolve(args.voices_dir) if args.voices_dir else None

    lines = [s for s in sa["shots"] if s["chars"] > 0 and (not only or s["id"] in only)]
    if not lines:
        print(f"{WARN} 没有需要合成的台词镜头。")
        return 0

    print(f"待合成 {len(lines)} 条：" + ", ".join(f"镜头{s['id']}" for s in lines))
    if not piper:
        print(f"{BAD} 找不到 piper。请用 --piper 指定完整路径，或设环境变量 PIPER。")
        print("      下载：https://github.com/rhasspy/piper/releases")
        return 1
    if not ffmpeg:
        print(f"{BAD} 找不到 ffmpeg（用来统一采样率与变调）。")
        return 1

    raw_dir, out_dir = resolve(args.raw_dir), resolve(args.out_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 保证所有音色模型必须存在，缺一个就整体停（避免做一半）
    plan = []
    for s in lines:
        vc = dict(default_vc)
        vc.update(vmap.get(s["speaker"] or "default", {}) or {})
        model = vc.get("model", default_vc["model"])
        model_path = Path(model)
        if not model_path.is_absolute() and voices_dir:
            model_path = voices_dir / model
        if not model_path.exists():
            print(f"{BAD} 音色模型不存在：{model_path}（说话人：{s['speaker']}）")
            print("      中文音色下载：https://huggingface.co/rhasspy/piper-voices/tree/main/zh")
            return 1
        plan.append((s, vc, model_path))

    if args.dry_run:
        for s, vc, mp in plan:
            print(f"  [DRY] 镜头{s['id']:>2} {s['speaker']}: "
                  f"{s['spoken_text'][:24]}  | model={mp.name} "
                  f"length_scale={vc.get('length_scale', 1.05)} "
                  f"pitch={vc.get('pitch', 0)}")
            print(f"        filter={build_filter(22050, vc.get('pitch', 0)*0+vc.get('pitch', 0),
                                              vc.get('atempo', 1.0)) or '(无)'}")
        return 0

    results, failed = [], []
    for s, vc, mp in plan:
        raw = raw_dir / f"SHOT-{s['id']:02d}.wav"
        out = out_dir / f"SHOT-{s['id']:02d}.wav"
        cmd = [piper, "--model", str(mp), "--output_file", str(raw),
               "--length_scale", str(vc.get("length_scale", 1.05))]
        if mp.with_suffix(mp.suffix + ".json").exists():
            cmd += ["--config", str(mp.with_suffix(mp.suffix + ".json"))]
        print(f"  → 镜头{s['id']:>2} [{s['speaker']}] {s['spoken_text'][:26]}")
        rc, so, se = run(cmd, timeout=300)
        if rc != 0 and not raw.exists():
            # Piper 的文本从 stdin 读；上面失败多半是没喂文本，这里重试一次
            try:
                import subprocess
                r = subprocess.run(cmd, input=s["spoken_text"], capture_output=True,
                                   text=True, encoding="utf-8", timeout=300)
                rc = r.returncode
                if rc != 0:
                    se = r.stderr
            except Exception as e:  # pragma: no cover
                rc, se = 1, str(e)
        if not raw.exists():
            failed.append((s["id"], se.strip()[:120] or "未产出 wav"))
            continue

        chain = build_filter(22050, float(vc.get("pitch", 0) or 0),
                             float(vc.get("atempo", 1.0) or 1.0))
        af = (chain + "," if chain else "") + "aresample=48000,aformat=sample_rates=48000:channel_layouts=mono"
        rc2, _, se2 = run([ffmpeg, "-y", "-i", str(raw), "-af", af,
                           "-c:a", "pcm_s16le", str(out)])
        if rc2 != 0 or not out.exists():
            failed.append((s["id"], f"ffmpeg 归一失败：{se2.strip()[:100]}"))
            continue
        info = ffprobe_info(out)
        results.append({
            "shot": s["id"], "speaker": s["speaker"], "text": s["spoken_text"],
            "file": str(out.relative_to(resolve("."))).replace("\\", "/"),
            "duration": info["duration"] if info else None,
            "chars": s["chars"],
            "chars_per_sec": round(s["chars"] / info["duration"], 2)
            if info and info["duration"] else None,
            "voice": {"model": mp.name, "length_scale": vc.get("length_scale", 1.05),
                      "pitch": vc.get("pitch", 0), "atempo": vc.get("atempo", 1.0)},
        })

    p = save_json("intermediate/voice_report.json", {
        "generated_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "lines": results, "failed": [{"shot": a, "reason": b} for a, b in failed],
    })

    print()
    print(f"{'镜头':<7}{'角色':<8}{'时长':>7}{'字/秒':>8}  台词")
    for r in results:
        cps = f"{r['chars_per_sec']:.2f}" if r["chars_per_sec"] else "--"
        print(f"{r['shot']:<7}{(r['speaker'] or '-'):<8}{(r['duration'] or 0):>6.2f}s"
              f"{cps:>8}  {r['text'][:26]}")
    print(f"\n{OK} 成功 {len(results)} 条 -> {out_dir}")
    print(f"{OK} 报告 -> {p}")
    if failed:
        print()
        for sid, why in failed:
            print(f"{BAD} 镜头 {sid} 失败：{why}")
        return 1
    print(f"{WARN} 请人耳逐条听一遍：有没有吞字、多字、发音错。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
