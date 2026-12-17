# Triad Vehicles 0.4.1

## 从 0.4.0 更新

退出游戏，移走旧版 JAR，换入 0.4.1。模组和实体 ID 保持不变。

- 两辆步战车沿炮口方向显示动态准星，不补偿下坠。炮弹物理参数不变。
- 库尔干人内饰跟随车体后坐，驾驶员与车长舱盖向外开启，跳板放下时尾门保持闭合。
- 三辆载具共 30 个座位恢复乘员显示，保留快捷栏和手持物限制。调整人物渲染比例与坐垫高度。第一人称和放大瞄准仍沿用原版游戏与 SBW 的本地隐藏规则。

## 从 0.3.0 更新

先退出游戏，将旧版 triad JAR 移出 mods，再放入本版。联机请同步更新。建议先备份存档。米-35M 合并了两个导弹仓，旧机体未迁移武器官独立弹仓的余弹，建议先回收弹药，再用新机体测试。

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
| 米-35M V8 | 2+8，后座驾驶，前座炮手 | 365 | 驾驶员控制 40 发火箭弹，武器官控制 GSh-23L，两席共用 8 发导弹 |

机炮用 SBW 小型穿甲弹或高爆弹，步战车还可选用小型霰弹。机枪用步枪弹，导弹用中型对地导弹，火箭巢用小型火箭弹。弹药标识分别为 small_shell_ap、small_shell_he、small_shell_gs、@RifleAmmo、medium_anti_ground_missile、small_rocket。

## 设计和测试范围

库尔干人车体按 7.2 格标定，其他两辆保持原比例。履带每侧 100 节，由 SBW 左右履带相位驱动。座位按模型锚点或坐垫定位，步战车首座使用炮塔观察视角。武器、动力和伤害参考 SBW 的 BMP-2、Bradley 和 Mi-28。导弹复用 SBW 线导实体，型号名称用于区分挂载，未模拟各自真实制导。

## 0.4.0 功能与测试

- 首座仍兼管步战车驾驶和武器，解除了车体对视线的横向锁定。普通和放大瞄准共用炮长镜前的观察点，另两个车组座位保留舱内视角。
- 重做米-35M 的左右方向、玻璃与机炮分组。第一人称隐藏座舱玻璃层，保留窗框。武器官放大时跟随机炮，平时位于前舱。两侧挂架各四枚，导弹射速由 12 提至 40 发/分。Borsuk 机炮由 200 提至 300 发/分。
- 库尔干人清理了载员通道的内部封面和炮塔探照灯，装配成本从 1 个中型武装模块提高到 2 个。
- 全座位使用 SBW 的 BanHand 禁用手持物操作和隐藏快捷栏，保留载具自身的换座、切武器和补给功能。
- 挂载随装填数显示，打空时保留支架或火箭巢。普通及创造充电站范围内停车自动开门，离开、移动或损毁时关闭。按站点有效范围判断，无需实际输电。约 1.5 秒完成开合，可中途反向。
- 在开发客户端与集成服务端检查了双向转炮、车组换座、充电站开合、武器官放大、两席共用导弹和可见弹数。未覆盖独立服务器双人同时射击、旧存档升级、水上行驶和完整生存装配。

## 源码

使用 JDK 21。将 SBW 本体放在 libs/superbwarfare-0.8.9.2.jar，从其 META-INF/jarjar 中提取 simplebedrockmodel-2.5.1.1-neoforge-mc1.21.1.jar 并保存为 libs/sbm.jar，再从 sbm.jar 的 META-INF/jarjar 中提取 mae-1.1.4.jar 并保存为 libs/mae.jar，然后执行 gradlew.bat build。两个提取的 jar 仅在编译时需要。资源已生成，无需 Blockbench 或转换脚本。

模型和贴图来自本次项目。载具数据基于 Superb Warfare 0.8.9.2，许可文本见 COPYING 和 COPYING.LESSER。附属代码使用 GPLv3。

构型参考 [米-35M](https://roe.ru/pdfs/pdf_4678.pdf)、[库尔干人-25](https://armoryatlas.org/en/vehicles/kurganets-25)、[Borsuk](https://www.gov.pl/web/ncbr/nowoczesne-rozwiazania-dla-obronnosci-i-bezpieczenstwa-za-nami-mspo-2025)。
