# Xerlo's Vehicle Pack · 得罗载具包 (XVP)

[下载 / Download](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/releases/tag/v0.7.1) · [更新记录 / Changelog](CHANGELOG.md) · [Blockbench 源文件 / Models](art/README.md)

| Minecraft | 分支 / Branch | 下载 / Release |
| --- | --- | --- |
| 1.20.1 · Forge · Java 17 | [mc/1.20.1-forge](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/tree/mc/1.20.1-forge) | [0.7.1](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/releases/tag/v0.7.1) |
| 1.21.1 · NeoForge · Java 21 | [mc/1.21.1-neoforge](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/tree/mc/1.21.1-neoforge) | [0.7.1](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/releases/tag/v0.7.1) |

## 安装 / Installation

Minecraft **1.20.1** · **Forge 47.2.0+** · Java **17** · [Superb Warfare **0.8.9.2**](https://github.com/Mercurows/SuperbWarfare)

安装 Kotlin for Forge 4.11.0 和 SBW 0.8.9.2 的 Forge 1.20.1 完整包（已含 GeckoLib）。把 XVP 的 JAR 放进 `mods`，客户端与服务端使用相同版本。

Install Kotlin for Forge 4.11.0 and the Forge 1.20.1 all-in-one build of SBW 0.8.9.2, which includes GeckoLib. Put the same XVP JAR in the `mods` folder on both client and server.

## 载具 / Vehicles

下表列出的正式版载具都有内饰。停在充电站范围内时，舱门自动打开。

The released vehicles listed below have interiors. Doors open automatically when parked near a charging station.

| 载具 / Vehicle | 座位 / Seats | 武器与操作 / Weapons and controls |
| --- | ---: | --- |
| MV-22 鱼鹰 / Osprey | 18 | 加力键（默认左 Ctrl）切换悬停与平飞，停稳后可离座进入机舱。3 号位操作机腹 GAU-17。<br>Use afterburner (Left Ctrl) to switch flight modes. Dismount into the cabin when parked. Seat 3 controls the GAU-17. |
| 武装鱼鹰 / Osprey Hawk | 18 | 与运输型操作相同，另配机鼻航炮、火箭弹、地狱火和 AIM-9X。<br>Same flight controls, plus a nose cannon, rockets, Hellfires and AIM-9Xs. |
| KF51 黑豹 / Panther | 3 | 驾驶员控制 130 mm 主炮、同轴机枪和四枚长钉。炮手操作 12.7 mm 武器站。车长按住右键使用周视镜。<br>The driver controls the 130 mm gun, coaxial MG and four Spikes. The gunner operates the 12.7 mm remote station. The commander holds right-click for the panoramic sight. |
| 米-35M / Mi-35M | 10 | 驾驶员使用火箭弹，武器官控制机炮，两人共用 8 枚导弹。<br>The pilot fires rockets and the gunner controls the cannon. They share eight missiles. |
| 库尔干人-25 / Kurganets-25 | 11 | 机炮安装在炮塔后半部，两侧各有两枚反坦克导弹。<br>The cannon sits toward the rear of the turret, with two anti-tank missiles on each side. |
| 獾式 / Borsuk | 9 | 双联装长钉导弹，锁定后发射，无需持续瞄准。<br>The twin Spike launcher fires guided missiles that track the target after launch. |
| ZBD100 坦克支援车 / ZBD100 Tank Support Vehicle | 6 | 1 号位控制 40 mm 埋头弹炮和同轴机枪。2–5 号位共用 6 枚垂发巡飞弹和 2 架无人机。<br>Seat 1 controls the 40 mm cannon and coaxial machine gun. Seats 2–5 share six vertical-launch munitions and two drones. |
| RAH-66 科曼奇 / Comanche | 2 | 两席共用内置弹舱的 6 枚地狱火，武器官控制机炮。<br>Both seats share six internal Hellfires. The gunner controls the cannon. |

![米-35M / Mi-35M](docs/images/mi35m.png)
![库尔干人-25 / Kurganets-25](docs/images/kurganets-overview-hd.png)
![獾式 / Borsuk](docs/images/borsuk-overview-hd.png)
![ZBD100](docs/images/zbd100-overview.png)

<details>
<summary>内饰与舱门 / Interiors and doors</summary>

![米-35M / Mi-35M](docs/images/mi35-interior-hd.png)
![库尔干人-25 / Kurganets-25](docs/images/kurganets-interior-hd.png)
![獾式 / Borsuk](docs/images/borsuk-interior-hd.png)
![ZBD100](docs/images/zbd100-interior-hd.png)
![尾门 / Rear ramp](docs/images/zbd100-ramp-open.png)

</details>

## RAH-66

任一人登机时弹舱打开，武器官入座后机炮展开。右键切换到机鼻视角，按住 **X** 锁定。起落架自动收放。

Boarding opens the weapons bay. The cannon deploys when the gunner boards. Right-click for the nose sight and hold **X** to lock on. Landing gear operates automatically.

## ZBD100

2–5 号位按右键使用车顶视角。选中武器，按住 **X** 锁定地面目标，等舱盖打开或无人机展开后开火。两种武器都会先升空再转向目标。

In seats 2–5, right-click for the rooftop view. Select a weapon and hold **X** to lock a ground target. Fire once the launch cover opens or the drone unfolds. Both weapons climb before turning toward the target.

![无人机装填与展开 / Drone reload and deployment](docs/media/zbd100-drone-reload.gif)

[垂发巡飞弹攻击 / VLS attack](docs/media/zbd100-vls-attack.gif) · [无人机攻击 / Drone attack](docs/media/zbd100-drone-attack.gif)

## 召唤命令 / Summon commands

~~~mcfunction
/summon xvp:mi_35m ~ ~1 ~
/summon xvp:kurganets_25 ~ ~1 ~
/summon xvp:borsuk ~ ~1 ~
/summon xvp:zbd_100 ~ ~1 ~
/summon xvp:rah_66 ~ ~1 ~
/summon xvp:kf51 ~ ~1 ~
~~~

## 开发版 / Development build

以下载具在 0.7.2-dev.10 中可用。 / These vehicles are available in 0.7.2-dev.10.

| 载具 / Vehicle | 操作 / Controls | 召唤 / Summon |
| --- | --- | --- |
| M1E3 艾布拉姆斯 / Abrams | 1 号位驾驶，操作 120 毫米主炮和同轴机枪。2 号位操作 40 毫米 Mk 19 和单发标枪，按住 X 锁定地面目标。3 号位只负责观察。2、3 号位默认在舱内，按住右键分别使用武器站瞄具和周视镜。<br>Seat 1 drives and operates the 120 mm gun and coaxial MG. Seat 2 controls the 40 mm Mk 19 and a single Javelin. Hold X to lock a ground target. Seat 3 observes. From the cabin, hold right-click for the weapon sight in seat 2 or the panoramic sight in seat 3. | `/summon xvp:m1e3` |
| F-35B 闪电 II / Lightning II | 单座，左 Ctrl 切换垂直飞行和平飞。野兽挂载包括航炮吊舱、两枚 AIM-9X、两枚 AIM-120 和六枚 Mk 82。内舱自动开门。<br>One pilot. Use the afterburner key (Left Ctrl) to switch flight modes. Beast Mode carries a gun pod, two AIM-9Xs, two AIM-120s and six Mk 82s. The bays open automatically. | `/summon xvp:f_35b` |
| LY-1 激光防空车 / Laser air defense vehicle | 四座。仅驾驶员操作激光。按住右键切换到车顶镜头，用切换弹种键选择光棱坦克的单发或连续模式。<br>Four seats. Only the driver controls the laser. Hold right-click for the roof sight. Use the ammo switch key to select the Prism Tank’s single-shot or continuous beam. | `/summon xvp:ly_1` |
| 787 工程 / Object 787 | 三座。驾驶员操作交替开火的双机炮和火箭弹，车长操作机枪。<br>Three seats. The driver controls the alternating twin cannons and rockets. The commander operates the machine gun. | `/summon xvp:object_787` |

## 计划 / Plans

继续添加载具，计划支持 SBW 0.8.10。

More vehicles and support for SBW 0.8.10 are planned.

## 署名与许可 / Credits and licenses

[Oklahippo](https://github.com/Oklahippo) · 代码 / Code [GPL-3.0-only](LICENSE) · 原创美术 / Original artwork [CC BY-NC 4.0](ART-LICENSE.md)
