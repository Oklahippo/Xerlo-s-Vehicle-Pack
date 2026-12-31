# 版本记录 / Changelog

## 0.7.2 · Forge 1.20.1 / NeoForge 1.21.1 · SBW 0.8.9.2

新增 787 工程、LY-1 和 F-35B。F-35B 可携带四枚 JDAM 和四枚 SDB2。

Added Object 787, LY-1 and the F-35B with four JDAMs and four SDB2s.

- 修复隐藏载具的取物和回收限制，以及 SDB2 在单层桥面上漏掉地面载具的问题。
- 787 工程、KF51 和库尔干人 25 的原装贴图使用裁切渲染。换装、热成像和残骸继续使用 SBW 的渲染路径。
- 挂载显示按模型档位绑定。修复运输鱼鹰和 ZBD100 重导时的差异，新增双端成品校验和隔离回归测试。

- Fixed pick-block and crowbar access to command-only vehicles. SDB2 now recognizes ground vehicles on single-block bridge decks.
- Switched stock Object 787, KF51 and Kurganets-25 hulls to cutout rendering. Skins, thermal imaging and wrecks retain SBW rendering.
- Bound stores per LOD, fixed MV-22 and ZBD100 re-export drift, and added paired artifact checks and isolated in-game tests.

## [0.7.1](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/releases/tag/v0.7.1) · Forge 1.20.1 / NeoForge 1.21.1 · SBW 0.8.9.2

新增 MV-22 运输鱼鹰和 Osprey Hawk 武装鱼鹰，均为 18 座。驾驶员按 SBW 加力键（默认左 Ctrl）切换悬停与平飞。停稳后可离座进入机舱，3 号位控制可收放的机腹 GAU-17。

调整导弹锁定和失锁逻辑，以及 ZBD100 无人机的飞行与装填。修正武装鱼鹰的灰色涂装和机身两侧穿模。

Adds the 18-seat MV-22 and Osprey Hawk. Use the SBW afterburner key (Left Ctrl by default) to switch between hover and forward flight. Dismount into the cabin when parked. Seat 3 operates the retractable GAU-17.

Updates missile lock behavior and ZBD100 drone flight and reloads. Fixes Hawk paint and hull clipping.

## [0.7.0 · MC 1.20.1 Forge](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/releases/tag/v0.7.0-mc1.20.1-forge)

- 新增三人制 KF51 黑豹，自动装弹机动画与装填进度同步。
- 科曼奇改用内置弹舱配置，保留 6 枚地狱火和机炮，修复座舱 HUD 透视。
- 调整 ZBD100 无人机部署和巡飞弹轨迹，巡飞弹改用中型对地导弹。獾式和 KF51 的长钉仅锁定地面目标。
- 全载具采用离线环境光遮蔽和共面着色，减少装甲表面的三角形色差。

- Added the three-seat KF51 Panther with an autoloader animation tied to reload progress.
- The Comanche now carries six internal Hellfires and a cannon. Fixed cockpit HUD transparency.
- Revised ZBD100 drone deployment and flight paths. Loitering munitions now use medium air-to-ground missiles. Borsuk and KF51 Spikes lock ground targets only.
- Baked ambient occlusion across the fleet and matched shading on adjacent coplanar panels.

## [0.6.2 · MC 1.20.1 Forge](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/releases/tag/v0.6.2-mc1.20.1-forge)

- 首个 1.20.1 Forge 版本。五辆载具使用 SBW 0.8.9.2。科曼奇采用新模型，增加自动起落架、弹舱和机炮动画。更新米-35M、獾式玻璃和 ZBD100 军徽。
- First Forge 1.20.1 release with five vehicles for SBW 0.8.9.2. New Comanche model with automatic landing gear, bay and gun animations. Revised Mi-35M and Borsuk glazing and ZBD100 insignia.

## 1.21.1 NeoForge

## [0.6.1](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/releases/tag/v0.6.1)

