# Xerlo's Vehicle Pack (XVP) · 得罗载具包

Minecraft 1.21.1 · NeoForge · Superb Warfare 0.8.9.2

XVP adds distinctive vehicles to Superb Warfare. Every vehicle has an interior, and parking at a charging station opens its service doors automatically.

XVP 为 Superb Warfare 增加独特载具。所有载具都有内饰，停在充电站范围内会自动打开整备舱门。

## Vehicles / 载具

| Vehicle / 载具 | Highlight / 特色 |
| --- | --- |
| Kurganets-25 / 库尔干人-25 | Rear-mounted turret and interior crew stations / 后置火炮炮塔与车内乘员席 |
| Borsuk / 獾式 | Twin-cell Spike launcher with fire-and-forget lock / 双联长钉发射箱，锁定后射后不理 |
| Type 100 / 100 式坦克支援车 | 40 mm cannon, six VLS loitering munitions and two heavy drones / 40 mm 埋头弹炮、六联垂发巡飞弹、两架重型无人机 |
| RAH-66 Comanche / 科曼奇 | Work in progress / 开发中 |

![Type 100](docs/images/abd100-overview.png)

![Kurganets-25](docs/images/kurganets-overview-hd.png) ![Borsuk](docs/images/borsuk-overview-hd.png)

## Type 100 / 100 式

Seats 2–5 share the guided weapons. Hold **X** to lock a target, then fire after the lock tone. The loitering munition rises vertically before using AGM-65 guidance. The drone follows the same missile guidance path, rises first, flies slower than the loitering munition, and deals more damage. Both ground and air vehicles can be engaged.

2–5 号位共享制导武器。按住 **X** 锁定目标，锁定提示音结束后开火。巡飞弹先垂直升空，再使用小牛式寻的逻辑；无人机采用相同寻的逻辑，先升空，速度比巡飞弹更慢，伤害更高。地面和空中载具都可以作为目标。

![VLS cover](docs/images/abd100-vls-open.png)

![Interior](docs/images/abd100-interior-hd.png)

![Borsuk interior](docs/images/borsuk-interior-hd.png) ![Kurganets-25 interior](docs/images/kurganets-interior-hd.png)

### GIF demonstrations / GIF 演示

![Drone reload](docs/media/abd100-drone-reload.gif)

![VLS attack](docs/media/abd100-vls-attack.gif)

![Drone attack](docs/media/abd100-drone-attack.gif)

## Install / 安装

Install Superb Warfare **0.8.9.2** for Minecraft **1.21.1 NeoForge**, then place the XVP JAR in the mods folder. Use the same XVP and SBW versions on the client and server. Java 21 is required.

先安装 Minecraft **1.21.1 NeoForge**、Superb Warfare **0.8.9.2**，再把 XVP JAR 放入 mods。客户端和服务端必须使用相同的 XVP 与 SBW 版本。需要 Java 21。

Superb Warfare: https://github.com/Mercurows/SuperbWarfare

Spawn examples:

~~~mcfunction
/summon xvp:kurganets_25 ~ ~1 ~
/summon xvp:borsuk ~ ~1 ~
/summon xvp:abd_100 ~ ~1 ~
~~~

## Roadmap / 计划

More vehicles, a Minecraft 1.20.1 Forge build, and SBW 0.8.10 support are planned. RAH-66 remains work in progress.

计划制作更多载具、Minecraft 1.20.1 Forge 版，并适配 SBW 0.8.10。RAH-66 仍在开发中。

## License / 许可

- Code: GPL-3.0-only (LICENSE)
- Original artwork, models, textures and animations: CC BY-NC 4.0 (ART-LICENSE.md)

Editable Blockbench sources are listed in art/README.md.
