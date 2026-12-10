# 体系自进化事件流（可选，2026-12-09 设立）

> 配套脚本：`scripts/evolve.py`（只记事件、只产候选，不改条文）。
> 事件文件：`docs/evolve/events.jsonl`（只追加）。
> 候选报告：`reports/evolve_candidates_<YYYYMMDD>.md`。
> 本文件不替代 `survey-ops` §15 与 `survey-writing` §14；它只给这两部演进机制供料。

## 0. 它解决什么

`survey-ops` §15 有「体系条文的演进」四分类，`survey-writing` §14 有案例驱动的条文演进。
两者都缺一件东西：**可机读的事故记录**。没有事件流时，「同一个坑第二次出现」只能靠人翻回执、
靠记性；翻不到就重复踩。

事件流把「发生过什么」先记下来，再按规则聚合。它只回答三个问题：

1. 哪条规则／哪个检查项已经出过事？
2. 同类事故出现了几次、最近一次在哪、证据是什么？
3. 哪些已经达到「同一坑第二次出现即强制立条」的阈值？

**它不回答「该不该立条」，也不改任何条文。**

## 1. 事件字段

每行一个 JSON 对象：

| 字段 | 说明 |
|---|---|
| `id` | 16 位 hex，内容哈希，重复写入自动拒绝 |
| `at` | ISO 时间（带时区） |
| `kind` | `guard_fail`／`attack_fail`／`mas_fail`／`rework`／`reject`／`manual` |
| `rule` | 归因键：脚本检查项（`guard:cite`）或 SKILL 条号（`E12`／`H3`）；说不清记 `unattributed` |
| `summary` | 一句话事实，不写判断 |
| `evidence` | 证据路径（仓库相对），优先回执或日志 |
| `source` | `manual` 或 `sys_batch:<批次名>` |
| `status` | `open`／`accepted`／`absorbed`／`wontfix` |

`accepted` 只表示封存时用户接受了该 FAIL，**不等于已修复**；复发仍计数。

## 2. 四个命令

```bash
# 手工记一条（返工、驳回、判断失误、观察）
python scripts/evolve.py add --kind rework --rule E12 \
  --summary "同一处指代在三个批次里各改了一次" \
  --evidence reports/_raw/mas/r6_20261209/verdict.md

# 从兼容的批次目录抓 guard 失败与攻击面 FAIL（可选）
python scripts/evolve.py ingest --all

# 聚合出候选清单（阈值默认 2）
python scripts/evolve.py report --min 2

# 校验事件文件（JSON、必填、id 去重、时间格式、BOM）
python scripts/evolve.py check

# 一条命令跑完：ingest --all + report
python scripts/evolve.py round
```

`round` 可以挂到项目既有的定时任务上；没有定时任务就手工跑，不影响默认流程。

## 3. 与两卷演进机制怎么接

```
事故 / 返工 / 驳回 / 观察
        ↓  add 或 ingest
docs/evolve/events.jsonl
        ↓  report（阈值 2）
reports/evolve_candidates_<日期>.md
        ↓  人读，逐条分类
§15 四分类：冲突 / 新增 / 已有 / 非体系
        ↓
落条（改条文），或只补病例，或转运到另一卷
```

- **达到阈值只是「该看」，不是「该改」。** 落条仍要过 §15 的举证、整体回顾与「单批超过 5 条先交用户裁决」。
- **落条前跑项目既有回归**（有 `guard.py check` 就跑，没有就跑你自己的检查），确认旧批次不退化。
- **非体系事件转运**：违反行文判据的，转 `survey-writing` §14；机械运转的，留 §15。
- **已处理的事件不删**：把 `status` 改为 `absorbed`（已吸收为条文）或 `wontfix`（明确不立条），
  报告会把它们移出「观察中」。

## 4. 设计边界（刻意收窄，不放大）

1. **只产候选，不改条文。** `report` 输出的是清单；判断仍在 §15，且单批超过 5 条须先交用户裁决。
2. **阈值取 2。** 依据 §15「同一坑第二次出现即强制立条」；不取 3。
3. **自测批次不入事件流。** `breaker-selftest` 与 `attack.self_test=true` 的批次是流水线演练；
   `--include-selftest` 才纳入。
4. **`accepted` ≠ 已修复。** 封存时接受的 FAIL 仍参与候选计数；复发本身就是信号。
5. **不自动应用。** 没有改规则、没有改判据、没有触发封存；配对回归仍由人跑。

## 5. 可选：从批次目录抓失败

如果项目有自己的批次台账（`reports/_raw/sys_batch_*/batch.json`），`ingest` 可自动抓两类事件。
兼容的最小形状：

```json
{
  "check":  {"rc": 1, "log": "reports/_raw/sys_batch_x/check.log", "at": "2026-12-09T22:04:00+08:00"},
  "attack": {"at": "2026-12-09T22:10:00+08:00",
             "matrix": {"基线篡改": "FAIL", "整表替换": "PASS"},
             "details": {"基线篡改": {"影响": "改 state 可放行"}},
             "self_test": false},
  "seal":   {"accepted_fail": true}
}
```

没有这套批次台账的项目，只用 `add` 手工记即可；`ingest` 找不到目录时会安静返回，不报错。

## 6. 第一次用（60 秒）

```bash
python scripts/evolve.py add --kind manual --rule unattributed \
  --summary "初始化事件流" --status absorbed
python scripts/evolve.py check
python scripts/evolve.py report
```

看到 `events: 1（open 0）`、`[OK] 事件文件通过自检` 与一份候选清单，即装好。
之后每轮回执、每次返工、每次攻击面 FAIL，各记一条即可。

## 7. 不做什么

- 不替代 `survey-ops` §15 的四分类与整体回顾。
- 不替代 `survey-writing` §14 的案例聚合与五查。
- 不自动改任何 SKILL、提示词、脚本或正文。
- 不把事件条数当质量指标：没有事故可记时，事件流安静是正常的。
