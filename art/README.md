# 美术源文件 / Artwork source files

| 载具 / Vehicle | Blockbench 工程 / Project |
| --- | --- |
| Borsuk V7 | [borsuk.bbmodel](borsuk/borsuk.bbmodel) |
| 米-35M V8 / Mi-35M V8 | [Mi-35M-Hybrid.bbmodel](mi_35m/Mi-35M-Hybrid.bbmodel) |
| 库尔干人-25 V9 / Kurganets-25 V9 | [kurganets25.bbmodel](kurganets_25/kurganets25.bbmodel) |
| 100 式 R4 / Type 100 R4 | [ABD100_R4.bbmodel](abd_100/ABD100_R4.bbmodel) |

## 当前游戏模型 / Current in-game models

实际发布的几何以 [运行时模型目录](../src/main/resources/assets/xvp/models/bedrock/vehicle) 为准。贴图位于 [运行时贴图目录](../src/main/resources/assets/xvp/textures/bedrock/vehicle)。使用 Git 历史追踪每辆车的修改。上表保留首次导入的美术原件，包含配套贴图和动画。旧工程直接导出会覆盖后续的比例、镜像、活动骨骼和挂载调整。

The linked runtime geometry and textures are the source of truth for each build. Use Git history to follow changes per vehicle. The original projects above include their initial textures and animations. Re-exporting them directly would overwrite later scaling, mirroring, rigging and store changes.

| 载具 / Vehicle | 固定部件 / Fixed geometry | 随弹量变化 / Visible stores |
| --- | --- | --- |
| Borsuk | `side_pod` 一体双孔箱、隔板和口缘 / twin-cell box, divider and rims | `move_round0` 下弹、`move_round1` 上弹 / lower and upper missiles |
| Mi-35M | `stores_L`、`stores_R` 中央十字架 / central cruciform carriers | `move_round0`–`7` 弹体 / missiles |
| Kurganets-25 | `rack_L`、`rack_R` 支架 / supports | `move_round0`–`3` 筒弹 / missiles with canisters |
| ABD100 | 六联发射筒、左右升降平台 / six tubes and two lifts | `move_round0`–`5` 巡飞弹、`move_drone_L/R` 无人机 / rounds and drones |

检查挂载改动时，从同一角度对比满载、半载和空载，确认固定件在各状态下连续。若使用新的 Blockbench 工程修改模型，请随对应运行时资源一起提交。

Compare full, partial and empty loads from the same angle. Fixed components should remain connected throughout. When editing in a new Blockbench project, commit it alongside the corresponding runtime assets.

XVP 原创美术采用 [CC BY-NC 4.0](../ART-LICENSE.md)。非商业分享或改编请注明 Xerlo、项目来源、许可和所做修改。

Original XVP artwork is licensed under [CC BY-NC 4.0](../ART-LICENSE.md). For noncommercial sharing and adaptations, credit Xerlo, link the project and license, and indicate changes.

## 挂载实机对照 / In-game stores

| 余量 / Load | Borsuk | Mi-35M |
| --- | --- | --- |
| 满载 / Full | ![2](../docs/images/full-b.png) | ![8](../docs/images/full-m.png) |
| 半载 / Half | ![1](../docs/images/half-b.png) | ![4](../docs/images/half-m.png) |
| 空载 / Empty | ![0](../docs/images/empty-b.png) | ![0](../docs/images/rails.png) |

## RAH-66 · 本地测试 / Local test

[生成脚本](../tools/build_comanche.py) 包含手工定义的机身截面、座舱、旋翼、起落架、挂载和 512 × 512 图集。高模和实拍仅用于对照。修改脚本后从项目目录运行 `python tools/build_comanche.py`，再执行 `python tools/check_assets.py`。生成环境需要 NumPy 和 Pillow 10.1 或更新版本。提交时同步更新脚本、几何与贴图。

The generator defines the mesh and atlas from scratch. No GLB, OBJ or external textures are read. Regenerate with NumPy and Pillow 10.1 or newer, then run the asset checker. Commit the generator and both runtime files together.

- Fixed short wings and rocket pods carry `move_air0..3` and `move_rocket0..37`.
- `move_bay±1` panels carry `move_rail±1` as rigid children. Model closed, rotate each panel 90° to obtain launch coordinates. Alternating `move_at0..5` children follow their rails. Keep each index aligned with ShootPos.
- `move_frontdoor` and `move_backdoor` follow station servicing. The canopy has outward-only faces with pixel highlights and transparent interiors. First-person views also hide the panes.

### 混合模型 / Hybrid geometry

- 以收起位置绘制弹舱门和三联架，发射坐标取展开后的弹体轴线。轮舱有独立外盖和折叠底盖。尾桨由倾斜的 `move_empennage` 带动，沿局部轴旋转。
- `move_cradle±1` 是机炮收纳盖板。收起时开盖、回正、转向机尾、整座升入机腹，最后合盖。保留 `turret → barrel` 层级，升降位移叠加在绑定高度上。
- The tail fan rotates inside the canted tail assembly. The gun turns aft and retracts into the open belly cavity before both shutters close. All stores, wheels and the cannon remain physically modelled during retraction.
