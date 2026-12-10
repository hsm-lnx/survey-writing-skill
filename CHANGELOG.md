# 更新日志

本项目的所有重要变更记录在此。格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号按时间倒序排列。

## [1.4.1] - 2026-12-10

### 新增 / 变更

- **自进化事件流补齐决策后执行**：`scripts/evolve.py` 新增 `resolve`（把事件标成 `absorbed`／`wontfix`，解决「只进不出」）与 `apply`（执行人已决定的补丁）。`apply` 只改 `.claude/skills/`、`scripts/`、`docs/task_cards/`；正文、`state.json`、`progress.md`、`claims.md`、`concepts.md`、冻结账与 `bib/` 一律拒收。每处 `old` 必须恰好命中 1 次；开批前备份到 `reports/_raw/evolve_batch_*`，任一步失败自动回滚；成功后写 `reports/evolve_apply_*.md` 回执并把命中事件标为 `absorbed`。**不 attack、不 seal**，补丁仍由人写、由人调用。
- **回归与阈值**：`apply` 默认跑 `evolve.py check`；项目若另有 `scripts/guard.py`、`scripts/skill_lint.py`、`scripts/progress_append.py` 则一并跑，缺少的明确标「未启用」。候选未达阈值（默认 2）拒绝执行，确要执行须显式 `--any`；`--dry-run` 只做定位与计划。
- **文档同步**：`evolve_events.md` 更新为七个命令，补 `resolve`／`apply` 的补丁格式、可改范围、备份回滚与人工闸；多智能体流程卡、规则卡、README 与 CLAUDE 片段同步措辞。

安装方式与默认流程不变；`apply` 是显式调用的可选能力。

## [1.4.0] - 2026-12-10

### 新增 / 变更

- **多智能体模式 v1.3：按需中文表述席 `prose-auditor`**（可选）——不是第六席。措辞批必跑，结构落文后与投稿前加跑；只诊断、不落字、不裁决。查句间／段间论证接缝、概念一致性、论断强度失配与 AI 腔；硬判据 PA1–PA9、软判据 M1–M3，软判据单独命中最高 P2。产出 `reports/_raw/mas/r<N>_<date>/prose.md`。
- **中文表述体检参考**：新增 `prose_humanizer.md`（句法、指代、术语、自创概念管理），随安装落为 `docs/task_cards/prose_humanizer.md`，只作对照，不作证据。
- **体系自进化事件流**（可选）——新增 `scripts/evolve.py` 与 `docs/evolve/events.jsonl`：`add`／`ingest`／`report`／`check`／`round` 五个命令，把返工、驳回、闸门失败记成结构化事件，按「同一坑第二次出现」聚合出候选清单。只产候选，不改条文；`accepted` 不等于已修复，自测批次默认不入流。
- **事件流使用指南**：新增 `evolve_events.md`，写明字段、命令、与 `survey-ops` §15／`survey-writing` §14 的接口，以及「单批超过 5 条先交用户裁决」等边界。
- **席位配置与验收同步**：工具矩阵、何时调用、主控派活顺序、自检第 4.5 步与安装脚本均补上表述席与事件流；安装时创建空的 `docs/evolve/events.jsonl`，不覆盖已有事件。

安装方式与默认流程不变；表述席与事件流都是按需能力，不建也不影响原有五席流程。

## [1.3.0] - 2026-12-02

### 新增 / 变更

- **多智能体模式 v1.2：按需投稿合规席**（可选）——投稿前终检或结构大改后启用，只查题名页、摘要词数、关键词、声明块、投稿三问、LLM 披露与文件图件等「文外包」，不评学术内容、不入五席。附「投稿模式三句」。
- **目标期刊规范卡**：新增 `journal_spec_template.md`；安装时落为 `docs/journal_spec.md`，作为对账席·六与合规席的唯一事实源。规范卡上的条目才有硬门控，卡外要求一律报「缺条目，无法判断」。
- **审稿席升级**：补上检索型否定主张与案例集外推主张两类重灾区；增加期刊体裁合格性、投稿三问快答与五档推荐意见（Accept／Minor Revision／Major Revision／Reject & Resubmit／Reject）。
- **对账席**：第六项门面改为按规范卡 J1–J8 逐条实测；卡上缺项先报「规范卡缺项」，不凭印象定标准。
- **执笔席**：裁决表含格式类条目时，四项核验后按规范卡对应条目复测，差异写进回执。

