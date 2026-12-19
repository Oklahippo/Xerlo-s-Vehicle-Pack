# XVP 开发交接 / Developer notes

## 从哪里开始

先看 [版本记录](../CHANGELOG.md) 与 [贡献指南](../CONTRIBUTING.md)。检查 `git status -sb`、`git branch -avv` 和 `git log -5 --oneline`。当前维护线为 `mc/1.21.1-neoforge`，发布基线为 `main`，历史版本入口为 `release/<version>`。维护补丁时从对应快照另建工作分支。版本比较可用 `git diff release/0.4.2 release/0.5.0 -- src`。早期归档是独立快照，使用两端直接比较。

当前构建组合为 Java 21、Minecraft 1.21.1、NeoForge 21.1.228、Superb Warfare 0.8.9.2。版本与依赖范围在 `gradle.properties` 和 `src/main/resources/META-INF/neoforge.mods.toml`。本地编译需在 `libs/` 放置 `superbwarfare-0.8.9.2.jar` 和从其内提取的 `sbm.jar`、`mae.jar`。若升级 SBW，同时检查构建脚本、元数据、渲染回调、武器数据、充电站范围和 README。Forge 1.20.1 与 SBW 0.8.10 尚处于计划阶段。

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
python tools/check_assets.py build/libs/XVP-NeoForge-sbw0.8.9.2-0.6.1-mc1.21.1.jar
./gradlew runClient
```

Windows 使用 `gradlew.bat`，按实际版本更换 JAR 文件名。首次运行需要准备 Gradle 缓存。静态检查不覆盖游戏行为。使用独立测试世界，按 README 命令生成载具，补充能源弹药。

- 分别检查 11、9、10、6 席，车内换座、第三人称、快捷栏和瞄准视角。
- 正反向行驶、原地转向、水平转炮、俯仰与后坐。直升机检查起飞、旋翼、挂载和双座换人射击。
- 普通与创造充电站各测一次，观察中途移动、重新停车、满电和空架重装。
- 检查日志中的资源错误，保存并重新进入世界。多人同步变更另测独立服务端与两个客户端。
- 发布前检查 `git diff --check`、版本号和许可证。平台分支经审查后合入 main。让 `release/X.Y.Z` 和 `vX.Y.Z` 指向同一发布提交。上传 JAR 到 GitHub Release，核对 SHA-256。更新本页、版本记录及测试缺口。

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

## RAH-66 · 0.6.0-dev

- 低面数模型的源文件是 `tools/build_comanche.py`。以 16 个模型单位为 1 米，机头向 -Z，主轮位于座舱下方，单尾轮位于涵道前方。用面数统计追踪变化，不设硬上限。圆截面最多八边，尾桨每叶一块，消耗品用方截面。
- NeoForge 21.1.228 集成测试客户端读取 SimpleBedrockModel 全部模型块，17,562 个顶点包含 2,934 个方块四边形和 1,942 个网格三角形，共 7,810 面。检查了地面、充电站、展开过渡、空中和两席 HUD。另在隔离测试副本中固定高度并切换收放目标，逐段检查机腹动画。没有测量多人或多机同屏帧率。
- 在测试世界用 `/summon xvp:rah_66 ~ ~1 ~` 生成，补充能源和弹药。停稳在充电站范围内检查前后舱门，驶离后检查复位。
- `Comanche` 在服务端按 SBW GPWS 使用的 MOTION_BLOCKING 高度图计算离地高度。达到 12 格时展开，降到 8 格时收回，中间区间保持上一目标。同步 0 至 32 tick 的行程，完全展开才允许发射内置导弹和机炮。外部挂载不受联锁限制。
- 两席武器索引 0 分别为 Rocket 和 Cannon。索引 1 和 2 共用 DriverMissile 和 AirMissile。调整列表顺序时同步修改 selectedAllowed 和资源测试。机炮按 SBW 的 turret 和 barrel 骨骼联动，动画由 Client 渲染。
- 集成服务端使用测试脚本改变高度，换座并调用服务端射击，检查弹体生成、共享弹仓和低空联锁。两席依次射击后，火箭弹、内置导弹、空空导弹余量从 38/6/4 变为 37/5/3，再变为 37/4/2。低空武器官机炮 canShoot 返回 false，空空导弹仍能发射。尚未验证双人同时操作、手飞全流程、目标锁定或生存合成。

## ZBD100 与獾式长钉 · 0.6.0-dev（历史记录，履带和锁定以 0.6.1 为准）

- 以 `art/zbd_100/ZBD100_R4.bbmodel` 为源，安装 NumPy 后执行 `python tools/build_zbd100.py`。同步提交车体、贴图、动画表、两种飞行模型和无人机旋翼循环。后者不可省略，SBW 的无人机客户端会读取 idle 动画。履带每侧 100 节；`base → turret → barrel` 由 SBW 驱动，`ZbdAnimation` 采样其余动作。
- 座号从 1 起，内部索引从 0 起。1 号驾驶兼火控，40 mm AP 单发伤害 116，240 RPM；7.62 mm 同轴 9.5。2–5 号共用 `SwarmDrone` 和 `Missile`，普通视角在座位上，瞄准视点为车体相对坐标 [0, 3.68, -0.84]。6 号无武器。座位 Sensitivity 必须为三个分量。
- 服务端同步一个垂发盖进度（28 tick）及左右无人机平台进度（各 109 tick）。有乘员选中巡飞弹才开盖，开足才放行；无人机按右、左顺序消耗，展开后才放行。弹量减一即对应的发射位置与可见骨骼编号。充电站控制乘员舱盖和尾坡，不控制垂发盖。
- 两车均使用 SBW 实体锁定，服务端复核目标实体、距离和残骸状态；獾式与 ZBD100的锁定导弹允许地面和空中载具。巡飞弹沿用 AGM-65 的寻的逻辑，先竖直出筒；重型无人机采用相同寻的逻辑并增加载具直击伤害。獾式保留双联箱和中型对地导弹耗材，使用 SBW 的 javelin_missile 飞行逻辑。
- 隔离客户端与集成服务端验证：六席依次换座、充电开门、车内和车顶视角、按 X 锁定、关盖/无锁目标拒发。调用 SBW 客户端开火方法发包，确认两种枪炮生成对应弹体。41 格静止目标测试中，巡飞弹先垂直升高 9 格再转向，巡飞弹、无人机、长钉均有命中记录；将米-35M 提升到 Y=101 后，獾式和 ZBD100仍能锁定并生成导弹。巡飞弹速度 1.35 格/tick、伤害 1200；无人机速度 0.65 格/tick、伤害 1300。两机连续发射后，库存中两件 superbwarfare:swarm_drone 被消耗，平台重新升起并在 109 tick 时恢复可发射。未覆盖四人同时操作、独立服务端联机或完整生存装配。

## English quick start

Use the platform branch in [CONTRIBUTING](../CONTRIBUTING.md). Check [the changelog](../CHANGELOG.md) before comparing snapshots. Prepare the three local JARs described in the README, run the checks above, then use a disposable world. Registration lives in XvpMod, server state in XvpVehicle, and rendering in Client. Keep vehicle names consistent across both SBW definitions, recipes, translations and geometry. Dynamic model parts need the `move_` prefix. Check magazine indices against launch positions, both camera modes and station transitions. Record the exact runtime, tests performed and remaining gaps with each release.
