---
name: anatomy-builder-3d
description: 100% 纯代码零 AI 视频算力成本的「你打造了一个 XX」3D 人体解剖工程科普短视频全流程 Skill（深度拆解对标抖音 Vibe Coding 黑马「尹的AI动画馆」78 天 21.9 万粉、5,387 万播放、单条《你打造了一个肩膀》25.2 万赞打法，并经原创 68 秒《你打造了一个膝盖》实测跑通）：采用「免费开源 Z-Anatomy 真实全身 9 大系统解剖 3D 库 → Blender 无头精准剥离并细分平滑 → VO-First 快节奏女声配音 + 乐高卡点装配音效 + 轻快科技纯音乐 → Three.js + Playwright 1080×1920 30fps 纯代码实时渲染（天蓝医疗棚光、红白渐变肌肉、冰蓝半月板、半透明 X 光透视内部韧带、3D 实时投影标注引线、无缝外层皮肤包覆）→ -14.0 LUFS 广播母带与 20 格质检图」。内置 6 套高频人体部位蓝图（膝盖/肩膀/手肘/手掌/脚踝/脊柱）与一键器官检索工具，换个部位几分钟零成本出新片。用户说「做一条尹的AI动画馆同款」「你打造了一个肩膀/膝盖/手肘」「纯代码 3D 人体解剖科普」「Vibe Coding 3D 科普视频」「Z-Anatomy 动画」时使用，哪怕没提 Skill 名字。End-to-end 100% pure-code zero-AI-video-cost 3D Anatomical Engineering Explainer studio (Z-Anatomy open-source meshes + Blender headless extraction + VO-first clock & snap SFX + Three.js/Playwright 1080x1920 30fps renderer with live 3D-projected callouts).
---

# Anatomy Builder 3D · 纯代码 3D 人体工程科普短视频 Skill

本 Skill 基于对抖音 Vibe Coding 爆款号「尹的AI动画馆」（78 天 95 条涨粉 21.9 万、《你打造了》合集播破 5,387 万、单条《你打造了一个肩膀》25.2 万赞）的逐帧逆向拆解，并经原创 68 秒 1080×1920 成片《你打造了一个膝盖》全流程实测跑通。

**核心优势：零 AI 视频抽卡费用、零融化畸变、零手工建模。** 直接调用开源医学级 **Z-Anatomy（CC BY-SA 4.0）** 全身 9 大系统 3D 解剖模型，通过 Blender 无头自动剥离细分 + Three.js 纯代码导演运镜、透视拆装与实时 3D 投影标注线，本地约 2 分钟产出一条 1080×1920 30fps 电影级科普成片。

---

## 0. 开工前先确认 2 件事

1. **用中文与用户沟通**。
2. **先定人体部位选题**：
   - 问用户要“打造”哪个人体部位；没想好就从 [`templates/body_part_blueprints.json`](templates/body_part_blueprints.json) 里推 3 个最容易爆的部位（`膝盖` / `肩膀` / `手肘` / `手掌` / `脚踝` / `脊柱`）。
   - 也可随时跑 `python scripts/fetch_anatomy_library.py --search <英文解剖词>` 检索全身 9 大系统（骨骼、关节韧带、肌肉滑囊、心血管、神经、内脏、皮肤分区）任意零件！

> 必备本地依赖：Python 3.10+、`pip install edge-tts numpy scipy opencv-python pillow playwright`、命令行可用的 `ffmpeg`/`ffprobe`、本机已安装 **Blender**（无头剥离平滑 `.glb`）与 **Chrome/Edge**（Playwright WebGL 渲染）以及 **Node.js**（离线安装一次 `three@0.170.0`）。

---

## 1. 铁律总纲：做出 25 万赞级纯代码 3D 解剖片的 5 条法则

详细拆解与避坑实测见 [`references/bugfix_script_formula.md`](references/bugfix_script_formula.md) 与 [`references/pitfalls_and_fixes.md`](references/pitfalls_and_fixes.md)：

1. **用开源真实医学解剖网格（Z-Anatomy），绝不让 AI 手搓粗糙几何体**：
   - 首次运行 `scripts/fetch_anatomy_library.py` 下载一次 90 MB 开源全身 `.glb` 压缩包并本地永久缓存，后续每集只需按零件名自动抽取出 `1–2 MB` 的单一部位平滑 `anatomy_clean.glb`。
2. **「工程师修 Bug」6 轮迭代剧本公式（完播率核心！）**：
   - 严禁照念教科书！必须把观众变成设计师：`把[极简原型]装上 → 出 Bug（滑脱/卡住/磨损）→ 打补丁 → 揭晓“这就是[医学名词]”` 循环 5–6 轮，最后套上皮肤收束为 `你打造了一个[部位]`。
3. **VO-First 先配音定节拍 + 乐高式卡点装配音效**：
   - 先跑 `scripts/build_vo_and_audio.py` 生成快节奏清脆女声口播（约 `5.5 字/秒`）与毫秒级 `build/beat_timing.json`，每装上一个零件自动卡入清脆 `snap / pop / ding / warn / whoosh` 装配音效 + 轻快科技钢琴纯音乐，压实至 **`-14.0 LUFS / LRA ~1.5 LU`**。
