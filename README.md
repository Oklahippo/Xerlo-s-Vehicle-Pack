# Triad Vehicles

Minecraft 1.21.1 / NeoForge 的载具附属模组，为 **Superb Warfare** 增加三台地面与空中载具：**Mi-35M**、**Kurganets-25**、**Borsuk**。

模组 id `triad`，许可证 GPL-3.0。

## 载具

| 载具 | 座位 | 生命值 | 武器 |
| --- | --- | --- | --- |
| Kurganets-25 V9 库尔干人-25 | 3 + 8，首座驾驶兼控炮 | 365 | 30mm 机炮、同轴机枪、4 发反坦克导弹 |
| Borsuk V7 獾式 | 3 + 6，首座驾驶兼控炮 | 350 | Mk44、同轴机枪、2 发反坦克导弹 |
| Mi-35M V8 米-35M | 2 + 8，后座驾驶、前座炮手 | 365 | 驾驶员 40 发火箭弹，武器官 GSh-23L，两席共用 8 发导弹 |

库尔干人车体按 7.2 格标定，其余两辆保持原比例。履带每侧 100 节，由 Superb Warfare 的左右履带相位驱动。

## 主要特性

- 模型为 Blockbench 生成的 Bedrock 几何（`geo.json`）+ 像素贴图，硬表面低模风格。
- 舱门、尾跳板、炮塔与高低机具备动画；普通与创造充电站范围内停车自动开门，离开或损毁时关闭。
- 挂载随装填数显示，打空后保留挂架或火箭巢；两席共用弹仓，可见弹数同步。
- 首座兼管驾驶与武器，机炮与同轴机枪使用按初速、重力、地形估算的动态落点准星。
- 全部座位隐藏乘员模型并禁用持物操作，避免穿模。

## 依赖

编译与运行需要下列前置（实测组合）：

| 依赖 | 版本 |
| --- | --- |
| Minecraft | 1.21.1 |
| NeoForge | 21.1.228 |
| Superb Warfare | 0.8.9.2 |
| GeckoLib | 4.7.5 |
| Kotlin for Forge | 5.10.0 |
| Curios | 9.2.0 |
| Java | 21 |

## 安装

1. 安装 NeoForge 21.1.228 与上述前置。
2. 把 `triad-<version>-mc1.21.1.jar` 放进 `mods/`。
3. 联机时客户端与服务端安装同一版本。

现成构建见 [`dist/`](dist)。

## 使用

在 Superb Warfare 的创造栏找载具箱，或通过载具装配台生产；也可直接召唤：

```
/summon triad:kurganets_25 ~ ~1 ~
/summon triad:borsuk ~ ~1 ~
/summon triad:mi_35m ~ ~1 ~
```

直接召唤的载具需要自行补充能源与弹药。机炮用 `small_shell_ap` / `small_shell_he`，步战车另可选 `small_shell_gs`；机枪用步枪弹，导弹用 `medium_anti_ground_missile`，火箭巢用 `small_rocket`。

## 从源码构建

需要 JDK 21 与 Gradle Wrapper。

第三方 jar 不随仓库分发，构建前请自行放入 `libs/`：

1. `libs/superbwarfare-0.8.9.2.jar` —— Superb Warfare 本体。
2. 从其 `META-INF/jarjar` 中提取 `simplebedrockmodel-2.5.1.1-neoforge-mc1.21.1.jar`，存为 `libs/sbm.jar`。
3. 再从 `sbm.jar` 的 `META-INF/jarjar` 中提取 `mae-1.1.4.jar`，存为 `libs/mae.jar`。

后两个仅编译期需要。

```bash
./gradlew build        # Windows: gradlew.bat build
```

产物在 `build/libs/`。资源（模型、贴图、数据）已包含在 `src/main/resources`，无需 Blockbench 或额外的转换脚本。

## 兼容与测试范围

已在开发客户端与集成服务端验证：双向转炮、车组换座、充电站开合、武器官放大、两席共用导弹与可见弹数。

**未覆盖**：独立服务器双人同时射击、旧存档升级、水上行驶、完整生存流程装配。

## 版本记录

详细变更见 [`src/main/resources/Triad.md`](src/main/resources/Triad.md)。

## 许可与致谢

- 附属代码：GPL-3.0，见 [`LICENSE`](LICENSE)。
- 载具数据基于 Superb Warfare 0.8.9.2，其许可文本见 `src/main/resources/COPYING` 与 `COPYING.LESSER`。
- 模型与贴图由本项目制作。
- 构型参考：[Mi-35M](https://roe.ru/pdfs/pdf_4678.pdf)、[Kurganets-25](https://armoryatlas.org/en/vehicles/kurganets-25)、[Borsuk](https://www.gov.pl/web/ncbr/nowoczesne-rozwiazania-dla-obronnosci-i-bezpieczenstwa-za-nami-mspo-2025)。
