# XVP 开发交接 / Developer notes

## 从哪里开始

先看 [版本记录](../CHANGELOG.md) 与 [贡献指南](../CONTRIBUTING.md)。检查 `git status -sb`、`git branch -avv` 和 `git log -5 --oneline`。当前维护线为 `mc/1.21.1-neoforge`，发布基线为 `main`，历史版本入口为 `release/mc<version>-<loader>/<xvp-version>`。维护补丁时从对应快照另建工作分支。版本比较可用 `git diff release/mc1.21.1-neoforge/0.4.2 release/mc1.21.1-neoforge/0.5.0 -- src`。早期归档是独立快照，使用两端直接比较。

当前构建组合为 Java 21、Minecraft 1.21.1、NeoForge 21.1.228、Superb Warfare 0.8.9.2。版本与依赖范围在 `gradle.properties` 和 `src/main/resources/META-INF/neoforge.mods.toml`。本地编译需在 `libs/` 放置 `superbwarfare-0.8.9.2.jar` 和从其内提取的 `sbm.jar`、`mae.jar`。若升级 SBW，同时检查构建脚本、元数据、渲染回调、武器数据、充电站范围和 README。Forge 1.20.1 在独立分支 `mc/1.20.1-forge` 维护。

## 文件地图

| 路径 | 职责 |
| --- | --- |
| `src/main/java/tech/xvp/XvpMod.java` | 实体注册、尺寸、创造栏载具箱 |
| `src/main/java/tech/xvp/XvpVehicle.java` | 服务端整备判定、同步字段、开门进度、米-35M 放大镜头 |
| `src/main/java/tech/xvp/Client.java` | 客户端渲染、履带路径、舱门、旋翼、玻璃和挂载 |
| `src/main/resources/data/xvp/sbw/vehicles/` | 座位、武器、弹药、相机、碰撞与动力 |
| `src/main/resources/data/xvp/recipe/` | SBW 装配台配方 |
| `src/main/resources/assets/xvp/` | lang、sbw/vehicles 客户端定义、models/bedrock/vehicle 模型、textures/bedrock/vehicle 贴图 |
| `tools/check_assets.py` | 用 Python 标准库检查源资源或发布 JAR |
| `docs/images/` | README 实机截图 |

仓库中的运行时模型是可直接构建的 Bedrock 几何。原始 Blockbench 工程、贴图和动画见 [art](../art/README.md)。该目录记录了尚未回写到工程的游戏内适配。重新导出模型时保留现有骨骼名、层级、枢轴和多边形网格，逐车比较，避免覆盖游戏内适配。

## 容易回归的行为

1. **命名空间**。从 0.5.0 起为 `xvp`。Java 注册名、服务端定义、客户端定义、模型、贴图、配方产物和两份语言文件须一致。改 ID 会影响存档。
2. **坐标与乘员**。16 个模型单位对应一格。当前 Bedrock 枢轴换算为 SBW 坐标时使用 `(x, y, -z) / 16`。原始 Blockbench 文件还涉及横轴转换。座椅定位从坐垫高度扣除人物坐姿偏移，相机独立定位。所有座位保持 `HidePassenger=false` 和 `BanHand=true`。步战车首座保持 `CanRotateHead=true`，避免锁定横向瞄准。
3. **骨骼**。SBW 会在烘焙时合并静态节点。自定义活动件保留 `move_` 前缀。库尔干人内饰 `cabin` 挂在 `base` 下参与后坐。尾门随跳板，后甲板舱盖固定。米-35M 基座只跟随水平旋转，炮管独立俯仰。
4. **挂载**。`BoundUpWithAmmoAmount` 令下一发序号等于余弹减一。`move_roundN` 对应发射位置数组第 N 项。米-35M 两席共用 `DriverMissile`，下排先消耗，火箭弹使用 `move_rocketN`。库尔干人的筒体跟弹体消失，獾式保留整只双孔方箱，米-35M 保留位于每组四弹中心的十字架。骨骼归属见 [美术说明](../art/README.md)。
5. **舱门**。服务端每 5 tick 查询已加载区块内的充电站，用 SBW 的范围与车体包围盒判交。满电仍能整备。连续两次未命中后关闭，移动或损毁立即开始关闭。仅同步目标布尔值，客户端在 30 tick 内完成开合并可中途反向。
6. **视角与准星**。步战车两种倍率共用炮长镜位置，动态准星沿射击方向，不补偿重力。米-35M 武器官普通视角在前舱，放大跟随机炮。第一人称隐藏玻璃层并保留窗框。
7. **履带**。三辆履带车每侧 40 节，`trackMovL0..39` 和 `trackMovR0..39` 直接挂在 `root`，不再生成 `trackRot`。每节以同侧相同枢轴为中心，带板长 6 模型单位。SBW 以 100 为周期、每节间隔 2.5，按左右相位分别采样相对枢轴的 Y/Z 路径。`Client.Tracks.alignLinks` 取相邻采样点的中点、倾角和弦长，沿局部 Z 缩放并留 0.62 单位搭接。更换几何时同步更新路径、生成器和校验器。
8. **ZBD100对地锁定**。两个武器均为实体锁定，`MaxTargetHeight=2` 使用 SBW 的离地判定，禁用雷达引导。高度本身不能排除停机坪上的飞机，也不能撤销已有锁定。`Client.filterGroundLocks` 在 SBW 扫描后过滤 HUD、候选与正在锁定的实体；`Zbd100.guidedTarget` 复核根载具类型、引擎和离地范围，服务端在扣弹前同样检查。不要将此限制扩展到獾式。

