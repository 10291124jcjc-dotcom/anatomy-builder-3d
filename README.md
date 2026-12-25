# Anatomy Builder 3D · 纯代码 3D 人体工程科普短视频 Skill

> 深度拆解抖音 Vibe Coding 爆款号（78 天涨粉 21.9 万、《你打造了》合集播破 5,387 万、单条《你打造了一个肩膀》25.2 万赞）的底层生产管线，把「开源 Z-Anatomy 真实医学解剖库 + Blender 自动剥离细分 + 工程师修 Bug 剧本 + VO-First 快节奏配音与乐高装配音效 + Three.js 实时 3D 投影标注渲染」封装成 **0 AI 视频算力成本、2 分钟出一条 1080p 竖屏成片** 的 Agent Skill。

### 实测成片效果（《你打造了一个膝盖》，68 秒 1080×1920 纯代码本地渲染，零 AI 视频算力）

| 动态成片预览（完整带声 MP4 见 [`assets/demo_knee.mp4`](assets/demo_knee.mp4)） | 20 格全片抽帧质检图（[`assets/qa_sheet_demo.jpg`](assets/qa_sheet_demo.jpg)） |
| :---: | :---: |
| <img src="assets/preview.gif" width="240" alt="你打造了一个膝盖 纯代码 3D 解剖科普预览" /> | <img src="assets/qa_sheet_demo.jpg" width="380" alt="你打造了一个膝盖 20 格全片质检图" /> |

---

## 为什么不用视频生成模型，而是「纯代码 + 开源解剖库」？

拿 AI 视频模型做人体解剖科普有两个死穴：**关节和骨头会随机融化穿帮**，而且**每次抽卡都在烧钱**。

本 Skill 走的是 100% 确定性的 Vibe Coding 工程路线：

```
选定人体部位（如 膝盖 / 肩膀 / 手肘 / 手掌 / 脚踝 / 脊柱）
   │
   ▼ Stage 1: scripts/fetch_anatomy_library.py + extract_anatomy_glb.py
   ├── 本地缓存一次 90 MB 开源 Z-Anatomy 9 大系统真实医学 3D 模型（CC BY-SA 4.0）
   └── Blender 无头自动剥离该部位零件、细分平滑、居中归零 -> build/anatomy_clean.glb (~1.7 MB)
   │
   ▼ Stage 2: scripts/build_vo_and_audio.py（VO-First Master Clock）
   ├── build/audio_master.wav   快节奏清脆女声解说 + 乐高式咔哒装配音效 + 科技钢琴 BGM (-14 LUFS)
   ├── build/beat_timing.json   精确到毫秒的 14 拍修 Bug 动画时间轴
   └── build/subtitles.ass      9:16 竖屏下三分之一粗白黑描边字幕
   │
   ▼ Stage 3–4: scripts/render_3d_video.py（Three.js + Playwright 30fps）
   ├── --preview                4 秒拉出 10 关键帧预览图（门禁核对构图/朝向/引线）
   └── 全片渲染                 ~100 秒本地直出 1080×1920 30fps H.264/AAC-LC 成片 + 20 格 QA 图
```

---

## 快速安装

直接把仓库链接发给 **Antigravity** 或 **Claude Code** 安装，或手动克隆到工作区 `.agents/skills/`：

```bash
git clone https://github.com/10291124jcjc-dotcom/anatomy-builder-3d.git
pip install edge-tts numpy scipy opencv-python pillow playwright
cd anatomy-builder-3d/web && npm install three@0.170.0
```
确保本机已安装 `ffmpeg`、`ffprobe`、**Blender**（4.x/5.x）和 **Chrome 或 Edge**（Playwright 直接调用系统浏览器，无需额外下载 Chromium）。

---

## 一键跑通命令速查

```bash
# 1. 下载并缓存开源 Z-Anatomy 9 大系统 3D 解剖库（只需运行一次）
python scripts/fetch_anatomy_library.py

# 2. 用 Blender 无头剥离《你打造了一个膝盖》26 个真实零件并细分平滑
python scripts/extract_anatomy_glb.py templates/project_manifest.example.json

# 3. 先生成快节奏配音 + 乐高卡点音效 + 科技钢琴 BGM + 毫秒时间轴 + 字幕
python scripts/build_vo_and_audio.py templates/project_manifest.example.json

# 4. 4 秒快速拉出 10 关键帧 3D 预览图验画（防穿模/防引线偏位）
python scripts/render_3d_video.py templates/project_manifest.example.json --preview

# 5. 一键本地渲染 1080×1920 30fps 完整成片 + 20 格 QA 质检图（零 AI 视频费用）
python scripts/render_3d_video.py templates/project_manifest.example.json -o output/final_1080p.mp4
```

---

## 内置 6 套高频人体解剖工程蓝图（`templates/body_part_blueprints.json`）

| 编号 | 部位 | 核心原型开场 | 核心修 Bug 爽点 |
|---|---|---|---|
| `BP_01` | 《你打造了一个膝盖》 | 两根长骨头对头顶在一起 | 冰蓝半月板垫片 → X 光透视交叉韧带 → 髌骨动滑轮效率 +30% |
| `BP_02` | 《你打造了一个肩膀》 | 把一个球装进一个窝里 | 削成浅碟 → 盂唇软边 → 滑动肩胛骨 2:1 节律 → 唯一骨连接锁骨 |
| `BP_03` | 《你打造了一个手肘》 | 门合页一样的单轴铰链 | 只能上下不能翻转 → 桡骨旋转轴 → 尺神经暴露（麻筋真相） |
| `BP_04` | 《你打造了一只手》 | 五根细木棍加一块掌板 | 手指里一块肌肉都没有 → 前臂远程钢索拉线（屈肌腱滑车） |
| `BP_05` | 《你打造了一个脚踝》 | 倒扣的榫卯门框卡住距骨 | 走路容易崴脚 → 外侧三条韧带薄弱真相 → 跟腱超级弹射弹簧 |
| `BP_06` | 《你打造了一根脊柱》 | 24 块积木垂直叠罗汉 | 弯腰就压爆 → S 形减震曲线 → 椎间盘果冻垫片（突出原理） |

---

## 开源致谢 & License

- 本仓库代码与脚本采用 **MIT License** 开源。
- 运行 `fetch_anatomy_library.py` 下载的 3D 解剖模型源自开源项目 **Z-Anatomy**（基于 **BodyParts3D**），遵循 **CC BY-SA 4.0** 协议；发布衍生视频时请在画面角落或简介保留开源致谢。
