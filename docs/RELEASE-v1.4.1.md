# v1.4.1 — 自进化事件流补齐决策后执行（2026-12-10）

> 以下内容可直接复制到 GitHub 的 Release 编辑框（标题 + 正文）。

## 标题

```
v1.4.1 — 自进化事件流补齐 resolve 与 apply
```

## 正文

本次同步源项目 2026-12-10 的体系侧补丁：事件流从「只产候选」补齐到「决策后执行」。**默认流程与安装方式不变**，只增强可选能力。

### 亮点

- **`resolve`：事件出口** — 处理完的候选可以关账：`python scripts/evolve.py resolve --id <16位id> --as absorbed --note "已修"`。支持多条 `--id`，状态可标 `absorbed`／`wontfix`／`open`；不删除事件行，只补 `resolved_at` 与 `resolution`。报告的「已归档」会随之外移，解决「事件只进不出」。
- **`apply`：执行已决定的补丁** — 把「人已决定改条文」之后的机械段一次跑完：备份 → 唯一匹配改文件 → 回归 → 写回执 → 事件标 `absorbed`。**补丁仍由人写、由人调用**，脚本不判断该不该改。
- **安全边界** — 只允许改 `.claude/skills/`、`scripts/`、`docs/task_cards/`；正文、`state.json`、`progress.md`、`claims.md`、`concepts.md`、冻结账与 `bib/` 一律拒收。每处 `old` 必须在文件里**恰好命中 1 次**，兼容 CRLF／LF 并保持原行尾；开批前备份到 `reports/_raw/evolve_batch_*`，任一步失败自动回滚。
- **回归与阈值** — 默认跑 `evolve.py check`；项目若另有 `scripts/guard.py`、`scripts/skill_lint.py`、`scripts/progress_append.py` 则一并跑，缺少的明确标「未启用」，不冒充 PASS。候选未达阈值（默认 2）拒绝执行，确要执行须显式 `--any`；`--dry-run` 只做定位与计划，不写文件、不建批次。
- **两道人工闸保留** — `apply` 不跑破坏席、不 seal，也不动正文与三本账；这些仍由人和独立回执完成。

### 升级影响

- 无破坏性变更；已装好的项目直接拉取更新即可。
- `resolve`／`apply` 都是**显式调用的可选能力**：不调用时，事件流仍只记事件、只产候选。
- 已存在的 `docs/task_cards/*` 与 `docs/evolve/events.jsonl` 不会被安装脚本覆盖；需要新模板时手动对比。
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

1. 跑 `python scripts/evolve.py check` 确认事件流可用；
2. 处理完一条候选后，用 `python scripts/evolve.py resolve --id <id> --as absorbed` 关账；
3. 需要执行已定补丁时，先写 `patch.json`，再用 `python scripts/evolve.py apply --rule <归因键> --patch patch.json --dry-run` 看计划，确认后去掉 `--dry-run`。

### 反馈

用法问题、条文争议、脚本 bug 都欢迎提 Issue；完整用法见 [README](https://github.com/hsm-lnx/survey-writing-skill#readme)。
