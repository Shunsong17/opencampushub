# OpenCampus Hub

校园服务插件平台：一个统一的命令行入口，加上通过 Java SPI 接入的校园服务插件。数据来自本地 CSV，不连接真实教务系统。

- 仓库：<https://github.com/Shunsong17/opencampushub>
- 系统设计文档：[docs/OpenCampusHub.docx](docs/OpenCampusHub.docx)
- 公共契约补充：[docs/api-contract.md](docs/api-contract.md)
- 许可证：[LICENSE](LICENSE)（MIT）
- 发行物：`release/opencampus-hub-0.1.0.zip`（仓库外），SHA-256 与复验记录见 `release/RELEASE.md`

## 用户、场景与范围

**用户**：在校学生（查课表、查馆藏、查食堂菜单、查讲座、看公告）、教职工与辅导员（查课程安排和公告）、课程验收者（用可重复的命令核对功能与错误行为）。

**核心场景**：学生在终端启动 OpenCampus Hub，查看已启用的服务目录，选择课程查询并输入课程名，得到时间、地点与教师；把新的插件 JAR 放进插件目录并启用后，同一个入口就能查询图书、食堂或活动，而核心源码没有改动。

**输入 → 处理 → 输出**：命令行参数或菜单输入 → 核心加载配置与插件、按服务 ID 调度 → 扩展插件读取自己的 CSV 并过滤 → 核心校验结果契约 → 命令行按中文字段标签输出；失败时输出统一错误码与提示，不显示堆栈。

**已实现的基础能力与扩展能力**：

| 能力 | 形态 | 服务 ID | 默认状态 |
|---|---|---|---|
| 公告查询 | 核心内置 | `announcement_query` | 启用 |
| 课程查询 | 独立插件 | `course_query` | 禁用 |
| 图书查询 | 独立插件 | `library_query` | 禁用 |
| 食堂查询 | 独立插件 | `canteen_query` | 禁用 |
| 活动查询 | 独立插件 | `activity_query` | 禁用 |

公告服务默认启用，不依赖插件目录；四个查询插件需要构建 JAR、放入插件目录并在配置中启用。

**明确不做**：登录与权限、真实教务/图书馆/一卡通接口、数据库、Web 与移动端、插件市场、热加载、跨进程插件、多版本兼容框架。

## 快速开始

**环境**：JDK 17 及以上（编译目标 `release 17`）、Maven 3.9 及以上。CI 在 Temurin JDK 17 上执行完整 `clean verify`；本机验证使用 JDK 25.0.4.1 + Maven 3.9.16。以下命令均在**仓库根目录**执行。

构建并运行全部测试：

```bash
mvn clean verify
```

预期输出 `BUILD SUCCESS`，8 个 reactor 模块，**167 项测试**通过，Checkstyle 0 违规。

准备插件目录与本地配置（运行产物，不入库）：

```powershell
.\scripts\prepare-plugins.ps1
.\scripts\run.ps1 list
```

`prepare-plugins.ps1` 把四个插件 JAR 复制到 `plugins/`，`run.ps1` 把 `list` / `query` 简写转换为 `Main` 的 `--list` / `--query` / `--config` 选项。若本机执行策略阻止脚本，可对单次进程放行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\run.ps1 list
```

不使用脚本时，直接调用 Java（Windows 用 `;` 分隔 classpath，macOS/Linux 用 `:`）：

```bash
java -cp "campus-core/target/campus-core-0.1.0-SNAPSHOT.jar;campus-api/target/campus-api-0.1.0-SNAPSHOT.jar" com.opencampus.core.Main
```

五组可直接复现的查询（公告无需插件）：

```powershell
.\scripts\run.ps1 list
.\scripts\run.ps1 query announcement_query "keyword=图书馆"
.\scripts\run.ps1 query library_query "name=Java"
.\scripts\run.ps1 query canteen_query "date=2026-11-25" "meal=午餐"
.\scripts\run.ps1 query activity_query "category=讲座" "date=2026-11-25"
```

`course_query name=软件` 的实际输出：

```text
查询完成，共找到 1 条记录

