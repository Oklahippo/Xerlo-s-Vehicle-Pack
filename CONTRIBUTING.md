# 参与开发 / Contributing

## 分支 / Branches

| 分支 / Branch | 用途 / Purpose |
| --- | --- |
| [main](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/tree/main) | 已发布的稳定源码 / Stable release source |
| [mc/1.21.1-neoforge](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/tree/mc/1.21.1-neoforge) | Minecraft 1.21.1 · NeoForge · Java 21 |
| [mc/1.20.1-forge](https://github.com/Oklahippo/Xerlo-s-Vehicle-Pack/tree/mc/1.20.1-forge) | Minecraft 1.20.1 · Forge · Java 17 |
| `release/mc<version>-<loader>/<xvp-version>` | 每个发行版的源码快照，保持不动 / One frozen source snapshot per release |
| `feature/<topic>`, `fix/<topic>` | 从目标平台分支建立的短期分支 / Short-lived topic branches based on the target platform |

从目标平台分支新建工作分支。没有写权限时先 fork，在自己的仓库推送分支，再向上游平台分支提交 PR。

Start from the matching platform branch. If you lack write access, fork first, push to your fork and target the upstream platform branch.

```sh
git fetch origin --tags
git switch -c fix/door-animation origin/mc/1.20.1-forge
python tools/prepare_forge.py /path/to/sbw-all.jar
python tools/check_assets.py
./gradlew clean build
```

依赖与本地 JAR 路径见 [开发文档 / Developer notes](docs/DEVELOPMENT.md)。Windows 使用 `gradlew.bat`。离线构建需要已缓存的 Gradle 和对应平台依赖。请在测试世界运行 `runClient`。不要提交存档、日志、私人配置、测试入口或本地依赖。

See the [开发文档 / Developer notes](docs/DEVELOPMENT.md) for local JAR paths. Use `gradlew.bat` on Windows. Offline builds require cached Gradle and platform dependencies. Run `runClient` in a test world. Keep saves, logs, private settings, test entry points and local dependencies out of commits.

## 代码和美术 / Code and art

- Java 使用四空格缩进。公开类型用 Javadoc 概述职责。英文注释说明坐标、单位、同步边界和特殊原因。修改行为时同步更新注释。
- Use four spaces for Java. Document public types with Javadoc. Use English comments for coordinate systems, units, synchronization and surprising decisions. Update comments with behavior.
- 修改模型或动画时请提供同角度截图、测试步骤和美术来源。确认新增内容与 [代码许可](LICENSE) 和 [美术许可](ART-LICENSE.md) 相容。
- For model or animation changes, include matching screenshots, test steps and asset provenance. Check compatibility with the [code](LICENSE) and [art](ART-LICENSE.md) licenses.

合并前按 [开发交接](docs/DEVELOPMENT.md) 验证受影响的功能。PR 中说明哪些测试还没有执行。

Before merging, follow the relevant checks in the [developer notes](docs/DEVELOPMENT.md). State which checks remain untested.