9. **ZBD100 注册名**。新实体、装配配方和指令使用 `xvp:zbd_100`。`XvpMod` 为 0.6.0 的 `xvp:abd_100` 注册别名。动作表位于 `assets/xvp/poses/zbd_100.json`，由 `ZbdAnimation` 读取。
10. **米-35M 玻璃**。座舱四片网格和八块舷窗共用独立半透明色块。保留 `move_pane_hull` 及两侧舱门的 `move_pane_door_upper_*` 子骨骼，第一人称下随座舱玻璃一起隐藏。

## 复测与发布

```sh
python tools/check_assets.py
./gradlew clean build
python tools/check_assets.py build/libs/XVP-0.7.2-mc1.21.1-NeoForge-sbw0.8.9.2.jar
./gradlew runClient
```

Windows 使用 `gradlew.bat`，按实际版本更换 JAR 文件名。首次运行需要准备 Gradle 缓存。静态检查不覆盖游戏行为。使用独立测试世界，按 README 命令生成载具，补充能源弹药。

- 分别检查 11、9、10、6 席，车内换座、第三人称、快捷栏和瞄准视角。
- 正反向行驶、原地转向、水平转炮、俯仰与后坐。直升机检查起飞、旋翼、挂载和双座换人射击。
- 普通与创造充电站各测一次，观察中途移动、重新停车、满电和空架重装。
- 检查日志中的资源错误，保存并重新进入世界。多人同步变更另测独立服务端与两个客户端。
- 从 0.7.1 起，每个 XVP 版本只创建一个 GitHub Release（`vX.Y.Z`）。单独新增一台载具默认只递增末位版本号，两个平台共用版本号。
- 分别构建并校验 1.20.1 Forge 和 1.21.1 NeoForge；检查 `git diff --check`、版本号和许可。保留各自的 `release/mc<version>-<loader>/X.Y.Z` 快照，发布说明列出两个提交及各自的测试范围。
- 同一草稿上传两个 JAR 和两个对应源码 ZIP。源码用 `git archive` 从各自快照导出，不以 GitHub 自动生成的单标签源码代替。附件名标明 XVP、MC、加载器和 SBW 版本；核对四个附件的 SHA-256 后统一公开，两个分支链接到同一 Release。

## 0.7.0 · NeoForge

JDK 21、NeoForge 21.1.228、SBW 0.8.9.2：离线干净构建、源资源和 JAR 校验通过。与 Forge 0.7.0 对照 42 个资源文件，配方使用 recipe 和 #c 标签。未进行游戏内或多人测试。

## 0.6.1 验证记录