[1] 软件工程
编号：C001
教师：张老师
时间：周三 08:00-09:35
地点：A201
```

**命令行选项**：

| 选项 | 作用 |
|---|---|
| 无选项 | 启动交互式菜单 |
| `--list` | 列出已启用的服务后退出 |
| `--query <服务ID> [参数=值 ...]` | 执行一次查询后退出 |
| `--config <文件>` | 指定配置文件；默认取工作目录 `plugins.properties`，没有则用内置默认值 |
| `-h` / `--help` | 用法说明 |

退出码：`0` 正常；`1` 配置无法加载；`2` 参数用法错误。查询本身失败（参数错误、服务禁用）不算进程失败，错误体现在输出文本中。

Windows 中文控制台若出现乱码，先执行 `chcp 65001`；用管道重定向输出时加 `-Dstdout.encoding=UTF-8`。

## 核心与扩展

| 模块 | 作用 | 编译期依赖 |
|---|---|---|
| `campus-api` | 公共契约：服务接口、元信息、请求、结果、错误码 | 无 |
| `campus-core` | 注册中心、调度器、插件加载、内置公告、配置、CLI、展示 | `campus-api` |
| `course-plugin` / `library-plugin` / `canteen-plugin` / `activity-plugin` | 四个可独立构建的查询扩展 | 仅 `campus-api` |
| `integration-tests` | 真实 JAR + 真实核心 + CLI 的跨模块测试 | `campus-api`、`campus-core`（test） |
| `scripts/` | 发行包构建、插件准备、运行快捷方式 | 无 |

架构、模块职责、扩展契约与关键流程见 [docs/OpenCampusHub.docx](docs/OpenCampusHub.docx)；契约细节见 [docs/api-contract.md](docs/api-contract.md)。核心与扩展的边界是：**扩展只依赖 `campus-api`，核心在编译期不依赖任何插件**。

### 独立构建与接入（不改核心源码）

1. 独立构建插件，例如 `mvn -pl library-plugin -am clean package` → `library-plugin/target/library-plugin-0.1.0-SNAPSHOT.jar`。
2. 把 JAR 放入 `plugins.directory`（默认 `plugins/`）。
3. 在 `plugins.properties` 中写 `library_query.enabled=true`。
4. 重启程序（本项目不做热加载），`--list` 出现 `library_query（图书查询）`，随后可 `--query library_query name=Java`。

原理：启动时扫描插件目录 → `URLClassLoader` 加载 JAR（父加载器为核心类加载器）→ `ServiceLoader` 读取 `META-INF/services/com.opencampus.api.CampusService` → 实例化并注册到 `ServiceRegistry` → `ServiceDispatcher` 按服务 ID 调用。核心没有 `if (course)` 之类的分支，启用状态由配置注入调度器，插件自身不读配置。内置公告走同一注册与调度路径，只是不经过插件目录。

**禁用与失败**：配置中禁用后服务不出现在目录中，按 ID 调用返回 `SERVICE_DISABLED`；JAR 缺失返回 `SERVICE_NOT_FOUND`；JAR 损坏、SPI 指向缺失类或主版本不符只记录一条诊断，其他插件继续加载；插件抛异常或返回违约结果统一转为 `PLUGIN_EXECUTION_FAILED`。

**“核心源码未改”的核验方法**：核心模块的 `pom.xml` 不依赖任何插件模块；`PluginIntegrationTest` 扫描核心源码断言没有插件包名/类名；`PluginsIT` 用四个真实 JAR 走同一套加载路径完成查询。

### 配置项 `plugins.properties`

| 键 | 默认 | 说明 |
|---|---|---|
| `announcement.enabled` | `true` | 内置公告开关（也可写 `announcement_query.enabled`） |
| `course_query.enabled` | `false` | 课程插件开关 |
| `library_query.enabled` | `false` | 图书插件开关 |
| `canteen_query.enabled` | `false` | 食堂插件开关 |
| `activity_query.enabled` | `false` | 活动插件开关 |
| `plugins.directory` | `plugins` | 插件 JAR 目录，相对路径以配置文件所在目录为基准 |

- 只有显式写成 `true` 才算启用；未配置、拼错或值不是 `true/false` 都按禁用处理，并在启动诊断中提示，不会导致启动失败。
- 修改配置或增删插件后必须重启。
- Windows 绝对路径请写成正斜杠（`C:/apps/plugins`），properties 会把反斜杠当转义符；加载器检测到异常字符会给出警告。
- 文件按 UTF-8 读取并去除 BOM，否则第一个键名会带上不可见字符而失效。

## 测试与检查

| 测试类 | 数量 | 覆盖 |
|---|---:|---|
| `ServiceRegistryTest` | 13 | 注册、查找、注销、重复 ID、元信息校验、版本兼容 |
| `ServiceDispatcherTest` | 15 | 未知服务、禁用、元信息不一致、插件异常、结果契约 |
| `PluginLoaderTest` | 6 | 空目录、真实 JAR 发现、坏插件隔离、损坏 JAR、重复关闭 |
| `CommandLineAppTest` | 9 | 菜单、非法选项、EOF、目录只显示启用服务、参数输入、错误展示 |
| `PluginConfigTest` | 7 | 启禁用、相对/绝对目录、非法布尔值、别名、BOM/反斜杠防御 |
| `ResultPrinterTest` | 6 | 条目/字段标签、未知字段、错误码、null 字段容错、目录渲染 |
| `AnnouncementServiceTest` | 35 | 关键词、分类、交集、空条件、无匹配、错误参数、CSV 引号/日期/坏行、流关闭 |
| `AnnouncementIntegrationTest` | 3 | 公告注册、调度及统一结果/错误契约 |
| `MainBuiltinServiceTest` | 5 | 公告在 CLI 目录与查询中可用、配置别名生效、禁用时隐藏并返回 `SERVICE_DISABLED` |
| `CourseServiceTest` / `CourseSpiTest` / `CourseJarIT` | 24 + 1 + 1 | 查询与边界、SPI 发现、隔离类加载器 |
| `LibraryDataTest` / `LibraryServiceTest` | 4 + 5 | 数据校验、查询语义 |
| `CanteenDataTest` / `CanteenServiceTest` | 6 + 5 | 数据校验、查询语义 |
| `ActivityDataTest` / `ActivityServiceTest` | 5 + 5 | 数据校验、查询语义 |
| `PluginIntegrationTest` / `PluginsIT` | 6 + 6 | 四 JAR 同时加载、禁用/缺失、坏 JAR 隔离、真实 CLI |

合计 **167 项**（核心 99 + 课程 26 + 图书 9 + 食堂 11 + 活动 10 + 跨模块集成 12）。

实测（2026-12-07，仓库根目录）：

| 环境 | 命令 | 结果 |
|---|---|---|
| Windows 11、JDK 25.0.4.1、Maven 3.9.16 | `mvn -B clean verify` | 成功，8 个模块，167 项测试，Checkstyle 0 违规 |
| Ubuntu、Temurin JDK 17（GitHub Actions） | `mvn -B clean verify` | 成功（Java CI #11，见下） |

**正常、边界与失败、扩展接入分别验证什么**：正常行为核对条目与关键字段；边界/失败行为覆盖空参数、未知参数、null 值、非法日期、列数错误、重复 ID、引号未闭合、文件缺失、表头错误、服务禁用、JAR 损坏、SPI 缺失类、主版本不符、插件异常与结果违约；扩展接入由 `PluginsIT` 用四个真实 JAR 验证“放入目录即可用”，并验证禁用与缺失的差异。

**一个可使测试失败的小错误（可现场演示）**：把 `CourseService` 的星期过滤 `day.isEmpty() || course.day().equals(day)` 改为只保留 `day.isEmpty()`，执行 `mvn -pl course-plugin -am test`，25 项中 2 项失败（`CourseServiceTest.dayAndIntersection`、`CourseSpiTest.discoversServiceThroughPublicContract`，断言均为 `expected: <2> but was: <0>`）；执行 `git checkout -- course-plugin/src/main/java/com/opencampus/plugin/course/CourseService.java` 恢复后，25 项全绿。公告侧另有同类演示：反转分类匹配后 35 项中 4 项失败，恢复后通过。

**基础检查**：Checkstyle 配置在根目录 `checkstyle.xml`，绑定 `validate` 阶段，`mvn clean verify` 与 `mvn checkstyle:check` 都会执行，范围为各模块 `src/main/java`（测试源码不参与）。规则只收录误报少的项：文件末尾换行、行宽 120、Tab、行尾空白、通配/多余/未使用导入、必须写花括号、一行一条语句、空白与空行规范。当前 0 违规。

**CI**：`.github/workflows/ci.yml` 在 Ubuntu + Temurin JDK 17 上执行 `mvn -B clean verify` 并上传测试报告。记录中 `6f504bc` 的一次运行（Java CI #11）成功，耗时约 23 秒：<https://github.com/Shunsong17/opencampushub/actions/runs/47768263287>。之后又有 `06c16b3`、`bc65954`、`c9f1508` 三个提交，以 Actions 页面最新一次绿色运行为准；README 不重复声明未经验证的运行。

**发布**：`scripts/build-release.ps1` 执行 `mvn clean verify` → 组装 `lib/`、`plugins/`（四个插件）、`plugins.properties`、启动脚本 → 打 ZIP → 解压到临时目录实际启动 `--list`、核对 5 个服务并执行公告与课程查询 → 计算 SHA-256 → 在**仓库外** `release/RELEASE.md` 记录版本、Commit、测试数、哈希与复验输出。发行物位于 `release/opencampus-hub-0.1.0.zip`，解压后运行 `run.bat`（或 `sh run.sh`）即可启动，默认启用公告与四个插件；SHA-256、复验命令与输出见同目录 `RELEASE.md`。发布结论以该文件为准：CI 与解压复验同时通过才记 `RELEASE`，否则记 `HOLD`。

## 协作与贡献入口

- 问题记录在 GitHub Issues；功能走 `feat/<主题>` 分支，修复走 `fix/<主题>`；提交信息为 `类型(范围): 简述`，一个提交只做一件事。
- 主要改动经过“问题描述 → 分支 → PR → 至少一名其他成员审查 → 修改或有依据的回应 → 合并”，合并前 `mvn clean verify` 必须通过。合并由提交者执行，组长确认审查意见已处理。
- 平台不可用时使用本地分支审查，并在下节记录被审查提交、审查人、具体意见、作者回应、更新后的提交与结论，不以 AI 生成文本冒充他人审查。

**代表性 PR 与审查**：

| 对象 | 形式 | 审查人 | 结论 |
|---|---|---|---|
| 课程插件 `3e94c43` | PR #1 | 胡城玮 | 9 条意见，已回应/待确认 |
| 调度器加固 `afdb217` | PR #3 | 小组 | 已合并 |
| 公告服务 `5b4aea7` | PR #4 | 吴诗祺 | 9 条意见，有条件通过 |
| 空条件契约 `4a830c2` | [PR #5](https://github.com/Shunsong17/opencampushub/pull/5) | 王湛阳 | 已提交 Approve 并合并；具体技术意见待补 |
| 公告接入 `99c0e72` | 直接提交 | 吴诗祺（意见已闭环） | 已合并 |
| 四插件发行脚本 `06c16b3`、`bc65954` | 直接提交 | 小组自检 | 已合并，tag `v0.1.0` 指向 `bc65954` |
| 交付标记 `c9f1508` | 直接提交 | 小组自检 | 已合并 |

详细意见与处理：

**A 审查 C（`3e94c43`，9 条）**

1. 插件 README 验证数字过期（36 → 38），已更新，C 确认即可。
2. 拒绝未知参数在契约中无依据 —— 已在 `docs/api-contract.md` 明确“插件可拒绝或忽略，须在自身 README 声明”。
3. 插件自校验 `serviceId` 与核心职责重复 —— 核心已补校验（PR #3），插件保留防御校验即可。
4. `NO_MATCH` 无使用场景 —— 已在契约中标注“暂不使用”。
5. 资源 `/courses.csv` 位于 JAR 根，父加载器优先可能撞名，建议改包内路径。
6. 只捕获 `IOException`，`RuntimeException` 会中断整批插件加载。
7. `invalid()` 回填 `SERVICE_ID`，应回填请求中的 serviceId。
8. 缺参数值为 `null` 的测试用例。
9. 参数校验优先于数据错误 —— 已在契约中写明优先级。

**D 审查 B（`5b4aea7`，9 条）**

复核方式：把 `origin/feat/role-b-announcement-service` 检出到临时 worktree 只读审查，故障注入在临时副本执行，仓库与 B 的分支未改动。实测：B 分支 98 项通过；合并 `main` 后 126 项通过、Checkstyle 0 违规；合并仅 `README.md` 冲突。

1. **P0** 公告服务未在 `Main.registerBuiltinServices` 注册，合并后 `--list` 不显示公告。**已由 `99c0e72` 解决**：注册 `announcement_query`，默认启用，并新增 `MainBuiltinServiceTest` 5 项 CLI 级测试。
2. **P0** B 基于旧版修改 `README.md`，与 main 的唯一冲突即此文件，且会覆盖 D 的更新；请 rebase 后只保留公告增量。
3. **P1** 空条件语义依赖独立契约分支 `4a830c2`，合并顺序需先合契约分支或引用该条款。**已由 PR #5 合入契约文档**。
4. **P1** `campus-core/README.md` 的“98 项”是基线数字，合并后为 126 项，建议改为“基线 + 合并后”。
5. **P2** `/announcements.csv` 位于 JAR 根，建议改包内路径（与 C 的第 5 条一并处理）。
6. **P2** `invalid()` 在 `request == null` 时回填 `null` serviceId，建议在 README 注明。
7. **P2** 部分测试断言依赖样例数据具体内容，建议注明；格式类测试已用注入方式，设计合理。
8. **P2** 可选补 `category` 大小写敏感性、未知参数与数据失败组合两条测试。
9. **P2** 命名风格与 A 不一致（团队未统一，不阻塞）；`AnnouncementIntegrationTest` 由 surefire 执行，注意与 failsafe 规则区分。

**B 审查 A（`4a830c2`，PR #5，2026-11-25）**

- 审查人：B 王湛阳（GitHub：`haimian-code`）。
- 审查对象：A 胡城玮（GitHub：`xinuanmeiyouwanan`）提交的公共契约补充文档 `docs/api-contract.md`；被审查 Commit 为 `4a830c2ccd67a97361439f12f86ca4fbb1a0a20c`。
- 记录来源：[PR #5 的审查与合并记录](https://github.com/Shunsong17/opencampushub/pull/5)。

本次文档变更涉及两项接口行为约定：

1. **空条件语义**：公告服务已在元信息中声明空条件列出全部公告，因此返回全部条目；课程查询未声明支持空条件，仍返回 `INVALID_PARAMETER`。新增服务支持空条件时，需同时声明元信息并补充测试。
2. **错误结果的 serviceId**：服务返回失败时应保留请求中的 serviceId，便于定位错误请求；文档同时记录课程插件尚需对齐此约定。

**实际意见与处理**：B 在 2026-11-25 提交了 Approve，并留言“文档修改，允许提交”。该 PR 随后由 B 合并到 `main`，合并 Commit 为 `3fe52a3`，保留原文档提交 `4a830c2`；平台未记录 B 要求修改后的新增提交。

**审查结论**：文档变更已批准并合并。现有记录为概括性批准，具体技术审查意见、作者逐项回应及修改后复核记录仍待补充；本次整理依据平台记录与 Git 差异，未重新执行构建或测试。

**C 审查 D 职责范围（2026-12-07，本地审查，AI 辅助）**

- 审查人：C 翁政杰（GitHub：`wzj-66`）。
- 审查对象：D 职责范围内的 CLI、配置加载、插件集成测试、CI 与发布流程；按文件职责审查，不将所有修改归为 D 个人提交。
- 版本范围：审查时本地 HEAD 为 `a0d77688914e36bff0baa8c96a195b3af03a9859`，同时包含暂存区及工作区中的未提交合并结果；不能视为只审查该 Commit。`plugins.properties` 当时仍为 `UU` 冲突状态。
- 核验方式：阅读实现、测试和发布脚本，对照四人实施方案；尝试执行 `mvn -B verify`，下载 Checkstyle 插件时出现 `Permission denied: getsockopt`，测试未执行。本次未核验远端 CI、Word 文档内容或实际发行包启动。

| 优先级 | 具体意见及影响 | 建议处理 | 回应、更新 Commit 与复核状态 |
|---|---|---|---|
| P1 | `plugins.properties` 保留冲突标记，一侧将 `true` 写为 `ture`；配置可能被读取但不代表合并正确。这是当前合并状态问题，不直接归责于 D。 | 解决冲突，明确服务启用值，再验证目录与查询。 | 待处理；尚无回应或修复 Commit，未复核。 |
| P1 | `scripts/build-release.ps1` 在 `-SkipBuild` 下仍固定写入构建、测试和 Checkstyle 成功；CI 成功描述没有本次实时核验依据。 | 区分本次执行、历史报告和未验证状态；未经核验不自动声明 `RELEASE`。 | 待处理；尚无回应或修复 Commit，未复核。 |
| P2 | 生成的 `run.bat`、`run.sh` 仅固定 classpath，没有固定配置路径或工作目录；从发行目录之外启动可能加载错误配置。现有复验直接运行 Java，未覆盖脚本入口。 | 显式传入发行目录的 `--config`，补充从其他目录调用启动脚本的验证。 | 待处理；尚无回应或修复 Commit，未复核。 |
| P2 | 解压复验异常会直接终止，后续 `RELEASE.md` 不会生成；输出目录已有旧记录时，可能出现新 ZIP 配旧记录。 | 失败时写入本次 `HOLD`、失败原因和对应制品信息，并返回失败。 | 待处理；尚无回应或修复 Commit，未复核。 |

审查结论：已有 CLI、配置、真实插件 JAR 的 SPI 集成测试、公告接入测试及 CI/发布流程等实质产出；上述问题处理并复核前，暂缓验收。本记录是本地审查意见，不代表平台 PR 审批、测试通过或修复闭环。后续需补充被审查者回应、修复 Commit 和 C 的复核结论。

**待补**：B 对 A 的 PR #5 批准与合并记录已补充，具体技术意见、作者回应及修改后复核记录仍待补齐；C 已补充上述审查意见，处理与复核仍待闭环。

## 成员贡献与 AI 核验

| 姓名/学号 | 本人实质改动及 Commit/PR | 审查他人的改动及结果 | 关键决策与 AI 核验 |
|---|---|---|---|
| A 胡城玮<br>2024302111372 | `campus-api` 8 个契约类型；`ServiceRegistry`、`ServiceDispatcher`、`PluginLoader`；核心基础 34 项测试；`docs/api-contract.md`；公告接入 `99c0e72`（`MainBuiltinServiceTest` 5 项）；MIT 许可证；四插件发行脚本与 CI 记录 `06c16b3`、`bc65954`、交付标记 `c9f1508`，tag `v0.1.0`。`363870c`…`014713a` 经本地合并进入 `main`；调度器加固 `afdb217`（PR #3） | 审查 C 的 `3e94c43`，提出 9 条契约与错误映射意见 | AI 辅助整理契约文档与测试。关键建议：把“未知参数策略”“空条件语义”“结果契约”写入契约而非硬编码进核心——已采用。核验方式：本地 `clean verify` + 逐条核对测试断言，结论以构建输出为准 |
| B 王湛阳<br>2024302111396 | 公告模型、CSV 加载器、查询服务、5 条样例、35 项单元测试 + 3 项集成测试、`campus-core/README.md`。`5b4aea7`（PR #4） | 审查 A 的契约文档 `4a830c2`（[PR #5](https://github.com/Shunsong17/opencampushub/pull/5)），提交 Approve 并合并；具体技术意见及修改复核记录待补，详见上方记录 | AI 辅助实现与测试。关键建议：空条件返回全部公告并在元信息中声明——已采用并由契约分支 `4a830c2` 裁定。核验方式：35 项测试 + 故障注入（4 项失败）+ D 的独立复核；语义仍需本人最终确认 |
| C 翁政杰<br>2024302111359 | `course-plugin`（`3e94c43`，PR #1）；`library-plugin`、`canteen-plugin`、`activity-plugin`；`PluginsIT`、`prepare-plugins.ps1`、`run.ps1`；多插件与 CLI 合并适配（`4af7351`、`9352043`） | 审查 D 职责范围内的当前合并结果（2026-12-07），提出 4 条意见；结论暂缓验收，待回应与修复复核，详见上方本地审查记录 | AI 辅助实现插件与合并。关键建议：四个插件共用同一契约、不复制核心逻辑——已采用。核验方式：四 JAR 同时加载的集成测试与真实 CLI 查询，合并后重跑 `clean verify` |
| D 吴诗祺<br>2024302111370 | `Main`、`CommandLineApp`、`PluginConfig`、`ResultPrinter`；`integration-tests` 6 项；Checkstyle、CI 配置、`build-release.ps1`、README；按任务书重做设计文档 `docs/OpenCampusHub.docx`。`30d62b9`…`22e4d04`、`5d32020`、`d493280` | 审查 B 的 `5b4aea7`，9 条意见，结论“有条件通过”；P0 已由 `99c0e72` 闭环 | AI 辅助实现与文档。关键建议：把启停判断做成注入调度器的 `Predicate`，插件不读配置——已采用。核验方式：88/126/167 项实测、多组 CLI 场景、故障注入、发行包解压复验、worktree 只读复核 B 分支 |

## 许可与已知限制

**许可证**：采用 MIT（见 [LICENSE](LICENSE)）。理由是教学演示项目、无专利诉求、希望被最大范围复用；若后续需要专利授权条款，可改为 Apache-2.0 并同步更新本节。

**关键依赖的许可义务**：JUnit 5.11.4（EPL-2.0，测试作用域）、Maven 官方插件（Apache-2.0，构建期）、Checkstyle 10.21.4（LGPL-2.1，构建期）。三者均不随发行物分发；发行包只包含本项目编译产物与样例数据。

**已知限制**：

1. 最近一次 CI 记录是 `6f504bc`（#11 成功）；之后的 `06c16b3`、`bc65954`、`c9f1508` 以 Actions 页面为准，README 不声称已通过。
2. 本机手动验证使用 JDK 25，JDK 17 仅由 CI 覆盖，未在本地手动复测。
3. 发行包与 `release/RELEASE.md` 需在每次交付前重跑脚本刷新；README 不重复记录 SHA-256，以该文件为准。
4. `ResultItem.fields` 只有英文字段名，CLI 用硬编码映射显示中文标签，未知插件字段原样输出；契约中暂无标签字段。
5. 系统为单进程、单用户、只读查询，无并发控制、无权限、无审计；数据为本地 CSV，不随日期自动滚动。
6. B 对 A 的 PR #5 批准记录已补充，具体技术意见、作者回应及修改后复核仍待补齐；C 对 D 职责范围的审查已记录，4 条意见尚待处理与复核闭环。
