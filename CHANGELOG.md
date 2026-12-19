# 版本记录 / Changelog

## 0.6.0 · 发布 / Release

新增六座 100 式坦克支援车，配备 40 mm 埋头弹机炮、7.62 mm 同轴机枪、六联垂发巡飞弹和两架重型无人机。四席共用制导武器，舱盖和升降平台随选弹、装填状态变化。獾式长钉改为锁定后射后不理，獾式与 100 式导弹可攻击空中载具。

Added the six-seat Type 100 with a 40 mm cannon, 7.62 mm coax, six vertical-launch loitering munitions and two heavy drones. Four seats share the guided weapons. Selection and reloading operate the launch cover and drone lifts. Borsuk and Type 100 guided missiles can engage air vehicles and fire after locking.

新增双座 RAH-66 科曼奇。两席共享反坦克和空空导弹，离地高度控制起落架、内置弹舱和机炮。暂未发布。

Added the two-seat RAH-66 Comanche with shared missile magazines and automatic gear, bay and gun deployment. Unreleased.

## 0.5.1 · 开发版 / Development

獾式双联发射箱始终保留，米-35M 改用中央十字挂架。 / Borsuk retains its twin-cell launcher and Mi-35M uses central cruciform carriers. [实机对照 / Screenshots](art/README.md)

## [0.5.0](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/tree/release/0.5.0)

**存档不兼容 / Breaking change.** 模组、资源和实体注册统一使用 `xvp`，Java 包为 `tech.xvp`。旧实体和载具箱不会自动转换。备份世界，移除旧 JAR，客户端与服务端一起更新。

All registries and assets now use `xvp`. The Java package is `tech.xvp`. Existing vehicles and containers do not migrate automatically. Back up worlds, remove the previous JAR and update clients and servers together.

新增资源校验工具、开发交接文档和按版本归档的源码分支。 / Adds an asset checker, development notes and versioned source branches.

## [0.4.2](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/tree/release/0.4.2)

XVP 更名，修正米-35M 舱门、导弹准星与挂架，修复两辆步战车的弹药显示。 / XVP branding, helicopter door and missile sight fixes, revised racks and visible stores.

## 早期源码归档 / Earlier source archives

以下独立快照从原始源码 ZIP 恢复。归档提交记录了原包的 SHA-256。提交日期为恢复时间。仓库初期的混合提交仍保留在主线历史中。

These independent snapshots were restored from the original source ZIPs. Their commit messages record the ZIP SHA-256 hashes. Commit dates reflect restoration. The original mixed import remains in mainline history.

- [0.4.1](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/tree/release/0.4.1) 乘员显示、直射准星和后坐联动 / Visible passengers, direct sights and recoil hierarchy
- [0.4.0](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/tree/release/0.4.0) 整备动画、弹药显示和共享导弹 / Servicing animations, visible stores and shared missiles
- [0.3.0](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/tree/release/0.3.0) 三辆载具初版 / Initial three vehicles
