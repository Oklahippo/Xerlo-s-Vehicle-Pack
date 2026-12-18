# Xerlo's Vehicle Pack · XVP · 得罗载具包

**Minecraft 1.21.1 · NeoForge · [Superb Warfare 0.8.9.2](https://github.com/Mercurows/SuperbWarfare)**

[下载 0.4.2 / Download 0.4.2](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/releases/tag/v0.4.2) · [0.4.2 安装与指令 / 0.4.2 installation and commands](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/blob/v0.4.2/README.md#readme) · [SBW](https://github.com/Mercurows/SuperbWarfare/releases) · [反馈 / Issues](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/issues)

**当前可下载版是 0.4.2（`triad:`）。下方安装与指令说明适用于 0.5.0（`xvp:`）。**

**The current download is 0.4.2 (`triad:`). The installation steps and commands below are for 0.5.0 (`xvp:`).**

![米-35M 与库尔干人-25 / Mi-35M and Kurganets-25](docs/images/flightline.png)

XVP 给 Superb Warfare 带来两辆步兵战车和一架武装运输直升机。你可以从炮长镜观察地面目标，换到载员舱看看车内设备，或和朋友分坐米-35M 的前后座，共用八枚导弹。

XVP adds two infantry fighting vehicles and an assault transport helicopter to Superb Warfare. Look through the gunner’s sight, switch to a seat in the troop compartment, or fly the Mi-35M with a friend and share eight missiles between the two cockpits.

## 安装 / Installation

**必须使用 SBW 0.8.9.2。** 本版仅支持 Minecraft 1.21.1 NeoForge。使用 Java 21，先安装 [Superb Warfare](https://github.com/Mercurows/SuperbWarfare) 和它的前置，再把 Release 中的 XVP JAR 放到 `mods`。联机时服务端和客户端安装同一版本。**0.5.0 起使用新 ID `xvp`。** 移除旧 JAR 并备份世界。旧载具和载具箱不会自动迁移，请在新世界测试或重新生成载具。

**SBW 0.8.9.2 is required.** This build targets Minecraft 1.21.1 on NeoForge only. Use Java 21, install [Superb Warfare](https://github.com/Mercurows/SuperbWarfare) and its dependencies, then place the XVP JAR from Releases in `mods`. Install the same version on the server and clients. **Version 0.5.0 switches to the `xvp` namespace.** Remove the old JAR and back up your world. Old vehicles and containers do not migrate automatically. Use a fresh world or spawn replacements.

## 三辆载具 / The lineup

| 库尔干人-25 / Kurganets-25 | 獾式 / Borsuk |
| --- | --- |
| ![Kurganets-25](docs/images/kurganets.png) | ![Borsuk](docs/images/borsuk.png) |
| 3 + 8 座，30 mm 机炮、同轴机枪、4 枚导弹。 | 3 + 6 座，Mk44 机炮、同轴机枪、2 枚导弹。 |
| 3 crew + 8 troops, 30 mm cannon, coaxial machine gun and four missiles. | 3 crew + 6 troops, Mk44 cannon, coaxial machine gun and two missiles. |

两辆车的首座兼管驾驶与武器，普通和放大瞄准共用炮长镜位置。换到另外两个车组座位可以看见舱内控制台。左右履带各由 100 节履带板独立驱动。

The lead seat controls driving and weapons. Both normal and magnified views use the gunner’s sight. The other two crew seats face the interior consoles. Each track has 100 links and moves independently.

### 米-35M / Mi-35M

![米-35M / Mi-35M](docs/images/mi35m.png)

2 名机组、8 名载员。后座驾驶员操作 40 发火箭弹，前座武器官控制 GSh-23L 机炮。两人共用 8 枚导弹。下排先发射，空出的挂点会保留支架。

Two crew and eight troops. The rear pilot controls 40 rockets and the front weapons officer operates the GSh-23L cannon. Both seats share eight missiles. The lower row fires first, leaving the mounting rails in place.

| 座舱 / Cockpit | 武器官导弹准星 / Missile sight |
| --- | --- |
| ![Canopy](docs/images/canopy.png) | ![Missile sight](docs/images/sight.png) |

## 走进载员舱 / Inside the vehicles

在普通或创造充电站范围内停稳，舱门便会自动打开。即使电量已满也能查看内构。开走时舱门自动收回。库尔干人放下跳板时，小尾门随跳板一起放下，后甲板舱盖保持关闭。

Park within range of a regular or creative charging station to open the doors, even at full charge. They close as you drive away. The Kurganets lowers its ramp with the inset door shut and the rear roof hatch closed.

| 库尔干人尾部 / Kurganets ramp | 獾式尾部 / Borsuk ramp |
| --- | --- |
| ![Kurganets ramp](docs/images/ramp-k.png) | ![Borsuk ramp](docs/images/ramp-b.png) |
| 库尔干人内构 / Kurganets interior | 米-35M 侧门 / Mi-35M side doors |
| ![Troop seats](docs/images/interior.png) | ![Side doors](docs/images/doors.png) |

[库尔干人空架 / Kurganets racks](docs/images/empty-k.png) · [獾式空架 / Borsuk rack](docs/images/empty-b.png) · [米-35M 挂架 / Mi-35M rails](docs/images/rails.png)

## 获取载具 / Getting started

在 SBW 创造栏查找载具箱，或使用载具装配台。也可以在开阔地带使用以下命令，然后补充能源与弹药。

Find the vehicle containers in the SBW creative tab or use the vehicle assembly table. Alternatively, summon a vehicle in an open area and supply energy and ammunition.

```mcfunction
/summon xvp:kurganets_25 ~ ~1 ~
/summon xvp:borsuk ~ ~1 ~
/summon xvp:mi_35m ~ ~1 ~
```

## 计划 / Roadmap

我计划制作更多载具，推出 Minecraft 1.20.1 Forge 版，并适配 SBW 0.8.10。以上均为后续计划。

I plan to build more vehicles, release a Minecraft 1.20.1 Forge edition, and add support for SBW 0.8.10. These targets are planned for future releases.

[参与开发与版本分支 / Contributing and branches](CONTRIBUTING.md) · [开发交接 / Developer notes](docs/DEVELOPMENT.md) · [变更记录 / Changelog](CHANGELOG.md)

[下载可编辑的 Blockbench 工程 / Editable Blockbench projects](art/README.md)

## 构建与许可 / Build and licensing

使用 JDK 21。按下表准备本地编译依赖，再执行 `./gradlew build` 或 `gradlew.bat build`。后两项仅用于编译。

Use JDK 21. Prepare the local dependencies below and run `./gradlew build` or `gradlew.bat build`. The last two files are compile-only dependencies.

| 路径 / Path | 来源 / Source |
| --- | --- |
| `libs/superbwarfare-0.8.9.2.jar` | SBW 0.8.9.2 for NeoForge 1.21.1 |
| `libs/sbm.jar` | SBW JAR → `META-INF/jarjar/simplebedrockmodel-2.5.1.1-neoforge-mc1.21.1.jar` |
| `libs/mae.jar` | sbm.jar → `META-INF/jarjar/mae-1.1.4.jar` |

- XVP 代码 / XVP code — [GPL-3.0-only](LICENSE)
- XVP 原创美术，包括模型、贴图、动画和截图中的原创内容 / Original XVP artwork, including models, textures, animations and original artwork in screenshots — [CC BY-NC 4.0](ART-LICENSE.md)
- 载具数据基于 Superb Warfare 0.8.9.2，第三方内容保留原许可。 / Vehicle data is adapted from Superb Warfare 0.8.9.2. Third-party content retains its original licenses.
