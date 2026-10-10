# -*- coding: utf-8 -*-
"""公共工具：UTF-8 输出、项目根目录、JSON 读写、ffprobe 探测。

所有脚本都从本文件取路径与工具函数，保证口径一致。
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def fix_stdout():
    """Windows 控制台默认 cp936，打印中文可能崩；统一切成 UTF-8。"""
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


def project_root() -> Path:
    """pipeline/ 的上一级就是项目根。"""
    return Path(__file__).resolve().parent.parent


def resolve(p) -> Path:
    """相对路径一律相对项目根解析。"""
    p = Path(p)
    return p if p.is_absolute() else (project_root() / p)


def load_json(p, default=None):
    p = resolve(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def save_json(p, obj):
    p = resolve(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p


def which(name: str):
    """先在 PATH 找，再试环境变量指定的完整路径。"""
    env = os.environ.get(name.upper())
    if env and Path(env).exists():
        return env
    return shutil.which(name)


def run(cmd, timeout=120):
    """跑外部命令，返回 (returncode, stdout, stderr)。找不到可执行文件返回 (-1, '', 原因)。"""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
        return r.returncode, r.stdout or "", r.stderr or ""
    except FileNotFoundError:
        return -1, "", f"找不到可执行文件：{cmd[0]}（请装好或设置同名环境变量指向完整路径）"
    except subprocess.TimeoutExpired:
        return -2, "", f"超时：{cmd[0]}"


def ffprobe_info(path):
    """返回 dict：duration / width / height / fps / has_audio / audio_rate / codec。
    读不到返回 None。"""
    exe = which("ffprobe")
    if not exe:
        return None
    rc, out, err = run([exe, "-v", "error", "-print_format", "json",
                        "-show_format", "-show_streams", str(path)])
    if rc != 0 or not out.strip():
        return None
    try:
        data = json.loads(out)
    except Exception:
        return None
    info = {"duration": None, "width": None, "height": None, "fps": None,
            "has_audio": False, "audio_rate": None, "video_codec": None,
            "audio_codec": None}
    fmt = data.get("format", {})
    if fmt.get("duration"):
        info["duration"] = round(float(fmt["duration"]), 3)
    for s in data.get("streams", []):
        if s.get("codec_type") == "video":
            info["width"] = s.get("width")
            info["height"] = s.get("height")
            info["video_codec"] = s.get("codec_name")
            fr = s.get("avg_frame_rate") or s.get("r_frame_rate") or "0/0"
            try:
                num, den = fr.split("/")
                den = float(den)
                info["fps"] = round(float(num) / den, 3) if den else None
            except Exception:
                pass
            if info["duration"] is None and s.get("duration"):
                info["duration"] = round(float(s["duration"]), 3)
        elif s.get("codec_type") == "audio":
            info["has_audio"] = True
            info["audio_codec"] = s.get("codec_name")
            info["audio_rate"] = s.get("sample_rate")
    return info


def audio_duration(path):
    """只取音频时长（秒）。"""
    info = ffprobe_info(path)
    return info["duration"] if info else None


# ---------- 终端小工具 ----------
OK = "[ OK ]"
BAD = "[FAIL]"
WARN = "[WARN]"


def hr(char="-", n=72):
    print(char * n)
