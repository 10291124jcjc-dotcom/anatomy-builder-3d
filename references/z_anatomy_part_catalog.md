# Z-Anatomy 开源全身 3D 解剖零件速查手册

运行 `python scripts/fetch_anatomy_library.py` 后，本地缓存目录包含完整的 **9 大人体系统 `.glb` 与对应 `*_manifest.csv`**：

| 文件名 | 系统内容 | 典型用途 |
|---|---|---|
| `01_skeletal.glb` | 全身骨骼（`.r` 右侧 / `.l` 左侧） | 股骨、胫骨、肱骨、肩胛骨、锁骨、椎骨、指骨 |
| `03_joints.glb` | 关节软骨、半月板、韧带、关节囊 | 半月板、前后交叉韧带、副韧带、盂唇、椎间盘 |
| `04_muscles.glb` | 全身骨骼肌与滑囊（Bursa） | 股四头肌、三角肌、肩袖肌群、肱二/三头肌、滑囊 |
| `05_cardiovascular.glb` | 心脏与动静脉血管 | 心脏、冠状动脉、主血管 |
| `07_nervous_sense.glb` | 大脑、脊髓、外周神经、感官 | 尺神经（麻筋）、坐骨神经、眼球 |
| `08_visceral.glb` | 内脏器官 | 胃、肺、肝、肾、膀胱 |
| `09_regions.glb` | 体表分区皮肤网格 | 片尾无缝皮肤包覆收尾 |

---

## 快速查任意部位的精确零件名

```bash
# 搜索右膝相关零件
python scripts/fetch_anatomy_library.py --search meniscus
python scripts/fetch_anatomy_library.py --search cruciate

# 搜索右肩相关零件
python scripts/fetch_anatomy_library.py --search scapula
python scripts/fetch_anatomy_library.py --search deltoid

# 搜索右手肘与尺神经（“麻筋”）
python scripts/fetch_anatomy_library.py --search ulnar
```

## 已实测验证的右膝零件清单（`templates/project_manifest.example.json`）

- **骨骼 (`01_skeletal.glb`)**：`Femur.r`, `Tibia.r`, `Fibula.r`, `Patella.r`
- **软骨与韧带 (`03_joints.glb`)**：`Medial meniscus.r`, `Lateral meniscus.r`, `Anterior cruciate ligament.r`, `Posterior cruciate ligament.r`, `Superficial part of tibial collateral ligament.r`, `Deep part of tibial collateral ligament.r`, `Fibular collateral ligament.r`, `Transverse ligament of knee.r`
- **肌肉与滑囊 (`04_muscles.glb`)**：`Rectus femoris muscle.r`, `Vastus lateralis muscle.r`, `Vastus medialis muscle.r`, `Vastus intermedius muscle.r`, `Suprapatellar bursa.r`, `Subcutaneous prepatellar bursa.r`, `Deep infrapatellar bursa.r`
- **体表皮肤 (`09_regions.glb`)**：`Anterior region of knee.r`, `Posterior region of knee.r`, `Anterior region of thigh.r`, `Posterior region of thigh.r`, `Anterior region of leg.r`, `Posterior region of leg.r`
