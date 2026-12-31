# 美术源文件 / Artwork source files

| 载具 / Vehicle | Blockbench 工程 / Project |
| --- | --- |
| M1E3 MetLife V4 | [M1E3_MetLife_v4_LOD0.bbmodel](m1e3/M1E3_MetLife_v4_LOD0.bbmodel) |
| M1E3 MetLife V3 | [M1E3_MetLife_v3_LOD0.bbmodel](m1e3/M1E3_MetLife_v3_LOD0.bbmodel) |
| F-35B V5 | [F-35B.bbmodel](f_35b/F-35B.bbmodel) |
| LY-1 V7 | [LY-1_v7.bbmodel](ly_1/LY-1_v7.bbmodel) |
| 787 工程 / Object 787 V4 | [Object_787_v4.bbmodel](object_787/Object_787_v4.bbmodel) |
| MV-22 Detail | [MV-22_Detail.bbmodel](v_22/MV-22_Detail.bbmodel) |
| Osprey Hawk | [Osprey_Hawk.bbmodel](v_22/Osprey_Hawk.bbmodel) |
| MV-75A v06 | [MV75A_v06.bbmodel](mv_75a/MV75A_v06.bbmodel) |
| KF51 Panther V4 | [KF51_Panther_v4.bbmodel](kf51/KF51_Panther_v4.bbmodel) |
| Borsuk V7 | [borsuk.bbmodel](borsuk/borsuk.bbmodel) |
| 米-35M V8 / Mi-35M V8 | [Mi-35M-Hybrid.bbmodel](mi_35m/Mi-35M-Hybrid.bbmodel) |
| 库尔干人-25 V11 / Kurganets-25 V11 | [kurganets25.bbmodel](kurganets_25/kurganets25.bbmodel) |
| RAH-66 Comanche | [RAH-66_Comanche.bbmodel](rah_66/RAH-66_Comanche.bbmodel) |
| ZBD100 R4 | [ZBD100_R4.bbmodel](zbd_100/ZBD100_R4.bbmodel) |

## 当前游戏模型 / Current in-game models

M1E3 使用 [build_m1e3.py](../tools/build_m1e3.py) 从 V4 工程生成三人乘员舱、外部模型、四档远景、履带路径和动画。V3 留作历史参考。

Run [build_m1e3.py](../tools/build_m1e3.py) to export the V4 M1E3 with its three crew stations, four distance models, track path and animations. V3 is archived for reference.

F-35B 的斜铰链、进气口和机炮吊舱由 [f35_airframe.py](../tools/f35_airframe.py) 生成。LY-1 的双操作位、设备柜、单面车窗和固定踏步由 [ly1_cabin.py](../tools/ly1_cabin.py) 处理。两者都通过 `build_f35_ly.py` 调用，原始工程保留不变。

The shared exporter calls [f35_airframe.py](../tools/f35_airframe.py) for the F-35B hinges, inlets and gun pod. It calls [ly1_cabin.py](../tools/ly1_cabin.py) for the LY-1 operator stations, equipment racks, single-sided windows and recessed step. The source models stay unchanged.

游戏使用[运行时模型](../src/main/resources/assets/xvp/models/bedrock/vehicle)和[贴图](../src/main/resources/assets/xvp/textures/bedrock/vehicle)。上表列出可编辑的工程。重新导出时请保留游戏内的比例、镜像、活动骨骼和挂载调整。F-35B 和 LY-1 使用 [build_f35_ly.py](../tools/build_f35_ly.py) 生成模型、贴图、动画和四档远景模型，野兽挂载也由该脚本生成。787 工程使用 [build_object787.py](../tools/build_object787.py)。

The table links to editable projects. Preserve the in-game scale, orientation, rigging and stores when exporting. Run [build_f35_ly.py](../tools/build_f35_ly.py) for F-35B and LY-1 geometry, textures, animations and four distance models. This script also generates the Beast Mode stores. Use [build_object787.py](../tools/build_object787.py) for Object 787. Earlier art is available in Git history.

## 0.6.2-preview

米-35M 的座舱与舷窗，以及獾式尾门的玻璃，使用透明底和像素高光。导出时保留玻璃层的独立 UV 与 `move_pane_*` 骨骼。米-35M 的双进气罩使用连续环形网格。ZBD100 两侧共用一块 256 × 256 的透明底八一军徽。

The Mi-35M windows and the Borsuk ramp window use pixel highlights on a clear background. Preserve their UVs and separate `move_pane_*` bones on export. The Mi-35M intake fairings use connected rings. Both ZBD100 side panels share a 256 × 256 insignia with transparent margins.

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

## RAH-66 · Forge 1.20.1

使用 JDK 17 和 NumPy，在项目根目录执行 `python tools/build_comanche.py`。脚本读取 [Blockbench 工程](rah_66/RAH-66_Comanche.bbmodel)，把机身与舱盖两张 512 × 512 贴图拼成一张 1024 × 512 的运行时图集，导出骨骼、关键帧与挂点。执行 `python tools/check_assets.py` 复核。机炮的层级为 `move_gun_lift → turret → barrel`，保留原始旋转中心。

Run `python tools/build_comanche.py` with NumPy and JDK 17, then `python tools/check_assets.py`. The converter packs the two textures into one atlas and exports geometry, keyframes and launch positions. Keep each missile and rocket in its original group. The moving rack stays attached to the bay door when a missile is fired.

## 重导检查 / Re-export checks

运输鱼鹰以 `v_22/MV-22_Detail.bbmodel` 为源，先重导运输版再重导武装版。烘焙后由 `fit_transport` 清除舱内重叠条、整理门玻璃顺序、保留手修法线方向并压紧 UV 表。左主轮舱后缘的 7 个面在 `optimize_public.py` 中保留。调整舱框尺寸后需要复核这些部件。

ZBD100 的图集占用只读取当前 LOD0 和弹体。MV-75A 不继承运输鱼鹰的机腹武器站。手工 LOD 的部件分组和截面继续在 `tools/vehicle_lods.py` 维护。

在工程根目录用美术导出环境运行 `python tools/check_reexport.py --sbw <SBW-0.8.9.2-1.20-source.zip>`。脚本只操作临时副本，重复生成两次，并将每次生成的基线和运行资源与工程逐文件比较。省略 `--sbw` 时 MV-75A 从已有基线重烘。

Export the transport before the armed Osprey. Keep the fitted cabin, door glass order and left gear well edges when changing the source. The re-export check runs twice in a temporary project and compares both passes with the checked-in assets. Supply the Forge SBW source ZIP to rebuild the MV-75A from its Blockbench file.
