# 8 条纯代码 3D 解剖视频实测避坑铁律

全部来自实拍《你打造了一个膝盖》（1080×1920 30fps，102 秒渲染成片）踩过的真坑：

1. **坑 1：直接下载 `Z-Anatomy.zip` 只有 0.21 MB 解压报错**
   - **原因**：原仓库 `Z-Anatomy.zip` 走了 Git LFS 指针。
   - **修法**：`scripts/fetch_anatomy_library.py` 改走 GitHub Releases 真实直链 `MJunJunJun/anatomy-digital-models` (`v1.0/anatomy-digital-models-v1.0-quest.zip`, 90 MB)，10 秒下完自带 9 大系统 `.glb` 和完整 CSV 零件清单！
2. **坑 2：Playwright 提示找不到内置 Chromium 二进制**
   - **修法**：`scripts/render_3d_video.py` 自动优先调用本机已装的 **Chrome (`channel="chrome"`)** 或 **Edge (`channel="msedge"`)**，并开启 `--use-gl=angle --enable-webgl`，零额外下载 200 MB 浏览器且实测稳跑 **20 fps**！
3. **坑 3：Z-Anatomy 导出 glTF 后的正面朝向误判**
   - **修法**：Blender `export_yup=True` 导出的 Z-Anatomy 模型**正面（髌骨/胸前）天然朝向 `+Z`**，无需额外旋转 180°；务必先跑 `--preview` 4 秒拉图核对朝向！
4. **坑 4：3D 标注引线指向空白或偏移到屏幕边缘**
   - **原因**：调用 `vec.project(camera)` 时 `camera.matrixWorld` 还没刷新（用了上一帧的相机矩阵）。
   - **修法**：在投影之前显式调用 `scene.updateMatrixWorld(true); camera.updateMatrixWorld(true);`，引线圆点瞬间锁死在骨骼正中心。
5. **坑 5：片尾外层皮肤包覆时，细分后的肌肉或髌骨穿模露出来**
   - **修法**：把皮肤分组沿 X/Z 轻微外扩 `1.12×`，且当皮肤不透明度超过 `0.65` 后同步平滑淡出内部肌肉和髌骨，片尾 100% 丝滑无穿帮。
6. **坑 6：在 `B02`/`B05` 出 Bug 时叠红色半透明圆球显得很廉价**
   - **修法**：改用骨骼自身材质的柔和暗红自发光脉冲（`emissive: 0xd9362e`）配合红色胶囊警示标签，高级感立升一个档次。
7. **坑 7：`edge-tts` 批量连续调用偶尔吐出 0 字节或损坏音频**
   - **修法**：`scripts/build_vo_and_audio.py` 把 `ffmpeg` 解码校验放进 6 次重试循环里，且每句单独缓存为 `build/vo_cache/B01.wav`，断了重跑只补缺失句，且遇到“长骨头，头对头”这类叠字必须加逗号防连读。
8. **坑 8：PowerShell 策略禁止运行 `npm.ps1`**
   - **修法**：Windows PowerShell 下直接用 `npm.cmd install three@0.170.0` 即可，3 秒装好离线 Three.js。
