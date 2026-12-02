# v1.3.0 — 按需投稿合规席与目标期刊规范卡（2026-12-02）

> 以下内容可直接复制到 GitHub 的 Release 编辑框（标题 + 正文）。

## 标题

```
v1.3.0 — 按需投稿合规席与目标期刊规范卡
```

## 正文

本次同步源项目 2026-11-25 的期刊化补丁。**默认流程与安装方式不变**，只增强投稿前检查与多智能体协作能力。

### 亮点

- **按需投稿合规席 `submission-compliance`** — 不是第六个常设席位。只在投稿前终检或结构大改（节重排、表重编号）之后启用，只查题名页、摘要词数、关键词、声明块、投稿三问、LLM 披露与文件图件等「文外包」，不评学术内容、不入五席。主控另有「投稿模式三句」。
- **目标期刊规范卡** — 新增 `journal_spec_template.md`，安装时落为 `docs/journal_spec.md`。对账席·六与合规席都只以这张卡为唯一事实源：卡上条目才做硬门控，卡外要求一律报「缺条目，无法判断」，不许凭印象编规范。
- **审稿席升级** — 补上检索型否定主张（「鲜有研究」须落到检索协议与截止日期）与案例集外推主张（限定词须守住所选案例）两类重灾区；增加期刊体裁合格性、投稿三问快答与五档推荐意见。
- **对账席与执笔席** — 门面项改为按规范卡 J1–J8 逐条实测；执笔席对格式类改动做复测并写进回执。

### 升级影响

- 无破坏性变更；已装好的项目直接拉取更新即可。
- 合规席与规范卡都是**按需能力**：不填 `docs/journal_spec.md` 时，对账席第六项只报「规范卡缺项」，其余流程照常。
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

多智能体安装后，把 `docs/journal_spec.md` 按目标期刊官方投稿指南填好，再按 `docs/task_cards/mas_selftest.md` 第 4 步验收。

### 反馈

用法问题、条文争议、脚本 bug 都欢迎提 Issue；完整用法见 [README](https://github.com/hsm-lnx/survey-writing-skill#readme)。
