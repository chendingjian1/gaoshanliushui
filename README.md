# 漫剧项目模板

一个可以直接 `git init` 开工的竖屏漫剧项目骨架。全流程用本地工具：ComfyUI 出图 → Kdenlive 运镜 → Piper/Audacity 配音 → FFmpeg 合成 → Git 管版本。

配套文档：`../漫剧制作全流程手册.md`

---

## 一、这份模板是什么

```
├── manifest.json           ★ 唯一进度真源：规格/角色/分段/状态/门控
├── .gitignore              小文件进库、大文件不进库
├── input/
│   ├── script.txt          剧本（【镜头NN】格式，含示例）
│   └── characters.json     角色卡
├── refs/
│   ├── style/              S1 风格锚样张（进库）
│   └── characters/         角色定妆图（进库）
├── keyframes/              S4 每段首帧（默认不进库）
├── clips/                  S5 每段片段（不进库）
├── audio/
│   ├── lines_raw/          Piper 原始输出
│   ├── lines/              归一后的配音（48k 单声道）
│   └── mix/                plan.json 落点表 + mix.sh + mix.wav
├── subs/                   .ass 字幕文件
├── output/                 片头/片尾/成片
├── build/                  concat.txt + concat.sh
├── pipeline/               全部自动化脚本（进库）
├── intermediate/           shot_analysis.json / segments.json / voice_report.json
└── assets.lock.json        大文件指纹锁（进库）
```

## 二、开跑

```bash
cd 漫剧项目模板
git init
git add .
git commit -m "[P0] 初始化项目骨架"

# 1) 剧本 -> 镜头表
python pipeline/s0_parse_script.py input/script.txt

# 2) 镜头表 -> 段落表（同时回填 manifest.json）
python pipeline/s3_segment.py

# 3) 看进度看板
python pipeline/gate_check.py

# 4) 提交生成前门控（没过不许开跑）
python pipeline/gate_check.py --gate pre_gen
```

后面每一步的详细做法看手册。常用脚本一览：

| 脚本 | 阶段 | 作用 |
|---|---|---|
| `s0_parse_script.py` | S0 | 剧本 → 镜头表 |
| `s3_segment.py` | S3 | 镜头表 → 段落表 + 回填清单 |
| `gate_check.py` | 全程 | 进度看板 + 两道门控 |
| `piper_tts.py` | P1 | Piper 批量配音 + 变调区分角色 |
| `narration_timing.py` | P2 | 落点表 + 生成 `mix.sh` |
| `s5_motion_ffmpeg.py` | S5 备选 | 静帧 → 运镜片段（Kdenlive 的替代品） |
| `build_concat_list.py` | P4 | 生成绝对路径拼接列表 + `concat.sh` |
| `verify_media.py` | P5 | 容器层体检（时长/尺寸/帧率/音轨） |
| `lock_assets.py` | Git | 给大文件算指纹写进 `assets.lock.json` |

## 三、配置 CLI 工具路径

脚本用 `PATH` 找 `ffmpeg` / `ffprobe` / `piper`。找不到时设环境变量指向完整路径：

```bash
export FFMPEG="/c/你的路径/ffmpeg.exe"
export FFPROBE="/c/你的路径/ffprobe.exe"
export PIPER="/c/你的路径/piper.exe"
```

## 四、当前模板里的示例状态

已经预跑过一遍《高山流水》示例：16 个镜头 → 10 个段落 / 124s。可以直接跑 `gate_check.py` 看到进度看板长什么样。想从零开始就清掉 `intermediate/`、`keyframes/`、`clips/`、`audio/` 里的内容，并把 `manifest.json` 的 `segments` 改回 `[]`。
