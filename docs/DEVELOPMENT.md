# XVP 开发交接 / Developer notes

## 从哪里开始

先看 [版本记录](../CHANGELOG.md) 与 [贡献指南](../CONTRIBUTING.md)。检查 `git status -sb`、`git branch -avv` 和 `git log -5 --oneline`。当前维护线为 `mc/1.21.1-neoforge`，发布基线为 `main`，历史版本入口为 `release/<version>`。维护补丁时从对应快照另建工作分支。版本比较可用 `git diff release/0.4.2 release/0.5.0 -- src`。早期归档是独立快照，使用两端直接比较。

当前构建组合为 Java 21、Minecraft 1.21.1、NeoForge 21.1.228、Superb Warfare 0.8.9.2。版本与依赖范围在 `gradle.properties` 和 `src/main/resources/META-INF/neoforge.mods.toml`。本地依赖准备见 [README](../README.md)。若升级 SBW，同时检查构建脚本、元数据、渲染回调、武器数据、充电站范围和 README。Forge 1.20.1 与 SBW 0.8.10 尚处于计划阶段。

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
6. **视角与准星**。步战车两种倍率共用炮长镜位置，动态准星沿射击方向，不补偿重力。米-35M 武器官普通视角在前舱，放大跟随机炮。第一人称隐藏玻璃层并保留窗框。履带每侧 100 节，路径采样点为相对前上枢轴的 Y/Z 坐标。

## 复测与发布

```sh
python tools/check_assets.py
./gradlew clean build
python tools/check_assets.py build/libs/XVP-sbw0.8.9.2-0.5.0-mc1.21.1.jar
./gradlew runClient
```

Windows 使用 `gradlew.bat`，按实际版本更换 JAR 文件名。首次运行需要准备 Gradle 缓存。静态检查不覆盖游戏行为。使用独立测试世界，按 README 命令生成载具，补充能源弹药。

- 分别检查 11、9、10 席，车内换座、第三人称、快捷栏和瞄准视角。
- 正反向行驶、原地转向、水平转炮、俯仰与后坐。直升机检查起飞、旋翼、挂载和双座换人射击。
- 普通与创造充电站各测一次，观察中途移动、重新停车、满电和空架重装。
- 检查日志中的资源错误，保存并重新进入世界。多人同步变更另测独立服务端与两个客户端。
- 发布前检查 `git diff --check`、版本号和许可证。平台分支经审查后合入 main。让 `release/X.Y.Z` 和 `vX.Y.Z` 指向同一发布提交。上传 JAR 到 GitHub Release，核对 SHA-256。更新本页、版本记录及测试缺口。

## 0.5.0 验证记录

干净构建、源文件及 JAR 校验通过。在隔离的 NeoForge 客户端与集成服务端中，三辆车均以新 ID 生成且各加载一个模型。检查了换座、乘员显示、开门、两辆步战车准星方向、米-35M 共享弹仓以及存档退出。本次未覆盖独立服务器多人联机、全流程生存装配或旧世界迁移。旧版曾在重复使用的测试世界退出时卡在区块卸载，新世界未复现。

## RAH-66 · 0.6.0-dev

