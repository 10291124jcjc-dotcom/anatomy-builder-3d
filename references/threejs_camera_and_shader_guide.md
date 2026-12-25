# Three.js 医疗棚光着色器、相机运镜与实时 3D 标注指南

## 1. 复刻 25 万赞级「干净医疗粘土风」的 5 个核心参数

1. **天蓝渐变背景**：`linear-gradient(180deg, #4b96e4 0%, #7cbdf2 52%, #bbe0fb 100%)` + 极轻四角微暗晕影，高对比衬托米白骨骼与深红肌肉，刷到即停。
2. **三点医疗柔光棚 + `RoomEnvironment` PMREM**：
   - `HemisphereLight(0xeef6ff, 0x89b3d9, 0.95)` 负责通透天光反光；
   - `DirectionalLight(0xfff9f0, 1.55)` 暖主光 + 软阴影；
   - `DirectionalLight(0xcbe6ff, 0.72)` 侧补光 + `DirectionalLight(0xffffff, 0.85)` 轮廓背光勾边。
3. **分材质医学配色编码（一眼读懂解剖层次！）**：
   - **骨骼 (`bone`)**：温润米白哑光粘土 `#f1e8d6`（`roughness: 0.48`）
   - **软骨/半月板 (`cartilage`)**：半透明冰蓝 `#7fd2ff`（`transmission: 0.20`, `opacity: 0.92`）
   - **重点内部韧带 (`ligament_accent`)**：暖金高辨识 `#ffd37a`（透视时瞬间抓住眼球）
   - **肌肉 (`muscle`)**：**顶点色垂直渐变着色器** — 肌腹深红 `#c22b32`，靠近骨止点 24% 自动过渡成珠光白肌腱 `#f2ebe0`，瞬间拉出高阶解剖图谱质感！
   - **滑囊 (`bursa`)**：半透明柠檬黄水袋 `#ffe966`（轻微暖黄自发光）
   - **皮肤 (`skin`)**：暖桃陶土 `#e8b999`（片尾轻微外扩 `1.12×` 包覆并渐隐内部肌肉，零穿模）

---

## 2. 像素级 3D→2D 投影标注引线铁律

在 `window.setTime(t)` 里，**必须按以下严格顺序执行**，否则标注圆点会延迟一帧或飘出屏幕：

```js
// 1. 先更新所有骨骼/韧带的位置、旋转、缩放
// 2. 先更新相机 position 与 camera.lookAt(...)
// 3. 强制刷新场景与相机的世界矩阵！
scene.updateMatrixWorld(true);
camera.updateMatrixWorld(true);
// 4. 再对每个零件取实时世界中心并 project(camera) 到 1080x1920 画布画 SVG 引线与白色胶囊标签
const bb = new THREE.Box3().setFromObject(mesh);
const center = bb.getCenter(new THREE.Vector3());
const ndc = center.clone().project(camera);
```