4. **先出 4 秒 10 关键帧预览图过审，再跑完整 30fps 渲染**：
   - 跑 `python scripts/render_3d_video.py project_manifest.json --preview`，4 秒内拼出 `build/qa_stage_preview.jpg`，用 `read_file` 核对：正面朝向正确、半透 X 光看清内部韧带、标注引线精准指在对应骨骼上、皮肤无穿模，**100% 过关再跑全片 2000 帧渲染**！
5. **实时 3D→2D 世界坐标投影标注线（绝不漂移）**：
   - 渲染器在每一帧更新 `scene.updateMatrixWorld(true)` **与 `camera.updateMatrixWorld(true)`** 后再把骨骼中心投影到屏幕像素画引线和白色圆角胶囊标签，保证镜头任意旋转缩放都指哪打哪。

---

## 2. 四阶段工业化执行 SOP（含 3 道强制质量门禁）

开工时复制 [`templates/project_manifest.example.json`](templates/project_manifest.example.json) 改写为当前部位的 `project_manifest.json`。

### Stage 1：拉取/检索开源 Z-Anatomy 解剖库 + Blender 无头剥离平滑（`build/anatomy_clean.glb`）
```bash
# 首次运行自动下载 90 MB 全身开源解剖库并缓存（以后复用，零重复下载）
python scripts/fetch_anatomy_library.py

# 检索新部位零件名（例如查手肘 humerus / ulna / radius）
python scripts/fetch_anatomy_library.py --search ulna

# Blender 无头剥离当前 manifest 指定的零件、自动细分平滑并居中归零
python scripts/extract_anatomy_glb.py project_manifest.json
```

### Stage 2：VO-First 快节奏配音、乐高装配音效、时间轴与字幕（`build/`）
```bash
# 默认免费清脆女声（zh-CN-XiaoxiaoNeural +18%，自带逐句 WAV 缓存与 6 次重试）
python scripts/build_vo_and_audio.py project_manifest.json

# 若用外部真人录音 / MiniMax / CosyVoice，把 B01.wav..B14.wav 放入目录直接导入：
python scripts/build_vo_and_audio.py project_manifest.json --vo-dir audio/custom_vo
```
- **门禁 1**：用 `read_file` 试听 `build/qa_vo_preview.mp3`，确认无多音字/断句粘连（如“长骨头，头对头”加逗号防连读）、医学解剖逻辑无误。

### Stage 3：4 秒 10 关键帧 3D 预览门禁（不过关绝不跑全片！）
```bash
# 4 秒快速拉出 10 关键帧拼图（build/qa_stage_preview.jpg）
python scripts/render_3d_video.py project_manifest.json --preview
```
- **门禁 2**：用 `read_file` 放大检查 `build/qa_stage_preview.jpg`，核对所有 Bug 演示、半透 X 光韧带、红白渐变肌肉、标注引线落点和结尾皮肤包覆均 100% 干净。

### Stage 4：1080×1920 30fps 全片纯代码渲染与终检（`output/`）
```bash
# 约 90–120 秒完成 1080x1920 30fps 渲染 + ASS 字幕烧录 + 音画合流 + 20 格质检图
python scripts/render_3d_video.py project_manifest.json -o output/final_1080p.mp4
```
- **门禁 3**：用 `read_file` 审查 `output/final_1080p_qa.jpg`（核对 20 格字幕位置 `y=74%` 不遮挡标注胶囊与骨骼主体）并复核 `ebur128` 响度约 `-14.0 LUFS`，交付成片 `.mp4`（并在画面左下角保留 `Z-Anatomy CC BY-SA 4.0` 开源致谢）。

---

## 3. 脚本与文档速查

- [`scripts/fetch_anatomy_library.py`](scripts/fetch_anatomy_library.py)：一键下载缓存 Z-Anatomy 9 大系统开源 `.glb` 库 + 零件关键词检索器
- [`scripts/extract_anatomy_glb.py`](scripts/extract_anatomy_glb.py)：Blender 无头剥离指定部位零件、细分平滑、居中归零并导出轻量化 `anatomy_clean.glb`
- [`scripts/build_vo_and_audio.py`](scripts/build_vo_and_audio.py)：VO-First 配音、乐高装配卡点音效、轻快科技钢琴 BGM 自动闪避、`-14.0 LUFS` 母带与 ASS 字幕生成
- [`scripts/render_3d_video.py`](scripts/render_3d_video.py)：Playwright + 系统 Chrome/Edge WebGL 渲染器（支持 `--preview` 4 秒十帧验片与 30fps 管道直压 H.264 1080p 成片）
- [`web/stage_template.html`](web/stage_template.html)：通用清单驱动 Three.js 医疗棚光 3D 舞台（天蓝背景、红白渐变肌肉、冰蓝软骨、半透 X 光、动滑轮肌腱与实时 3D→2D 投影标注线）
- [`references/bugfix_script_formula.md`](references/bugfix_script_formula.md)｜[`references/z_anatomy_part_catalog.md`](references/z_anatomy_part_catalog.md)｜[`references/threejs_camera_and_shader_guide.md`](references/threejs_camera_and_shader_guide.md)｜[`references/pitfalls_and_fixes.md`](references/pitfalls_and_fixes.md)
- [`templates/project_manifest.example.json`](templates/project_manifest.example.json)：可直接跑通的《你打造了一个膝盖》完整工程清单
- [`templates/body_part_blueprints.json`](templates/body_part_blueprints.json)：6 套高频人体解剖工程蓝图（膝盖/肩膀/手肘/手掌/脚踝/脊柱）