- 低面数模型的源文件是 `tools/build_comanche.py`。以 16 个模型单位为 1 米，机头向 -Z，主轮位于座舱下方，单尾轮位于涵道前方。用面数统计追踪变化，不设硬上限。圆截面最多八边，尾桨每叶一块，消耗品用方截面。
- NeoForge 21.1.228 集成测试客户端读取 SimpleBedrockModel 全部模型块，17,562 个顶点包含 2,934 个方块四边形和 1,942 个网格三角形，共 7,810 面。检查了地面、充电站、展开过渡、空中和两席 HUD。另在隔离测试副本中固定高度并切换收放目标，逐段检查机腹动画。没有测量多人或多机同屏帧率。
- 在测试世界用 `/summon xvp:rah_66 ~ ~1 ~` 生成，补充能源和弹药。停稳在充电站范围内检查前后舱门，驶离后检查复位。
- `Comanche` 在服务端按 SBW GPWS 使用的 MOTION_BLOCKING 高度图计算离地高度。达到 12 格时展开，降到 8 格时收回，中间区间保持上一目标。同步 0 至 32 tick 的行程，完全展开才允许发射内置导弹和机炮。外部挂载不受联锁限制。
- 两席武器索引 0 分别为 Rocket 和 Cannon。索引 1 和 2 共用 DriverMissile 和 AirMissile。调整列表顺序时同步修改 selectedAllowed 和资源测试。机炮按 SBW 的 turret 和 barrel 骨骼联动，动画由 Client 渲染。
- 集成服务端使用测试脚本改变高度，换座并调用服务端射击，检查弹体生成、共享弹仓和低空联锁。两席依次射击后，火箭弹、内置导弹、空空导弹余量从 38/6/4 变为 37/5/3，再变为 37/4/2。低空武器官机炮 canShoot 返回 false，空空导弹仍能发射。尚未验证双人同时操作、手飞全流程、目标锁定或生存合成。

## ABD100 与獾式长钉 · 0.6.0-dev

- 以 `art/abd_100/ABD100_R4.bbmodel` 为源，安装 NumPy 后执行 `python tools/build_abd100.py`。同步提交车体、贴图、动画表、两种飞行模型和无人机旋翼循环。后者不可省略，SBW 的无人机客户端会读取 idle 动画。履带每侧 100 节；`base → turret → barrel` 由 SBW 驱动，`AbdAnimation` 采样其余动作。
- 座号从 1 起，内部索引从 0 起。1 号驾驶兼火控，40 mm AP 单发伤害 116，240 RPM；7.62 mm 同轴 9.5。2–5 号共用 `SwarmDrone` 和 `Missile`，普通视角在座位上，瞄准视点为车体相对坐标 [0, 3.68, -0.84]。6 号无武器。座位 Sensitivity 必须为三个分量。
- 服务端同步一个垂发盖进度（28 tick）及左右无人机平台进度（各 109 tick）。有乘员选中巡飞弹才开盖，开足才放行；无人机按右、左顺序消耗，展开后才放行。弹量减一即对应的发射位置与可见骨骼编号。充电站控制乘员舱盖和尾坡，不控制垂发盖。
- 两车均使用 SBW 实体锁定，服务端复核目标实体、距离和残骸状态；獾式与 100 式的锁定导弹允许地面和空中载具。巡飞弹沿用 AGM-65 的寻的逻辑，先竖直出筒；重型无人机采用相同寻的逻辑并增加载具直击伤害。獾式保留双联箱和中型对地导弹耗材，使用 SBW 的 javelin_missile 飞行逻辑。
- 隔离客户端与集成服务端验证：六席依次换座、充电开门、车内和车顶视角、按 X 锁定、关盖/无锁目标拒发。调用 SBW 客户端开火方法发包，确认两种枪炮生成对应弹体。41 格静止目标测试中，巡飞弹先垂直升高 9 格再转向，巡飞弹、无人机、长钉均有命中记录；将米-35M 提升到 Y=101 后，獾式和 100 式仍能锁定并生成导弹。巡飞弹速度 1.35 格/tick、伤害 1200；无人机速度 0.65 格/tick、伤害 1300。两机连续发射后，库存中两件 superbwarfare:swarm_drone 被消耗，平台重新升起并在 109 tick 时恢复可发射。未覆盖四人同时操作、独立服务端联机或完整生存装配。

## English quick start

Use the platform branch in [CONTRIBUTING](../CONTRIBUTING.md). Check [the changelog](../CHANGELOG.md) before comparing snapshots. Prepare the three local JARs described in the README, run the checks above, then use a disposable world. Registration lives in XvpMod, server state in XvpVehicle, and rendering in Client. Keep vehicle names consistent across both SBW definitions, recipes, translations and geometry. Dynamic model parts need the `move_` prefix. Check magazine indices against launch positions, both camera modes and station transitions. Record the exact runtime, tests performed and remaining gaps with each release.
