# 美术源文件 / Artwork source files

| 载具 / Vehicle | Blockbench 工程 / Project |
| --- | --- |
| Borsuk V7 | [borsuk.bbmodel](borsuk/borsuk.bbmodel) |
| 米-35M V8 / Mi-35M V8 | [Mi-35M-Hybrid.bbmodel](mi_35m/Mi-35M-Hybrid.bbmodel) |
| 库尔干人-25 V11 / Kurganets-25 V11 | [kurganets25.bbmodel](kurganets_25/kurganets25.bbmodel) |
| ZBD100 R4 | [ZBD100_R4.bbmodel](zbd_100/ZBD100_R4.bbmodel) |

## 当前游戏模型 / Current in-game models

实际发布的几何以 [运行时模型目录](../src/main/resources/assets/xvp/models/bedrock/vehicle) 为准。贴图位于 [运行时贴图目录](../src/main/resources/assets/xvp/textures/bedrock/vehicle)。上表为可编辑工程；旧版本见 Git 历史。除 ZBD100使用专用生成脚本外，重新导出时须单独保留运行时的比例、镜像、活动骨骼与挂载调整。

The linked runtime geometry and textures are the source of truth for each build. Use Git history for earlier artwork. Use the ZBD100 converter for that vehicle. For the other projects, preserve in-game scaling, mirroring, rigging and store changes when exporting.

## 0.6.1

下图为同一测试世界、相近角度的 1920 × 1080 原始截图。库尔干人左列为本轮开始前的 V10，其余为 0.6.0。/ Similar in-game views, 1920 × 1080. The Kurganets baseline is V10; the other baselines are 0.6.0.

| 部位 / View | 优化前 / Before | 0.6.1 |
| --- | --- | --- |
| 库尔干人 / Kurganets | ![Before](../docs/images/0.6.1/before-0-0.png) | ![After](../docs/images/0.6.1/rc-0-0.png) |
| 侧甲与轮组 / Armor and wheels | ![Before](../docs/images/0.6.1/before-0-1.png) | ![After](../docs/images/0.6.1/rc-0-1.png) |
| 斜面与格栅 / Sloped deck | ![Before](../docs/images/0.6.1/before-0-2.png) | ![After](../docs/images/0.6.1/rc-0-2.png) |
| 獾式 / Borsuk | ![Before](../docs/images/0.6.1/before-1-1.png) | ![After](../docs/images/0.6.1/rc-1-1.png) |
| ZBD100 | ![Before](../docs/images/0.6.1/before-2-1.png) | ![After](../docs/images/0.6.1/rc-2-1.png) |
| 米-35M / Mi-35M | ![Before](../docs/images/0.6.1/before-3-0.png) | ![After](../docs/images/0.6.1/rc-3-0.png) |

轮组以八边形分色网格取代交叠方块。静态履带只作 Blockbench 预览，游戏使用独立的 `trackMov` 骨骼。ZBD100用 `python tools/build_zbd100.py` 重新生成；左右履带的色块必须从 `track_L/R` 组内选择，而非全局同名零件。库尔干人 V11 已包含 V10 的试验优化，不要重跑旧版转换来生成 V11。

Road wheels now use colored octagonal meshes. Static tracks are Blockbench previews only. The game uses separate `trackMov` links. Rebuild ZBD100 with `python tools/build_zbd100.py`; belt and cleat UVs come from the track groups. The V10 trial converter is not the source for Kurganets V11.

## 网格与挂载 / Topology and stores

`tools/optimize_kurganets_topology.py` 只合并相邻共面、且纯色贴图区域或 UV 连续性一致的面。无参数运行会预览统计；传入 `--apply` 才会同步更新 Blockbench 源文件和运行时模型。无法安全配对的三角面与活动骨骼保持原样。

`tools/optimize_kurganets_topology.py` only merges adjacent coplanar faces when their flat palette color or UV continuity is preserved. Run it without arguments to preview counts, or pass `--apply` to update both Blockbench and runtime files. Unmatched triangles and animated bones are left intact.

| 载具 / Vehicle | 固定部件 / Fixed geometry | 随弹量变化 / Visible stores |
| --- | --- | --- |
| Borsuk | `side_pod` 一体双孔箱、隔板和口缘 / twin-cell box, divider and rims | `move_round0` 下弹、`move_round1` 上弹 / lower and upper missiles |
| Mi-35M | `stores_L`、`stores_R` 中央十字架 / central cruciform carriers | `move_round0`–`7` 弹体 / missiles |
| Kurganets-25 | `rack_L`、`rack_R` 支架 / supports | `move_round0`–`3` 筒弹 / missiles with canisters |
| ZBD100 | 六联发射筒、左右升降平台 / six tubes and two lifts | `move_round0`–`5` 巡飞弹、`move_drone_L/R` 无人机 / rounds and drones |

检查挂载改动时，从同一角度对比满载、半载和空载，确认固定件在各状态下连续。若使用新的 Blockbench 工程修改模型，请随对应运行时资源一起提交。

Compare full, partial and empty loads from the same angle. Fixed components should remain connected throughout. When editing in a new Blockbench project, commit it alongside the corresponding runtime assets.

XVP 原创美术采用 [CC BY-NC 4.0](../ART-LICENSE.md)。非商业分享或改编请注明 Oklahippo、项目来源、许可和所做修改。

Original XVP artwork is licensed under [CC BY-NC 4.0](../ART-LICENSE.md). For noncommercial sharing and adaptations, credit Oklahippo, link the project and license, and indicate changes.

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
