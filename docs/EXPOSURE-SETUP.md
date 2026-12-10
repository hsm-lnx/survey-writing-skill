# GitHub 曝光设置清单

这份清单把「本地能做的」和「GitHub 仓库侧的设置」分开。**2026-12-02 核对：第二至五节均已完成**——Description／Website／Topics 已设置，v1.3.0 Release 已发布，Discussions 已开启，Pages 已上线。**2026-12-10 更新至 v1.4.1**：自进化事件流补齐 `resolve`／`apply`，Release 文案见 [`RELEASE-v1.4.1.md`](RELEASE-v1.4.1.md)。以下保留操作记录，便于下次版本更新时复用。

## 一、本地已完成

| 项目 | 文件 | 作用 |
|---|---|---|
| README 开头重排 | `README.md` | 版本日志折叠收起，10 秒内看到「解决什么问题 / 适合谁」 |
| 英文摘要 | `README.md` 第 7 行 | 覆盖英文搜索与 international 访客 |
| 徽章 | `README.md` 顶部 | License / Python / version / stars |
| 演示图 | `docs/demo-flow.svg` | 「一句话需求 → 章节提纲 → 引用核对报告」三步示意 |
| MIT 许可证 | `LICENSE` | 消除筛选阶段的硬缺口 |
| 更新日志 | `CHANGELOG.md` | Release 的素材来源 |
| v1.3.0 Release 文案 | `docs/RELEASE-v1.3.0.md` | 可直接粘贴到 Release 编辑框 |
| v1.4.0 Release 文案 | `docs/RELEASE-v1.4.0.md` | 可直接粘贴到 Release 编辑框 |
| v1.4.1 Release 文案 | `docs/RELEASE-v1.4.1.md` | 可直接粘贴到 Release 编辑框 |
| 完整实录 | `docs/CASE-STUDY.md` | 可发布到知乎/公众号/掘金的长文（发布前替换 📷 截图） |
| 落地页 | `docs/index.html` | GitHub Pages 首页，用于填 Website 一栏 |

---

## 二、已完成 1：仓库详情页信息（2026-12-10 核对）

已设置（`Settings → General`）：

- **Description**：中英双语，中文说明定位与能力，英文覆盖 international 搜索；2026-12-10 补入「多智能体协作与体系自进化」。
- **Website**：`https://hsm-lnx.github.io/survey-writing-skill/`
- **Topics**（12 个）：`academic-research-tools`、`academic-writing`、`chinese`、`claude-code`、`claude-skill`、`literature-review`、`multi-agent-systems`、`writing-assistant`、`zotero`、`self-evolution`、`quality-assurance`、`prompt-engineering`
- **Include in home page**：`Releases` 已勾选；`Packages` 已取消（仓库没有 Package）。

下次更新时可按需补充 `research`、`citation`、`python` 等 Topic（上限 20 个）。

---

## 三、已完成 2：发布 v1.4.1 Release（2026-12-10）

已发布：<https://github.com/hsm-lnx/survey-writing-skill/releases/tag/v1.4.1>（Latest，tag `v1.4.1`，Target `main`）。

操作记录（下次复用）：

1. 打 tag 并推送：`git tag -a v1.4.1 -m "..."` → `git push origin v1.4.1`。
2. 标题和正文取自 [`docs/RELEASE-v1.4.1.md`](RELEASE-v1.4.1.md)。
3. 勾选 **Set as a latest release**。
4. 在 `CHANGELOG.md` 里补 `releases/tag/vX.Y.Z` 链接。

历史版本 v1.4.0（2026-12-10）：<https://github.com/hsm-lnx/survey-writing-skill/releases/tag/v1.4.0>（文案见 [`docs/RELEASE-v1.4.0.md`](RELEASE-v1.4.0.md)）；v1.3.0（2026-12-02）：<https://github.com/hsm-lnx/survey-writing-skill/releases/tag/v1.3.0>（文案见 [`docs/RELEASE-v1.3.0.md`](RELEASE-v1.3.0.md)）。

> 这一步是首页 `Releases` 卡片能否持续露出的前提——每次更新都真的发一次 Release，比改 README 里的版本日志更有效。

---

## 四、已完成 3：开启 Discussions（2026-12-02 核对）

已开启（`Settings → Features → Discussions`）。默认类别含 **Announcements / General / Ideas / Polls / Q&A / Show and tell**，对应：

- **Announcements** — 版本发布、改动通知（仅维护者可发）
- **Q&A** — 安装、密钥、用法问题，标记为已回答
- **Ideas** — 新条文、新闸门、新通道提议
- **Show and tell** — 展示大家用它写出来的综述（最有传播力）

待维护者把 `README.md §10 FAQ` 里的高频问题搬成 Q&A 帖，置顶一条「从这里开始：安装 → 体检 → 第一次用」，链接回 README §2 / §3 / §5。

---

## 五、已完成 4：开启 GitHub Pages（2026-12-02 核对）

已上线：<https://hsm-lnx.github.io/survey-writing-skill/>（访问返回 200）。Source 为 `Deploy from a branch` → `main` → `/docs`。

`docs/index.html` 是纯静态单页，无构建步骤；演示图引用同目录的 `demo-flow.svg`。以后改落地页直接改这个文件即可。

---

## 六、待办 5：分发（持续，不是一次性）

| 渠道 | 怎么做 | 优先级 |
|---|---|---|
| 知乎 | 回答「怎么写文献综述 / AI 写综述靠谱吗」，挂 `docs/CASE-STUDY.md` 改写版 | 高 |
| 公众号 / 掘金 / CSDN | 发实操教程，标题带「Claude Code 写综述」「不编文献」 | 高 |
| B 站 / 视频号 | 5 分钟演示：一句话需求 → 提纲 → 核对报告 | 中 |
| awesome 列表 | 给 `awesome-claude-code` 一类仓库和中文科研工具清单提 PR 收录 | 中 |
| Show HN / 英文社区 | 用 README 英文摘要改写，需先有英文落地页 | 低 |

所有分享链接统一带来源参数，例如 `?utm_source=zhihu&utm_medium=answer`，然后在 `Insights → Traffic` 看 Referring sites 和搜索关键词，两周复盘一次，把精力放到真正带来访问量的渠道。

---

## 七、关于 30 秒 GIF

当前仓库里没有真实操作录屏，所以 README 顶部用的是静态 SVG 示意图（`docs/demo-flow.svg`），先把「看不懂」的问题解决掉。

要做真 GIF，需要你本人录一次：

1. 用任意录屏工具（OBS、Windows 游戏栏、ScreenToGif）在 Claude Code 里录 30 秒：说一句需求 → 出章节提纲 → 跑一次引用覆盖脚本。
2. 导出为 `docs/demo.gif`（建议 ≤ 5 MB，宽度 1000px 以内）。
3. 把 `README.md` 第 9 行的 `docs/demo-flow.svg` 换成 `docs/demo.gif`，保留 SVG 作为无动图时的备选。

录屏时注意隐去未公开的题目、DOI 和内部数据。