- 更正 ZBD100 名称，旧实体 ID `xvp:abd_100` 可通过别名加载。增加独立八一标识，修复车底、甲板穿模和库尔干人的格栅、侧甲与履带挡板。
- 三辆地面载具统一深蓝观察窗。米-35M 修正舷窗朝向，分开玻璃与机尾红星贴图。
- Corrected the ZBD100 name and retained the old entity ID as an alias. Added separate side insignia, fixed hull clipping and repaired the Kurganets grille, armor recesses and track guards.
- Ground vehicles now use dark blue optics. Mi-35M windows face outward and use a separate texture region from the tail stars.

- 简化库尔干人、獾式、ZBD100、米‑35M 的重复细节，保留内饰、活动舱门和挂载。三辆履带车各由 400 根履带骨骼降至 80 根。修正 ZBD100履带配色与负重轮位置。[实机对照](art/README.md#061)
- ZBD100无人机与巡飞弹仅锁定地面目标。客户端过滤航空器，服务端在发射前复核。獾式长钉的锁定规则不变。
- Simplified repeated details on the Kurganets-25, Borsuk, ZBD100 and Mi-35M. Each tracked vehicle now uses 80 track bones instead of 400. Corrected ZBD100 tread colors and wheel alignment.
- ZBD100 heavy drones and VLS munitions now lock ground targets only, with client filtering and server-side checks. Borsuk targeting is unchanged.

## 0.6.0 · 发布 / Release

新增六座 ZBD100坦克支援车，配备 40 mm 埋头弹机炮、7.62 mm 同轴机枪、六联垂发巡飞弹和两架重型无人机。四席共用制导武器，舱盖和升降平台随选弹、装填状态变化。獾式长钉改为锁定后射后不理，獾式与 ZBD100导弹可攻击空中载具。

Added the six-seat ZBD100 with a 40 mm cannon, 7.62 mm coax, six vertical-launch loitering munitions and two heavy drones. Four seats share the guided weapons. Selection and reloading operate the launch cover and drone lifts. Borsuk and ZBD100 guided missiles can engage air vehicles and fire after locking.

新增双座 RAH-66 科曼奇。两席共享反坦克和空空导弹，离地高度控制起落架、内置弹舱和机炮。暂未发布。

Added the two-seat RAH-66 Comanche with shared missile magazines and automatic gear, bay and gun deployment. Unreleased.

## 0.5.1 · 开发版 / Development

獾式双联发射箱始终保留，米-35M 改用中央十字挂架。 / Borsuk retains its twin-cell launcher and Mi-35M uses central cruciform carriers. [实机对照 / Screenshots](art/README.md)

## [0.5.0](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/tree/release/mc1.21.1-neoforge/0.5.0)

**存档不兼容 / Breaking change.** 模组、资源和实体注册统一使用 `xvp`，Java 包为 `tech.xvp`。旧实体和载具箱不会自动转换。备份世界，移除旧 JAR，客户端与服务端一起更新。

All registries and assets now use `xvp`. The Java package is `tech.xvp`. Existing vehicles and containers do not migrate automatically. Back up worlds, remove the previous JAR and update clients and servers together.

新增资源校验工具、开发交接文档和按版本归档的源码分支。 / Adds an asset checker, development notes and versioned source branches.

## [0.4.2](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/tree/release/mc1.21.1-neoforge/0.4.2)

XVP 更名，修正米-35M 舱门、导弹准星与挂架，修复两辆步战车的弹药显示。 / XVP branding, helicopter door and missile sight fixes, revised racks and visible stores.

## 早期源码归档 / Earlier source archives

以下独立快照从原始源码 ZIP 恢复。归档提交记录了原包的 SHA-256。提交日期为恢复时间。仓库初期的混合提交仍保留在主线历史中。

These independent snapshots were restored from the original source ZIPs. Their commit messages record the ZIP SHA-256 hashes. Commit dates reflect restoration. The original mixed import remains in mainline history.

- [0.4.1](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/tree/release/mc1.21.1-neoforge/0.4.1) 乘员显示、直射准星和后坐联动 / Visible passengers, direct sights and recoil hierarchy
- [0.4.0](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/tree/release/mc1.21.1-neoforge/0.4.0) 整备动画、弹药显示和共享导弹 / Servicing animations, visible stores and shared missiles
- [0.3.0](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/tree/release/mc1.21.1-neoforge/0.3.0) 三辆载具初版 / Initial three vehicles
