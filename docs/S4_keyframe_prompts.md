# S4 关键帧生成清单（10 张）

> 工具：Amuse v3.8.2 · **Image → Text → Image**
> 统一参数：768 × 1344 / Steps 24 / Guidance 6.0 / Scheduler Euler Ancestral
> 负向词：用文末统一那份，**不要改**

## 身份锚分配（铁律）

| 段 | 画面 | 参考对象 | seed |
|---|---|---|---|
| SEG-01 | 山雾漫过溪涧，老松横斜 | 风格锚（提示词承载） | 2001 |
| SEG-02 | 青石上摊着七弦琴，露水未干 | 风格锚 | 2002 |
| SEG-03 | 琴弦振颤，草叶向两侧伏倒 | 风格锚 | 2003 |
| SEG-04 | 江面反白，一叶舟子缓缓移出画外 | 风格锚 | 2004 |
| **SEG-05** | **少年抬头，视线落在坡下人影** | **晏清**（角色首现） | **1001** |
| SEG-06 | 坡上抚琴少年 + 坡下远处小人影 | 风格锚（远影不入画主体） | 2006 |
| **SEG-07** | **溪边一琴一茶，两只茶盏并排** | **桑晚** | **1001** |
| SEG-08 | 山道尽头，采茶身影没入雾里 | 风格锚（远影） | 2008 |
| SEG-09 | 江上只有一张琴 | 风格锚 | 2009 |
| SEG-10 | 水面琴影被风吹散，涟漪荡开 | 风格锚 | 2010 |

> ⚠️ 只有 SEG-05 / SEG-07 用角色 seed 1001。其余 8 张 seed 各不同，方便你挑图。
> ⚠️ 同段最多一个角色入画主体，第二个只以远影/虚焦入画（SEG-06 即此用法）。

---

## SEG-01 · 山雾老松（seed 2001）

```text
a traditional Chinese ink wash painting of mountain mist drifting over a mountain stream,
an old pine tree leaning across the water, layered pale mountains in the far distance,
large areas of empty space, generous negative space, ink diffusion and wash,
monochrome ink with subtle colour accents, scattered perspective,
cinematic vertical composition, soft natural light, clean and airy,
highly detailed, masterpiece, best quality
```

## SEG-02 · 青石七弦琴（seed 2002）

> ⚠️ **两条实测教训（2026-10-12）**：
> 1. **正向提示词里不要写 `no X` 否定句** —— SD 系对正向否定遵循极差，
>    实测导致琴直接消失、只剩山水。否定一律放 Negative Prompt。
> 2. **`traditional Chinese ink wash painting` 不能打头** —— SDXL 的「水墨」概念
>    几乎绑定山水风景，一看到就往山里画。静物要改用 `a still life` 打头。
> 3. **负向里别写 `table, desk, furniture with legs`** —— 会误伤「琴搁在石台上」的支撑面。
>
> 正确做法：正向写**正面描述 + 明确主体 + 构图占位**；禁风景走**负向**。

```text
a still life of an ancient Chinese seven-stringed zither, ink wash painting style,
a long flat rectangular lacquered board with rounded ends,
seven strings running lengthwise along the dark surface,
the zither occupies the center of the frame, resting on a flat grey rock,
dew drops on the strings, moss at the rock's base,
plain empty background, monochrome ink with subtle colour accents,
soft natural light, clean and airy, highly detailed, masterpiece, best quality
```

**SEG-02 专用负向**（在通用负向基础上，禁风景、去掉误伤的桌案词）：

```text
photo, photorealistic, 3d render, plastic, saturated colors, neon,
modern elements, text, chinese characters, seal, signature, watermark,
paper texture border, torn edges, frame, scroll border,
collage, comic panels, blurry, low quality, deformed, extra limbs,
extra person, two people, crowd, multiple figures,

mountain, mountain range, landscape, scenery, river, waterfall, forest, trees, valley,

guitar, violin, cello, ukulele, electric guitar, modern musical instrument,
sound hole, guitar neck, headstock, frets, tuning pegs
```

## SEG-03 · 琴弦振颤（seed 2003）

> 💡 **改用规避策略**：这张干脆不画整琴，只拍弦和漆面的特写，
> 从根上避开"琴长什么样"的问题。

```text
a traditional Chinese ink wash painting, extreme close-up of seven parallel strings
on a dark lacquered wooden surface, fine vibration visible along the strings,
grass blades bending outward to both sides as if pushed by sound waves,
only strings and lacquer surface fill the frame,
large areas of empty space, generous negative space, ink diffusion and wash,
monochrome ink with subtle colour accents,
cinematic vertical composition, soft natural light, clean and airy,
highly detailed, masterpiece, best quality
```

## SEG-04 · 江面舟子（seed 2004）

```text
a traditional Chinese ink wash painting of a wide river surface rendered in pale white ink,
a tiny lone boat drifting slowly out of frame, distant shore barely suggested,
large areas of empty space, generous negative space, ink diffusion and wash,
monochrome ink with subtle colour accents, scattered perspective,
cinematic vertical composition, soft natural light, clean and airy,
highly detailed, masterpiece, best quality
```

