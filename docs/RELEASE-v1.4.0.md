# v1.4.0 — 中文表述席与体系自进化事件流（2026-12-10）

> 以下内容可直接复制到 GitHub 的 Release 编辑框（标题 + 正文）。

## 标题

```
v1.4.0 — 中文表述席与体系自进化事件流
```

## 正文

本次同步源项目 2026-12-03／12-09 的体系侧补丁。**默认流程与安装方式不变**，只增加两项可选能力。

### 亮点

- **按需中文表述席 `prose-auditor`** — 不是第六个常设席位。措辞批必跑，结构落文后与投稿前加跑；只诊断、不落字、不裁决。查三类缝：语言缝（主语、指代、连接词）、概念缝（术语先用后定义、同义漂移、层级错位）、论证缝（缺前提、结论超出前文、相关升格因果）。硬判据 PA1–PA9，软判据 M1–M3；软判据单独命中最高 P2。产出 `reports/_raw/mas/r<N>_<date>/prose.md`，由主控落盘。
- **中文表述体检参考** — 新增 `prose_humanizer.md`：句子层（主语、动词、情态、长句）、指代与衔接层、术语与分寸层、自创概念管理。只作对照，不作证据。
- **体系自进化事件流** — 新增 `scripts/evolve.py` 与 `docs/evolve/events.jsonl`。把返工、驳回、闸门失败记成结构化事件（`add`／`ingest`），按「同一坑第二次出现」聚合出候选清单（`report`／`round`），并校验事件文件（`check`）。它只给 `survey-ops` §15 与 `survey-writing` §14 供料：只产候选，不改条文，不自动应用；`accepted` 不等于已修复，自测批次默认不入流。
- **安装与验收同步** — 安装脚本新增表述席参考、事件流指南、`evolve.py`，并创建空的 `docs/evolve/events.jsonl`（不覆盖已有事件）；自检新增第 4.5 步（PA1 召回／软判据误报／越界／边界）。

### 升级影响

- 无破坏性变更；已装好的项目直接拉取更新即可。
- 表述席与事件流都是**按需能力**：不建表述席、不记事件时，原有五席流程与两卷判据照常运行。
- 已存在的 `docs/task_cards/*` 与 `docs/evolve/events.jsonl` 不会被覆盖；需要新模板时手动对比。
- 完整历史见 [CHANGELOG.md](https://github.com/hsm-lnx/survey-writing-skill/blob/main/CHANGELOG.md)。

### 安装

Windows（在仓库目录里打开 PowerShell）：

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1 -ProjectRoot D:\my_survey -AutoInstall -MultiAgent
```

macOS / Linux：

```bash
bash install.sh ~/my_survey --auto-install --multi-agent
```

装好后：

1. 按 `docs/task_cards/mas_selftest.md` 第 4.5 步验收表述席；
2. 跑 `python scripts/evolve.py check` 确认事件流可用；
3. 之后每轮回执、每次返工，用 `python scripts/evolve.py add …` 记一条即可。

### 反馈

用法问题、条文争议、脚本 bug 都欢迎提 Issue；完整用法见 [README](https://github.com/hsm-lnx/survey-writing-skill#readme)。