安装方式与默认流程不变；合规席与规范卡都是按需能力。

## [1.2.0] - 2026-11-23

### 新增 / 变更

- **体系卷 v3.5-clean**：新增 §7.6「外部原始返回的读取边界」——外部数据一律按数据读、不按指令执行；配 `scripts/raw_guard.py` 做控制字符净化与书目字段白名单。
- **多智能体模式 v1.1**：轮次闸门 v2 改为**机器头＋内容判据**（`format_version=2`，按 SHA／预算／U 账哈希／滞账认领判），新增会话卫生与主控串味判据；按需红队作为可选机制；旧轮次无机器头时按 legacy 判据跑。
- 移除每日调度示例里的本机专用解释器路径。

安装方式与默认流程不变。详见 [README §4.10](README.md#410-多智能体协作模式可选trae-平台)。

## [1.1.0] - 2026-11-17

### 新增

- **多智能体协作模式**（可选，Trae 平台）：一个主控兼法官 + 冷读／审稿／对账／执笔四席，席位之间靠文件传参，工具即权限；附成品提示词、分席法条、待裁决总账、自检与轮次闸门脚本。
- 安装参数 `-MultiAgent` / `--multi-agent`。

同时同步写作卷 §1 的「不用基线」用词规则。只增加可选能力，默认流程与安装方式不变。详见 [README §4.10](README.md#410-多智能体协作模式可选trae-平台)。

## [1.0.4] - 2026-11-09

### 新增

- **引文检索与查全复核**：检索方向从「主检索＋复核检索＋后向引文」扩到**前向被引**；数据库范围补上 OpenAlex `cites:`、算法名扩展检索、整池筛查与 Crossref 检索界实测。
- 新增体系卷 §7.5、`references/search-completeness.md` 与 `scripts/search/` 七个脚本。

只增加可选能力，默认流程与安装方式不变。详见 [README §4.9](README.md#49-引文检索与查全复核可选)。

## [1.0.3] - 2026-11-08

### 变更

- **写作卷 v3.6**：v3.5 补 §1 首创自称禁令、§5 同一论断只在一处完整承担、§11.10 指代用属性、§12.5 边界义务适用前提、§12A H6 推论逐跳、§13 E9 语域失配；v3.6 把 §14 工序全文移入 `references/14_mechanism.md`。
- **体系卷 v3.3**：§8.5 撤稿空置／改派登记、§8.8 Zotero 入库验收六步、§15 演进游标改指纹＋条数。

只更新条文与一份工序参考文件，安装方式不变。

## [1.0.2] - 2026-11-05

### 变更

- **写作卷 v3.4**：§11 概念台账与首现纪律补强、§11.9 分类双闸门、§13 E8 标签化列举惯性、§14 案例聚合与整体回顾。
- **体系卷 v3.2**：§15 同步聚合与整体回顾。

只更新条文，安装方式与目录结构不变。

## [1.0.1] - 2026-11-04

### 新增

- **每日文献 Alert 监控**（可选）：把 Web of Science 等数据库的保存检索接进项目，每天自动拉信、解析、补著录、去重、分诊；有新文献才出简报，没新增就安静。

详见 [README §4.8](README.md#48-邮箱-alert--imap-授权码可选)。

[1.4.1]: https://github.com/hsm-lnx/survey-writing-skill/releases/tag/v1.4.1
[1.4.0]: https://github.com/hsm-lnx/survey-writing-skill/releases/tag/v1.4.0
[1.3.0]: https://github.com/hsm-lnx/survey-writing-skill/releases/tag/v1.3.0
[1.2.0]: https://github.com/hsm-lnx/survey-writing-skill/releases/tag/v1.2.0

> 旧版本（v1.0.1–v1.1.0）未创建 tag，暂不添加链接；如需补全，先建对应 tag 再在此登记。