## SEG-05 · 晏清首现（seed 1001）★

```text
a front-facing portrait of a handsome young scholar in his early twenties,
youthful smooth face, refined striking features,
head slightly raised, eyes looking toward the lower right,
slender build, loose long robes with tied-up hair,
seated behind a long flat rectangular ancient Chinese seven-stringed zither on a rock,
half body portrait, character centered, face clearly visible,

traditional Chinese ink wash painting, shuimo style, sumi-e,
large areas of empty space, generous negative space, ink diffusion and wash,
monochrome ink with subtle colour accents,
cinematic vertical composition, soft natural light, clean and airy,
highly detailed, masterpiece, best quality
```

## SEG-06 · 坡上坡下（seed 2006）

```text
a traditional Chinese ink wash painting seen from a high slope:
a young scholar with a guqin seated on the upper rock,
a small distant silhouette of a girl on the lower path, mist between them,
large areas of empty space, generous negative space, ink diffusion and wash,
monochrome ink with subtle colour accents, scattered perspective,
cinematic vertical composition, soft natural light, clean and airy,
highly detailed, masterpiece, best quality
```

## SEG-07 · 溪边茶盏（seed 1001）★

```text
a front-facing portrait of a beautiful young girl in her mid-teens,
delicate pretty face, braided hair, simple cloth dress, slender light build,
sitting by a stream, a long flat rectangular ancient Chinese seven-stringed zither and two tea cups side by side on a flat rock before her,
half body portrait, character centered, face clearly visible,

traditional Chinese ink wash painting, shuimo style, sumi-e,
large areas of empty space, generous negative space, ink diffusion and wash,
monochrome ink with subtle colour accents,
cinematic vertical composition, soft natural light, clean and airy,
highly detailed, masterpiece, best quality
```

## SEG-08 · 身影没入雾（seed 2008）

```text
a traditional Chinese ink wash painting of a mountain path fading into mist,
the small distant silhouette of a girl with a tea basket on her back disappearing into the fog,
large areas of empty space, generous negative space, ink diffusion and wash,
monochrome ink with subtle colour accents, scattered perspective,
cinematic vertical composition, soft natural light, clean and airy,
highly detailed, masterpiece, best quality
```

## SEG-09 · 江上独琴（seed 2009）

```text
a traditional Chinese ink wash painting of a lone seven-stringed zither on an empty riverbank,
an empty wide river stretching to the horizon, deserted landscape, quiet solitude,
large areas of empty space, generous negative space, ink diffusion and wash,
monochrome ink with subtle colour accents, quiet lonely atmosphere,
cinematic vertical composition, soft natural light, clean and airy,
highly detailed, masterpiece, best quality
```

## SEG-10 · 琴影吹散（seed 2010）

```text
a traditional Chinese ink wash painting of a guqin's reflection on water being broken by wind,
ripples spreading in widening circles, pale ink washes dissolving into the surface,
large areas of empty space, generous negative space, ink diffusion and wash,
monochrome ink with subtle colour accents,
cinematic vertical composition, soft natural light, clean and airy,
highly detailed, masterpiece, best quality
```

---

## 统一负向词（10 张通用）

> ⚠️ 最后一行是**治古琴变形**的，2026-10-12 实测必须加：
> 不加的话 SDXL 会把古琴画成吉他（有音孔有颈）或桌案（有四条腿）。

```text
photo, photorealistic, 3d render, plastic, saturated colors, neon,
modern elements, text, chinese characters, seal, signature, watermark,
paper texture border, torn edges, frame, scroll border,
collage, comic panels, blurry, low quality, deformed, extra limbs,
extra person, two people, crowd, multiple figures,
profile, side view, three-quarter view, back view, rear view,
looking away, turned away, eyes closed, obscured face,
old, elderly, aged, beard, mustache, wrinkles, ugly, deformed face,

guitar, violin, cello, ukulele, electric guitar, modern musical instrument,
sound hole, guitar neck, headstock, frets, tuning pegs,
table, desk, furniture with legs, four legs, stool
```

---

## 跑完怎么登记

每跑完一张，把**满意的**告诉我 seed，我统一做：

```bash
# 1) 复制 + 放大到 1296x2304
cp "$LOCALAPPDATA/Amuse/History/<对应文件>.png" keyframes/SEG-XX.png
ffmpeg -y -i keyframes/SEG-XX.png -vf "scale=1296:2304:flags=lanczos" keyframes/_s.png
mv keyframes/_s.png keyframes/SEG-XX.png

# 2) 参数存档 + 指纹
cp "$LOCALAPPDATA/Amuse/History/<对应文件>.json" docs/kf_SEG-XX_params.json
python pipeline/lock_assets.py --scan keyframes

# 3) 回填 manifest 并提交
git commit -m "[S4] SEG-XX 关键帧"
```

## 节奏与验收

- 每张 2.5 分钟，10 张约 25 分钟（不含挑图）
- **建议先跑 SEG-01 / 02 / 03 三张**，确认空镜的水墨感和构图过关，再一口气跑剩下 7 张
- 挑图标准：竖构图成立、留白 ≥1/3、墨色有层次、无纸边框/印章、无多人乱入
