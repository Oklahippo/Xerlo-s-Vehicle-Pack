# Triad Vehicles 0.3.0

## 安装与获取

使用 Java 21、Minecraft 1.21.1 和 NeoForge。实测组合为 NeoForge 21.1.228、Superb Warfare 0.8.9.2、GeckoLib 4.7.5、Kotlin for Forge 5.10.0、Curios 9.2.0。保留 SBW 本体及前置，将 triad 的 jar 放进 mods。联机时两端安装同版。

在 SBW 创造栏查找载具箱，或通过载具装配台生产。也可以在开阔地面逐条执行下面的指令。直接召唤的载具需要自行补充能源和弹药，测试时可使用 SBW 创造弹药箱。按键以游戏中 Superb Warfare 的按键绑定为准。

```
/summon triad:kurganets_25 ~ ~1 ~
/summon triad:borsuk ~ ~1 ~
/summon triad:mi_35m ~ ~1 ~
```

| 载具 | 座位和操作 | 生命值 | 武器 |
| --- | --- | --- | --- |
| 库尔干人-25 V9 | 3+8，首座驾驶兼控炮 | 365 | 30 mm 机炮、同轴机枪、4 发反坦克导弹 |
| Borsuk V7 | 3+6，首座驾驶兼控炮 | 350 | Mk44、同轴机枪、2 发反坦克导弹 |
| 米-35M V8 | 2+8，后座驾驶，前座炮手 | 365 | 驾驶员有 40 发火箭弹和 4 发导弹，炮手有 GSh-23L 和 4 发导弹 |

机炮用 SBW 小型穿甲弹或高爆弹，步战车还可选用小型霰弹。机枪用步枪弹，导弹用中型对地导弹，火箭巢用小型火箭弹。弹药标识分别为 small_shell_ap、small_shell_he、small_shell_gs、@RifleAmmo、medium_anti_ground_missile、small_rocket。

## 设计和测试范围

库尔干人车体按 7.2 格标定，其他两辆保持原比例。履带每侧 100 节，由 SBW 左右履带相位驱动。座位按模型锚点或坐垫定位，角色隐藏以减少穿模。步战车首座使用炮塔观察视角。武器、动力和伤害参考 SBW 的 BMP-2、Bradley 和 Mi-28。导弹复用 SBW 线导实体，型号名称用于区分挂载，未模拟各自真实制导。未接入手动舱门开合。

开发客户端和集成服务端自动测试覆盖生成、模型加载、首座乘坐、行驶、起飞和各武器生成投射物。测试通过接口装弹开火，未覆盖双人协作、独立服务器、完整生存合成流程和水上行驶。

## 源码

使用 JDK 21。将 SBW 本体放在 libs/superbwarfare-0.8.9.2.jar，从其 META-INF/jarjar 中提取 simplebedrockmodel-2.5.1.1-neoforge-mc1.21.1.jar 并保存为 libs/sbm.jar，执行 gradlew.bat build。后者只在编译时需要。资源已生成，无需 Blockbench 或转换脚本。

模型和贴图来自本次项目。载具数据基于 Superb Warfare 0.8.9.2，许可文本见 COPYING 和 COPYING.LESSER。附属代码使用 GPLv3。

构型参考 [米-35M](https://roe.ru/pdfs/pdf_4678.pdf)、[库尔干人-25](https://armoryatlas.org/en/vehicles/kurganets-25)、[Borsuk](https://www.gov.pl/web/ncbr/nowoczesne-rozwiazania-dla-obronnosci-i-bezpieczenstwa-za-nami-mspo-2025)。