与 `v0.6.0` 的运行时几何对比。方块按实际 UV 面计数，网格按 poly 计数；重复末顶点的三角面只计一个有效三角形。包含全部可见状态的几何，不是每帧提交量或 FPS 测量。[实机对照](../art/README.md#061)

| 载具 | 面片 | 三角形等价 | 履带骨骼 |
| --- | ---: | ---: | ---: |
| 库尔干人-25 | 23,890 → 8,988 | 43,012 → 17,680 | 400 → 80 |
| 獾式 | 14,667 → 7,967 | 29,078 → 15,678 | 400 → 80 |
| ZBD100 | 13,801 → 10,361 | 27,360 → 20,480 | 400 → 80 |
| 米-35M | 8,027 → 6,889 | 15,837 → 13,561 | — |

- 使用 JDK 21、NeoForge 21.1.228、SBW 0.8.9.2 离线构建并验证源资源和 JAR。隔离测试客户端使用相同的 Java 源码和游戏资源，测试入口不进入发行包。
- 集成服务端：四辆车生成、充电站整备、内外视角；三辆履带车依次前进、倒车、转向。检查左右各 40 个移动骨骼，36 次采样的履带相邻端点误差（扣除搭接）不超过 0.00008 模型单位。
- ZBD100 2 号位：保持 X，米-35M 未形成锁定。对升空的米-35M 直接请求两种武器发射，另对落地米-35M 请求无人机发射，均未生成弹体，弹量保持 2/6。对地面库尔干人分别锁定，通过 SBW 客户端发包生成无人机和巡飞弹，弹量变为 1/5。
- 独立命中复测：距靶车 41 格，3 号位无人机和 4 号位巡飞弹分别锁定满血库尔干人。两个弹体的目标 UUID 均匹配，各自使靶车从 365 生命值转为残骸。切换至 5 号位，余弹仍为 1/5。
- 在隔离世界用旧实体 ID 构造 NBT，`EntityType.create` 返回 `xvp:zbd_100`。另用 1920 × 1080 客户端检查格栅、侧甲、车底、观察窗、两侧八一标识及米-35M 机尾。无人机装填从 0 到 109 tick 录制完整。
- 未复测四席同时发射、独立服务器多人联机、生存装配或多车帧率。科曼奇未改动。

## 0.5.0 验证记录

干净构建、源文件及 JAR 校验通过。在隔离的 NeoForge 客户端与集成服务端中，三辆车均以新 ID 生成且各加载一个模型。检查了换座、乘员显示、开门、两辆步战车准星方向、米-35M 共享弹仓以及存档退出。本次未覆盖独立服务器多人联机、全流程生存装配或旧世界迁移。旧版曾在重复使用的测试世界退出时卡在区块卸载，新世界未复现。

## RAH-66 · 0.6.2-preview.2（本地）

- 源文件和导出步骤见 [美术说明](../art/README.md)。修改关键帧长度后同步检查 Comanche 的行程常量和 ComancheAnimation 的机炮瞄准过渡。
- 仅客户端读取 MOTION_BLOCKING 高度图。离地 ≤ 8 格放轮，≥ 12 格收轮，中间保持原方向。起落架不改变碰撞、飞行或射击判定。靠近充电站时座舱随通用开门进度展开。
- 任一席有人时内置弹舱展开，武器官在座时机炮展开。服务端分别同步 32 和 48 tick 的行程，完全展开后才允许对应武器射击。换座期间可中途反向。
- 索引 0 为驾驶员的九头蛇或武器官的 XM301，索引 1 和 2 共用地狱火和毒刺。两种导弹均需锁定。毒刺最低目标离地高度设为 3 格。
- 集成客户端实测空机、单席、换座、离座、充电开舱、两席舱内与右键机鼻视角。测试副本固定离地 16 格后回到地面，起落架进度 48 → 0 → 48。通过客户端依次锁定库尔干人和悬空米-35M，两席各射击一次，导弹余量 6 → 5 → 4 和 2 → 1 → 0。另用服务端调用检查机炮和火箭弹发射。未验证双人同时操作、手飞全流程或生存合成。

## ZBD100 与獾式长钉 · 0.6.0-dev（历史记录，履带和锁定以 0.6.1 为准）

- 以 `art/zbd_100/ZBD100_R4.bbmodel` 为源，安装 NumPy 后执行 `python tools/build_zbd100.py`。同步提交车体、贴图、动画表、两种飞行模型和无人机旋翼循环。后者不可省略，SBW 的无人机客户端会读取 idle 动画。履带每侧 100 节；`base → turret → barrel` 由 SBW 驱动，`ZbdAnimation` 采样其余动作。
- 座号从 1 起，内部索引从 0 起。1 号驾驶兼火控，40 mm AP 单发伤害 116，240 RPM；7.62 mm 同轴 9.5。2–5 号共用 `SwarmDrone` 和 `Missile`，普通视角在座位上，瞄准视点为车体相对坐标 [0, 3.68, -0.84]。6 号无武器。座位 Sensitivity 必须为三个分量。
- 服务端同步一个垂发盖进度（28 tick）及左右无人机平台进度（各 109 tick）。有乘员选中巡飞弹才开盖，开足才放行；无人机按右、左顺序消耗，展开后才放行。弹量减一即对应的发射位置与可见骨骼编号。充电站控制乘员舱盖和尾坡，不控制垂发盖。
- 两车均使用 SBW 实体锁定，服务端复核目标实体、距离和残骸状态；獾式与 ZBD100的锁定导弹允许地面和空中载具。巡飞弹沿用 AGM-65 的寻的逻辑，先竖直出筒；重型无人机采用相同寻的逻辑并增加载具直击伤害。獾式保留双联箱和中型对地导弹耗材，使用 SBW 的 javelin_missile 飞行逻辑。
- 隔离客户端与集成服务端验证：六席依次换座、充电开门、车内和车顶视角、按 X 锁定、关盖/无锁目标拒发。调用 SBW 客户端开火方法发包，确认两种枪炮生成对应弹体。41 格静止目标测试中，巡飞弹先垂直升高 9 格再转向，巡飞弹、无人机、长钉均有命中记录；将米-35M 提升到 Y=101 后，獾式和 ZBD100仍能锁定并生成导弹。巡飞弹速度 1.35 格/tick、伤害 1200；无人机速度 0.65 格/tick、伤害 1300。两机连续发射后，库存中两件 superbwarfare:swarm_drone 被消耗，平台重新升起并在 109 tick 时恢复可发射。未覆盖四人同时操作、独立服务端联机或完整生存装配。

## 0.7.1 · NeoForge 21.1.228

使用 Java 21 和 SBW 0.8.9.2。飞行模式、登机和瞄准通过 RegisterPayloadHandlersEvent 注册，物品配方使用 recipe 目录和 c 标签。客户端启动到主菜单，确认两款鱼鹰实体注册及九个 Mixin 全部加载。未覆盖入世飞行、多人同步或完整生存装配。

## English quick start

Use the platform branch in [CONTRIBUTING](../CONTRIBUTING.md). Check [the changelog](../CHANGELOG.md) before comparing snapshots. Prepare the local JARs described above, run the checks above, then use a disposable world. Registration lives in XvpMod, server state in XvpVehicle, and rendering in Client. Keep vehicle names consistent across both SBW definitions, recipes, translations and geometry. Dynamic model parts need the `move_` prefix. Check magazine indices against launch positions, both camera modes and station transitions. Record the exact runtime, tests performed and remaining gaps with each release.

## 0.7.2-dev.11 · Airframe and vehicle corrections

- Run `tools/build_f35_ly.py` for both vehicles and all four reduced LODs. The F-35B shoulder uses shared boundary vertices and blended normals. Keep the angled door hinges, nose strut and belly pod aligned with the exported animations and cannon origin. The original Blockbench files remain unchanged.
- LY-1 uses the SBW PrismTankEntity firing path for both modes. LaserBoundsMixin centers the target search at the emitter. Only the driver can fire. The zoom camera follows the upper lens and Ly1HudMixin suppresses the TV frame only on LY-1. Use SBW truck durability and the reduced laser-unit recipe.
- The two rear stations fit behind the new cabin partitions. The access steps are fixed. ServiceDoors drives the charging animation. The M1E3 observer sight stays still when empty. Regenerate the Object 787 fender infill with `tools/build_object787.py`.
- Integrated client checks on Forge and NeoForge covered LY-1 seat restrictions, damage, energy, zoom, door motion, M1E3 idle optics, both Object 787 fenders and F-35B gear and bay transitions. The final NeoForge pod firing check consumed one round and left aircraft health at 340. Close-up comparison photos used a fixed aircraft pose. Dedicated multiplayer has not been tested.

## 0.7.2-dev.10 · M1E3 V4 crew compartment

The V4 source supersedes the provisional cabin in dev.9. Run `python tools/build_m1e3.py` to export all three stations under `crew_cell/crew_interior`. The driver uses the centre seat. The gunner and observer occupy `seat_l` and `seat_r`. Their normal cameras follow the hull and line up with the gunner display and commander map. Keep the independent weapon station and panoramic zoom transforms in `M1E3.getZoomPos`. The screens use the original static artwork.

Both isolated clients with SBW 0.8.9.2 passed the camera, charging hatch, firing, ground lock, reload, steering and distance tests. The NeoForge run acquired the target while zoomed. The Forge run acquired it from the normal cabin view. No dedicated multiplayer test was run.

## 0.7.2-dev.9 · M1E3 MetLife

Run `python tools/build_m1e3.py` after editing the V3 source in `art/m1e3/`. It exports the original texture, geometry, animation curves and track path. The near model has 40 links and 9 rotating wheels on each side. LODs at 16, 24, 32 and 64 blocks use hollow static belts and retain the wheel silhouettes without the track and wheel bones.

- The three crew positions stay relative to the hull. This version omits the temporary `seat_*` groups. Seat 1 uses the main sight. Seats 2 and 3 use roof cameras until the finished interior arrives. When importing the next model, export the cabin, check the crew positions against the new cushions, and restore the normal in-cabin views for seats 2 and 3. Keep their aiming cameras on the weapon station and the panoramic sight.
- Seat 1 drives and selects the 120 mm gun or coaxial MG. Seat 2 controls the Mk 19 and the single Javelin. Both use `WeaponStationBarrel` for fire direction. The Javelin also seeks along that axis and requires a valid ground lock. Only the front cover (`move_round0`) follows the loaded round. The tube and its recessed mouth stay on the mount. Seat 3 has no weapons.
- The main gun and Mk 19 have separate recoil timers. The panoramic head follows the observer and scans when unoccupied. Parking in range of a charger opens the sliding hatches. The service lift is visual and applies only to an empty, grounded vehicle.

Tested in isolated Forge 1.20.1 and NeoForge 1.21.1 clients with SBW 0.8.9.2 and integrated servers. Checks covered recipe lookup, seating and camera positions, driving and turning, charging and closing the hatches, near and distant models, ammunition use, recoil timers and reload. With a simulated driver both the cannon and Mk 19 spawned projectiles in one server update at different headings. Both clients acquired a ground vehicle through the SBW seek key. An aircraft lock was rejected and the observer could not fire. The missile count went from 1 to 0 and back to 1. The tests simulated aiming input and forced each LOD for close inspection. Dedicated multiplayer was not tested. The harness is outside the distributable.

The final distance test used the production renderer with no LOD override. Both clients selected the near model, then 16, 24, 32 and 64, and returned to the near model. The Forge test used a 5-chunk view distance and the NeoForge test used 8. At a 3-chunk view distance the NeoForge integrated server stopped sending the vehicle before the camera reached 64 blocks. Check entity tracking and view distance before diagnosing an absent far model.

## 0.7.2-dev.8 · F-35B and LY-1

Run `python tools/build_f35_ly.py` with NumPy and Pillow after editing either source in `art/f_35b` or `art/ly_1`. It writes 1024 × 1024 textures, geometry, normalized pose tracks and four distance models at 16, 24, 32 and 64 blocks. Keep the names, pivots and parents of animated bones across all levels. The exporter adds the F-35B weapons and racks to the original airframe. `WindowLayer` draws the canopy and side windows in a separate translucent mesh pass. First-person passengers look through the window openings.

- `xvp:f_35b` uses the existing mode switch and SBW engine profiles. The pilot uses the afterburner key to transition above six blocks of clearance. The engine start and flight mode control the fan, nozzles and gear. Charging opens the canopy and extends the probe. Keep the two AIM-9Xs on `move_air0..1`, the two AIM-120s on `move_radar0..1` and the six Mk 82s on `move_bomb0..5`. SBW releases index `ammo - 1`. The first four bombs use wing stations. With four remaining, the bays begin opening for the last two. The internal missiles and bombs require 28 ticks of door travel. Bind the weapon name when queuing a shot so a slot change cannot fire a different weapon.
- `xvp:ly_1` has four seats. Only the driver has a weapon and turret control. The sight follows the barrel. The laser uses SBW ray damage and 5,000 FE per shot. `LaserBoundsMixin` centers SBW's entity search on the emitter to account for the cab offset. `LaserImpactMixin` sets the visible beam length on entity and block hits. Both changes are scoped to the LY-1. Keep the `laser` pivot consistent with `ShootPos`. The two rear passengers face their consoles.

Both platforms were tested with SBW 0.8.9.2 in isolated single-player clients with integrated servers. Checks covered recipe lookup, inventory reload, cab views, charging doors, LOD changes, steering, cold start, vertical takeoff, switching to fixed-wing flight and back, the gun and both missile launches, the closed-bay interlock, all six bomb origins, and driver-only laser fire. A raised target intercepted the beam at 8.85 blocks. After the target was removed the beam reached the wall at 26.30 blocks. Forge also acquired a second F-35B through the SBW seek key. Dedicated-server multiplayer and prolonged play have not been tested. The test harness is separate from the mod.

## 0.7.2-dev.7 · Object 787

Supersedes the paired-shot setup below. One round per shot at 600 RPM total. Object787.fireAlternating synchronizes the last successful side for recoil and keeps the centerline convergence. Seat 2 uses WeaponStation, MachineGunStand and move_hatch_R; the zoom eye follows the barrel. Seat 1/2/3 player scales are 0.58/0.80/0.64 without resizing the hull.

Forge 1.20.1 isolated test: two shots spawned at X=+1.274 then −1.274; ammo 8 → 7 → 6. Inspected front third-person screenshots of each seat and normal commander first-person view. Hatch progress reached 1 with the commander and returned to 0 after switching seats. Both builds passed source and JAR checks. Zoom alignment and NeoForge gameplay not tested.

## 0.7.2-dev.6 · Object 787

Rebuild from `art/object_787/Object_787_v4.bbmodel` with `tools/build_object787.py`. Keep 40 track links per side, paired move_recoil_L/R, move_rocket0..11 and the three charging hatches. Seat 1 drives and controls the twin cannon and rockets; seat 2 controls the roof gun; seat 3 observes.

Keep Cannon ProjectileAmount at 1 and AmmoCostPerShoot at 2. TwinCannonMixin splits only the Object 787 Cannon shot into two SBW projectiles. Object787.firePair samples the barrel centerline once per volley (6–256 blocks); preserve SBW spread and gravity. Recheck the GunItem.shoot hook when upgrading SBW.

Forge 1.20.1 / SBW 0.8.9.2 isolated client: two server-triggered volleys against a wall at Z=32 spawned two shells each at X=±1.274 with inward velocities. Inventory went 8 → 6 → 4. Charging reached hatch progress 1.0. Both platform builds passed source and JAR checks. NeoForge gameplay, player inputs, rockets and roof gun remain untested.

## 0.7.2-dev.5
Run python tools/optimize_public.py after export with Pillow, NumPy and Shapely 2. Grouped exports regenerate only LOD1 through LOD4. All fourteen vehicles switch at 16, 24, 32 and 64 camera blocks, targeting 75%, 50%, 25% and 12.5% of full triangle equivalents. Hidden vehicles use all five levels without recipes or creative entries. Keep ZBD-100's zbd.1 atlas.

Edit tools/vehicle_lods.py to change the model-specific part selections or station profiles. Cube indices refer to the grouped LOD0 export. Recheck them whenever the exporter changes. Keep glass and visible cabin seating. The first two tiltrotor levels preserve the complete flight deck. Running gear is fixed on root from LOD1. Keep hollow track outlines and individual wheels through LOD4. Rotor spin stops from LOD3. Keep turret and nacelle orientation. Test all levels from a fixed viewpoint and cross each boundary with an unforced camera.

### 0.7.2-dev.12 • model maintenance and validation

- Keep each distance model artist-directed. Author the cross-sections, part lists, wheels and visible weapon mounts per vehicle. Do not substitute volume ranking, automatic decimation or bounding boxes. Distances and triangle ranges are validation criteria, not deletion rules.
- After the individual vehicle exporters, run tools/optimize_public.py for grouped models. For an individual export finish with tools/vehicle_style.py then tools/fire_rig.py. The style pass uses #163859 for optics and draws four instrument layouts; split shared UVs before repainting. Check glazing from both sides. Recheck firing groups against the original unbound geometry whenever indices change.
- Successful SBW shots use server particles and entity events 101–103 for the main, coaxial and station channels. Multiple pellets share one effect per channel per tick. Keep the 787 alternating muzzle offset. Do not trigger firing on key press or dry fire. LY-1 keeps Prism Tank effects.
- Isolated NeoForge 1.21.1 + SBW 0.8.9.2 + DragonRise:Reforge 1.5.1-release: verified world entry, LY-1 cabin, active laser and HUD, F-35B bomb camera, 14 × 5 model selections at four camera angles, unforced threshold selection, and 22 gun channel events. For the Comanche allow 48 ticks for deployment; test IDWS airborne. Forge 1.20.1 smoke test covers F-35B, not the full compatibility matrix.
- Run tools/check_assets.py on sources and again with the built JAR path. Inspect the archive for test classes, dependency JARs and private data. Profiling uses fixed-camera single, eight identical and eight mixed vehicles. Do not infer a general speedup from a single sampling window.

Validation for dev.5 used an isolated Forge 1.20.1 client with SBW 0.8.9.2. Captured all eight stationary vehicles at five forced levels. Unforced ZBD-100 camera samples selected LOD1 to LOD4 at 16.21, 24.14, 32.11 and 64.05 blocks. Both platform builds passed source and JAR checks. NeoForge in-game behavior, moving vehicles and open-door transitions remain untested.

### 0.7.2 • 导出、渲染和回归

- 三款命令生成的载具（含暂时隐藏的 M1E3）共用 `XvpVehicle.commandOnly`。中键取物返回空，潜行撬棍回收返回 FAIL，普通鱼鹰保留 SBW 的回收行为。改动注册表时一并检查创造栏、配方、取物和回收。
- `HullMaterial` 只替换四种履带车原装贴图的方块渲染。资源重载时检查资源栈、原文件和透明度。出现半透明、资源包覆盖、材质元数据、非原装涂装、热成像或残骸时保留 SBW 的对应材质。网格、炮火、玻璃和其他载具不使用此替换。此处没有全局渲染 Mixin。
- `StoreBank` 用烘焙模型作为弱键，只为有几何体的挂点保存发射序号和骨骼索引。每帧重新读当前实体的余弹。不要缓存实体或 `BoneState`，不要将稀疏的原挂点编号重新排列。空动作子树可跳过关键帧插值，带外部定位点的模型保留插值。现有远景旋翼策略和 0、16、24、32、64 格切换距离不变。
- 运输鱼鹰重导保留八处舱内修整和左轮舱的七个面。ZBD100 不再把旧 LOD 当作贴图占用输入。MV-75A 不再继承机腹武器站字段。见 [美术源文件](../art/README.md)。
- SBW 0.8.9.2 的高度检查从 `getOnPos()` 下一格开始。SDB2 先检查当前位置脚下的碰撞形状，再沿用原来的高度范围。两端均复现并修复单层悬空桥面漏锁。移除 M1E3 配方，保留实体、座位和存档 ID。

#### 双版本检查

使用 Python 3.11 或更新版本。在两棵工作树各自准备好本地 `libs`，让 `JAVA17_HOME` 和 `JAVA21_HOME` 指向对应 JDK。示例中命令从 Forge 工作树执行，NeoForge 工作树位于相邻的 `xvp` 目录。手动改动共享类时检查 `compare_code` 的平台差异清单。

```sh
python tools/check_pair.py . ../xvp --sources-only --strict
python tools/check_pair.py . ../xvp --build --offline --strict
python tools/check_pair.py . ../xvp --jars ../dist --strict
```

第二条依次执行每端源码检查、Gradle wrapper 和指定成品检查。可选 `--clean` 会先清理两端的构建目录。第三条用于复核已复制的包。版本来自 `gradle.properties`，同时写入模组元数据与 `XVP.md`。单端仍可直接运行 `python tools/check_assets.py`，或传入保留完整版本名的 JAR。

#### 实机回归

用当前分支的 JDK 运行 `python tools/run_regression.py --offline`。脚本只在新建的独立工程中装入 `tools/qa/RegressionClient.java`，自动开新世界并退出。可用 `--output` 指定工作树之外尚不存在的目录保留日志，可用 `--mod` 加载本地兼容性测试模组。运行需要图形桌面。测试类不进入正常构建。

Forge 和 NeoForge 均以 SBW 0.8.9.2 实测，NeoForge 同时加载 DragonRise:Reforge 1.5.1-release。覆盖 14 款载具受损生命值的 NBT 往返、两端取物、四款载具撬棍交互、两款鱼鹰六个座位的离座位置、F-35B 武器选位和投弹指定、地面与空中筛选、70 个距离档的模型选择，以及三种机型不同实体交替换弹时的挂载可见性。四种车体检查了原装材质、其他涂装请求、热成像和残骸回退。测试资源包替换 M1E3 贴图后恢复 SBW 渲染，卸载后重新启用裁切。使用集成服务端和测试世界，未验证多人专服或高延迟同步。

### 0.7.2-dev.15 • F-35B 机头锁定

- 选中 JDAM 或 SDB2 时，按住 SBW 锁定键即可标记。不开镜从驾驶视点沿机头方向取点，开镜用落点镜头。已有标记在切换视角时保持，投弹仍用开火键。HUD 直接使用 SBW 的 frame_target 和 frame_lock。
- 两端隔离客户端以 57° 俯角不开镜测试 JDAM 锁地面和 SDB2 锁 M1E3，再开镜测试 SDB2 锁地面。三次投放均记录到服务端确认的对应目标，截图核对原版 LOCK 框。未测试多人延迟。

### 0.7.2-dev.14 • F-35B 低空投弹与开镜驾驶

- JDAM 和 SDB2 使用 SBW 的 Bomb 预测落点视角。开镜时鼠标保留 SBW 的驾驶输入与缩放灵敏度，独立转镜关闭。X 标记的目标与实时预测落点分开显示，投下后不依赖持续按键。
- 锁定后只在下落时修正。预计落点偏近时允许有限滑翔，最后一刻按跨过目标高度的比例估算。无标记投放沿用自由落体。
- 隔离客户端以水平初速 1.45 格/刻、离参考平面 12、24、40 格测试两种弹体。每种高度分别测无锁定、近点、两个远点。NeoForge 对照中，12 格高、目标前方 49 格时，dev.13 落在 34.73 格，dev.14 落在 48.95 格，自由落体均为 29.73 格。数据来自弹体逐刻运行并插值过面位置，不代表复杂地形或移动目标命中率。
- 驾驶验证固定机体，注入鼠标采样差，检查开镜期间服务端收到两个弹种的非零驾驶输入，并检查独立转镜偏航不会带偏落点视角。未评估多人延迟和手飞手感。

### 0.7.2-dev.13 • 投弹、瞄具与开火表现

- F-35B 保留旧的 `Bomb` 武器键，内侧 2 枚、外侧 2 枚 JDAM 使用 SBW 中型航空炸弹。新增 `SDB2`，左右双联挂架各装 2 枚，使用小型航空炸弹。挂点按余弹倒序消耗。JDAM 先投外挂，内置挂点等弹舱打开后才能投放。旧存档中第 5、6 枚中型炸弹退回机内库存，满仓时用 `XvpBombReserve` 保留待退数量。NeoForge 修改装填状态时还需更新 SBW 的 NBT 状态版本。
- 选择炸弹并右键瞄准，按住 SBW 锁定键指定目标。JDAM 仅接收方块坐标。SDB2 还可跟踪地面载具。服务端确认后显示 GPS 或 TRK。丢锁后松开再按，未锁定可以普通投弹。发射时每枚炸弹各自保存目标。丢失实体后保留最后坐标，切换武器、松键和重新锁定均不影响离机的炸弹。
- 全屏瞄具保留俯仰和滚转姿态线。SBW 仍计算自由落点。与 DragonRise:Reforge 1.5.1-release 共存时使用它提供的落点圈，避免重复。米-35M 炮手镜相对炮管上移 0.29 格，后移 0.56 格，射击起点保持原位。9M133、9M120 和地狱火筛除 Mob，玩家和载具继续使用原判定。
- 使用 SBW 自带的 `muzzle_flare.geo.json` 和 `flare.png`。开火成功后发送实体事件 101 至 104，分别驱动主炮、同轴、武器站和 787 右炮。客户端按通道间隔与渲染帧内时间处理后坐，787 同帧到达的左右事件分开显示。第一人称隐藏本车火光，LY-1 沿用光棱坦克效果。
- `tools/f35_airframe.py` 定义吊舱鳍片的手工截面，`tools/build_f35_ly.py` 布置挂架和载荷。修改后逐档核对 `tools/fire_rig.py` 的炮口面索引、武器挂点和舱门运动范围。对源资源和成品 JAR 分别运行 `tools/check_assets.py`。
- 实机范围为 Forge 1.20.1 与 NeoForge 1.21.1 的独立测试客户端及内置服务端，均配 SBW 0.8.9.2，NeoForge 同时加载 DragonRise:Reforge 1.5.1-release。脚本驱动检查了两种炸弹各四枚的消耗、舱门阻挡、无锁投放、坐标锁定、地面载具跟踪、目标消失、投弹俯仰与滚转、米-35M 炮手视角、13 款载具的 23 个开火通道和锁定筛选。用构造的旧版弹仓数据验证 5 枚、6 枚和满仓迁移，另检查投射物与载具数据的 NBT 读写。未用玩家真实存档，未覆盖多人专服及高延迟联机。
