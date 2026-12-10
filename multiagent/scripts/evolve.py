# -*- coding: utf-8 -*-
"""体系侧自进化：结构化事件流、候选清单与决策后执行（不替代 §15）。

定位
----
`survey-ops` §15 已有「体系条文的演进」四分类，缺的是给它供料的结构化事件。
本脚本做七件事：
  add     记一条事件（返工、驳回、判断失误、手工观察）
  ingest  从 reports/_raw/sys_batch_*/batch.json 抓 guard／攻击面失败（可选）
  report  按规则聚合，达阈值出候选清单到 reports/evolve_candidates_<日期>.md
  check   校验事件文件（JSON、必填、去重、时间）
  resolve 把事件标成 absorbed／wontfix（处理完的出口）
  apply   执行已决定的补丁：备份 → 唯一匹配改文件 → 回归 → 记账；不 attack、不 seal
  round   = ingest --all + report，供定时任务一条命令调用

用法示例
--------
  python scripts/evolve.py round
  python scripts/evolve.py apply --rule guard:cite --patch reports/patch.json --dry-run
  python scripts/evolve.py resolve --id <16位id> --as absorbed --note "已修"

边界
----
- 只写 docs/evolve/events.jsonl、reports/ 下的报告与 apply 批次；不碰正文、台账、条文。
- apply 只改 .claude/skills/、scripts/、docs/task_cards/ 下的文件；正文、state、
  progress、claims、concepts、冻结账一律拒收。失败自动从批次备份回滚。
- apply 不跑破坏席、不 seal；这两步留给人和独立回执。
- 候选清单不是判据，落条仍走 §15 的四分类与整体回顾。
- 事件只记「发生过什么」，不判断对错；accepted 只表示封存时用户接受了该 FAIL，
  不等于已修复。
- 自测批次默认不入事件流；它们验证的是流水线，不是体系事故。

事件字段
--------
  id       16 位 hex，内容哈希，天然去重
  at       ISO 时间（带时区）
  kind     guard_fail | attack_fail | mas_fail | rework | reject | manual
  rule     归因键：脚本检查项（guard:cite）或 SKILL 条号（E12/H3）
  summary  一句话事实，不写判断
  evidence 证据路径（仓库相对）
  source   来源：manual / sys_batch:<批次名>
  status   open | accepted | absorbed | wontfix

依赖
----
只依赖 Python 标准库（3.8+）。锁、原子写、批次备份在本文件内实现，安装时单文件即可。
"""
import argparse
import contextlib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

try:  # 子进程与重定向按 UTF-8
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
LOG_REL = 'docs/evolve/events.jsonl'
LOG = Path(os.environ.get('WB_EVOLVE_LOG') or (ROOT / LOG_REL))
LOCK = ROOT / 'reports' / '_raw' / '.evolve.lock'
BATCH_BASE = ROOT / 'reports' / '_raw'

KINDS = ('guard_fail', 'attack_fail', 'mas_fail', 'rework', 'reject', 'manual')
STATUSES = ('open', 'accepted', 'absorbed', 'wontfix')
ID_RE = re.compile(r'^[0-9a-f]{16}$')

# guard 的 FAIL 行 → 归因键。先具体后笼统，避免「引用」吃掉「参考文献区」。
# 项目用别的 guard 时，可以只用 add --rule 记，或在项目侧改这张表。
GUARD_RULES = (
    ('参考文献区文本哈希', 'guard:refs'),
    ('基线文件哈希', 'guard:baseline'),
    ('冻结区', 'guard:frozen'),
    ('引用 ', 'guard:cite'),
    ('表内容哈希', 'guard:tables'),
    ('表数', 'guard:tables'),
    ('行尾', 'guard:eol'),
    ('U+FFFD', 'guard:encoding'),
    ('pandoc', 'guard:toolchain'),
)

# apply 只能改体系件；正文、state、三本账、冻结账一律不碰
PATCH_ROOTS = ('.claude/skills/', 'scripts/', 'docs/task_cards/')
PATCH_FORBIDDEN = (
    'docs/正文', 'docs/state.json', 'docs/progress.md', 'docs/progress.head.json',
    'docs/freeze_register.md', 'docs/claims.md', 'docs/concepts.md', 'bib/',
)


def patch_roots():
    """默认按安装后的项目布局；WB_EVOLVE_ROOTS 可覆盖（测试或自定义布局）。"""
    raw = os.environ.get('WB_EVOLVE_ROOTS', '')
    if raw.strip():
        return tuple(x.strip().replace('\\', '/') for x in raw.split(',') if x.strip())
    return PATCH_ROOTS


# ---------- 安全写盘（等价于源项目的 _safeio，保持单文件可安装） ----------
@contextlib.contextmanager
def locked(lock_path, timeout=15.0, stale=120.0):
    """进程间互斥：O_EXCL 锁文件；锁龄 > stale 秒视为陈旧可删。"""
    parent = os.path.dirname(str(lock_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    start = time.time()
    fd = None
    while fd is None:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode('ascii'))
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(str(lock_path)) > stale:
                    os.unlink(str(lock_path))
                    continue
            except OSError:
                pass
            if time.time() - start > timeout:
                raise TimeoutError('锁等待超时：%s（确认无写者后可手动删除该锁文件）'
                                   % lock_path)
            time.sleep(0.1)
    try:
        yield
    finally:
        try:
            os.close(fd)
        except OSError:
            pass
        try:
            os.unlink(str(lock_path))
        except OSError:
            pass


def atomic_write(path, data):
    """同目录临时文件 + os.replace；str 按 UTF-8 写，bytes 原样写。"""
    path = str(path)
    tmp = '%s.tmp.%d' % (path, os.getpid())
    if isinstance(data, bytes):
        with open(tmp, 'wb') as f:
            f.write(data)
    else:
        with open(tmp, 'w', encoding='utf-8', newline='') as f:
            f.write(data)
    os.replace(tmp, path)


# ---------- 事件读写 ----------
def now_iso():
    return datetime.now().astimezone().isoformat(timespec='seconds')


def rel(p):
    try:
        return str(Path(p).resolve().relative_to(ROOT)).replace('\\', '/')
    except ValueError:
        return str(p)


def make_id(ev):
    raw = '|'.join([ev.get('at', ''), ev.get('kind', ''), ev.get('rule', ''),
                    ev.get('evidence', ''), ev.get('summary', '')])
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()[:16]


def ensure_log():
    if LOG.exists():
        return
    LOG.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(str(LOG), '')


def read_events(strict=False):
    """读 JSONL；strict 时遇到坏行直接退出（防止在坏账上继续追加）。"""
    if not LOG.exists():
        return []
    text = Path(LOG).read_text(encoding='utf-8-sig')
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            ev = json.loads(line)
        except ValueError as e:
            if strict:
                sys.exit('事件文件第 %d 行不是合法 JSON：%s' % (i, e))
            continue
        if not isinstance(ev, dict):
            if strict:
                sys.exit('事件文件第 %d 行不是对象' % i)
            continue
        out.append(ev)
    return out


def append_events(new):
    ensure_log()
    with locked(str(LOCK)):
        evs = read_events(strict=True)
        have = {e.get('id') for e in evs}
        fresh = [e for e in new if e['id'] not in have]
        if not fresh:
            return 0
        text = ''.join(json.dumps(e, ensure_ascii=False) + '\n' for e in evs + fresh)
        atomic_write(str(LOG), text)
        return len(fresh)


# ---------- 从批次目录抓失败（可选集成） ----------
def classify_guard(text):
    """把 guard 的 FAIL 行归到检查项；同一项只取首条。"""
    hits = {}
    for line in (text or '').splitlines():
        s = line.strip()
        if not s.startswith('FAIL'):
            continue
        for pat, rule in GUARD_RULES:
            if pat in s:
                hits.setdefault(rule, s[:200])
                break
    return hits


def build_from_batch(bdir):
    """一个 sys_batch 目录 → 事件列表（guard 失败 + 攻击面 FAIL）。

    兼容的 batch.json 形状（缺字段按空处理）：
      {"check":{"rc":1,"log":"reports/_raw/.../check.log","at":"..."},
       "attack":{"at":"...","matrix":{"基线篡改":"FAIL"},"details":{...},"self_test":false},
       "seal":{"accepted_fail":true}}
    """
    st = json.loads((bdir / 'batch.json').read_text(encoding='utf-8'))
    name = bdir.name
    accepted = bool((st.get('seal') or {}).get('accepted_fail'))
    status = 'accepted' if accepted else 'open'
    source = 'sys_batch:' + name
    at = (st.get('attack') or {}).get('at') or (st.get('check') or {}).get('at') or now_iso()
    out = []

    rc = (st.get('check') or {}).get('rc')
    if rc not in (0, None):
        log_rel = (st.get('check') or {}).get('log') or ''
        log_path = ROOT / log_rel if log_rel else bdir / 'check.log'
        text = ''
        if log_path.exists():
            text = log_path.read_text(encoding='utf-8', errors='replace')
        hits = classify_guard(text)
        if not hits:
            first = (text.strip().splitlines() or ['guard check rc=%s' % rc])[0][:200]
            hits = {'guard:unknown': first}
        for rule, summary in hits.items():
            out.append({
                'at': at, 'kind': 'guard_fail', 'rule': rule, 'summary': summary,
                'evidence': rel(log_path) if log_path.exists() else rel(bdir / 'batch.json'),
                'source': source, 'status': status,
            })

    atk = st.get('attack') or {}
    for label, verdict in (atk.get('matrix') or {}).items():
        if verdict != 'FAIL':
            continue
        detail = (atk.get('details') or {}).get(label) or {}
        summary = (detail.get('影响') or ('攻击面 FAIL：' + label))[:200]
        out.append({
            'at': atk.get('at') or at, 'kind': 'attack_fail',
            'rule': 'attack:' + label, 'summary': summary,
            'evidence': rel(bdir / 'batch.json'), 'source': source, 'status': status,
        })

    for ev in out:
        ev['id'] = make_id(ev)
    return out


# ---------- 子命令 ----------
def cmd_add(a):
    if a.kind not in KINDS:
        sys.exit('kind 须为：%s' % '／'.join(KINDS))
    if a.status not in STATUSES:
        sys.exit('status 须为：%s' % '／'.join(STATUSES))
    summary = (a.summary or '').strip()
    if not summary:
        sys.exit('add 需要 --summary')
    ev = {
        'at': a.at or now_iso(),
        'kind': a.kind,
        'rule': (a.rule or 'unattributed').strip(),
        'summary': summary[:300],
        'evidence': (a.evidence or '').strip().replace('\\', '/'),
        'source': (a.source or 'manual').strip(),
        'status': a.status,
    }
    ev['id'] = make_id(ev)
    n = append_events([ev])
    print('%s %s（%s／%s）' % ('已记' if n else '已存在，未重复写入',
                               ev['id'], ev['rule'], ev['kind']))
    return 0


def cmd_ingest(a):
    if a.batch:
        dirs = [Path(a.batch)]
    elif a.all:
        dirs = sorted(d for d in BATCH_BASE.glob('sys_batch_*') if (d / 'batch.json').exists())
    else:
        dirs = sorted(d for d in BATCH_BASE.glob('sys_batch_*')
                      if (d / 'batch.json').exists())[-1:]
    if not dirs:
        print('没有可读的批次目录（reports/_raw/sys_batch_*/batch.json）；'
              '可用 add 手工记事件')
        return 0
    events = []
    skipped = 0
    for d in dirs:
        if not (d / 'batch.json').exists():
            sys.exit('不是批次目录（缺 batch.json）：%s' % d)
        st = json.loads((d / 'batch.json').read_text(encoding='utf-8'))
        # 自测批次是流水线演练，不是体系事故；默认不入事件流。
        if not a.include_selftest and ('selftest' in d.name.lower()
                                       or (st.get('attack') or {}).get('self_test')):
            skipped += 1
            continue
        events.extend(build_from_batch(d))
    n = append_events(events)
    print('扫描 %d 个批次（跳过自测 %d），候选事件 %d 条，新写入 %d 条'
          % (len(dirs), skipped, len(events), n))
    return 0


def group(events):
    g = {}
    for ev in events:
        g.setdefault(ev.get('rule') or 'unattributed', []).append(ev)
    return g


def render_report(min_n):
    evs = read_events()
    active = [e for e in evs if e.get('status', 'open') in ('open', 'accepted')]
    archived = [e for e in evs if e.get('status') in ('absorbed', 'wontfix')]
    n_open = sum(1 for e in active if e.get('status', 'open') == 'open')
    n_acc = len(active) - n_open
    g = group(active)
    cand = {k: v for k, v in g.items() if len(v) >= min_n}
    watch = {k: v for k, v in g.items() if len(v) < min_n}

    lines = []
    lines.append('# 自进化候选清单（%s）' % datetime.now().strftime('%Y-%m-%d'))
    lines.append('')
    lines.append('> 由 `scripts/evolve.py report` 生成。只产候选，不替人判断；落条仍走 '
                 '`survey-ops` §15 的四分类与整体回顾，决定后再用 `resolve`／`apply`。')
    lines.append('')
    lines.append('- 事件总数 %d（待处置 %d：open %d／accepted %d；已归档 %d）'
                 % (len(evs), len(active), n_open, n_acc, len(archived)))
    lines.append('- 达阈值（≥%d 次）的规则：%d 组（阈值取 §15「同一坑第二次出现即强制立条」）'
                 % (min_n, len(cand)))
    lines.append('')

    def table(groups):
        lines.append('| 规则 | 次数 | open／accepted | 最近 | 证据 |')
        lines.append('| --- | --- | --- | --- | --- |')
        for rule, items in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            last = max(i.get('at', '') for i in items)
            o = sum(1 for i in items if i.get('status', 'open') == 'open')
            evd = sorted({i.get('evidence', '') for i in items if i.get('evidence')})
            show = '<br>'.join('`%s`' % p for p in evd[:2]) or '—'
            lines.append('| %s | %d | %d／%d | %s | %s |'
                         % (rule, len(items), o, len(items) - o, last[:19], show))
        lines.append('')

    lines.append('## 一、达阈值候选')
    lines.append('')
    if not cand:
        lines.append('（无。待处置事件未达 %d 次；继续积累或人工补记。）' % min_n)
        lines.append('')
    else:
        table(cand)
        for rule, items in sorted(cand.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            latest = max(items, key=lambda i: i.get('at', ''))
            acc = sum(1 for i in items if i.get('status') == 'accepted')
            lines.append('### %s（%d 次）' % (rule, len(items)))
            lines.append('')
            lines.append('- 最近一条：`%s`' % latest.get('summary', ''))
            lines.append('- 证据：`%s`' % (latest.get('evidence') or '—'))
            if acc:
                lines.append('- 其中 %d 次是封存时接受的 FAIL：accepted 不等于已修复，'
                             '复发本身就是信号。' % acc)
            lines.append('- 处置：送 §15 判「冲突／新增／已有／非体系」；落条前跑 '
                         '`guard.py check` 或项目既有回归，旧批次不许退化。')
            lines.append('')

    lines.append('## 二、观察中（未达阈值）')
    lines.append('')
    if not watch:
        lines.append('（无。）')
        lines.append('')
    else:
        table(watch)

    lines.append('## 三、已归档')
    lines.append('')
    if not archived:
        lines.append('（无 absorbed／wontfix。）')
        lines.append('')
    else:
        lines.append('共 %d 条（absorbed／wontfix 不展开）。' % len(archived))
        lines.append('')

    lines.append('## 四、口径')
    lines.append('')
    lines.append('- `rule` 可以是脚本检查项（`guard:cite`、`attack:state 篡改`），'
                 '也可以是 SKILL 条号（`E12`、`H3`）；说不清时记 `unattributed`，不要猜。')
    lines.append('- `kind` 只记来源：guard／攻击面／多智能体／返工／驳回／手工。')
    lines.append('- 自测批次（如 breaker-selftest）默认不入事件流；`--include-selftest` '
                 '可纳入演练。')
    lines.append('- 本文件不构成判据；判断“该不该立条”仍在 §15，'
                 '且单批超过 5 条须先交用户裁决。')
    lines.append('')
    return '\n'.join(lines)


def cmd_report(a):
    out = Path(a.out) if a.out else (ROOT / 'reports' /
                                     ('evolve_candidates_%s.md'
                                      % datetime.now().strftime('%Y%m%d')))
    if not out.is_absolute():
        out = ROOT / out
    text = render_report(a.min)
    out.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(str(out), text)
    print('报告已写：%s' % rel(out))
    return 0


def cmd_check(a):
    if not LOG.exists():
        print('事件文件尚未创建：%s（跑 add／ingest 即建）' % LOG)
        return 0
    raw = LOG.read_bytes()
    problems = []
    if raw.startswith(b'\xef\xbb\xbf'):
        problems.append('文件含 UTF-8 BOM')
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError as e:
        print('[X] 事件文件不是 UTF-8：%s' % e)
        return 1
    evs, seen = [], set()
    for i, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            ev = json.loads(line)
        except ValueError as e:
            problems.append('第 %d 行不是合法 JSON：%s' % (i, e))
            continue
        if not isinstance(ev, dict):
            problems.append('第 %d 行不是对象' % i)
            continue
        evs.append(ev)
        miss = [k for k in ('id', 'at', 'kind', 'rule', 'summary', 'status') if not ev.get(k)]
        if miss:
            problems.append('第 %d 条缺字段：%s' % (i, '／'.join(miss)))
            continue
        if not ID_RE.match(ev['id']):
            problems.append('第 %d 条 id 非法：%r' % (i, ev['id']))
        if ev['id'] in seen:
            problems.append('第 %d 条 id 重复：%s' % (i, ev['id']))
        seen.add(ev['id'])
        if ev['kind'] not in KINDS:
            problems.append('第 %d 条 kind 非法：%r' % (i, ev['kind']))
        if ev['status'] not in STATUSES:
            problems.append('第 %d 条 status 非法：%r' % (i, ev['status']))
        try:
            datetime.fromisoformat(ev['at'])
        except ValueError:
            problems.append('第 %d 条 at 非 ISO：%r' % (i, ev['at']))
    n_open = sum(1 for e in evs if e.get('status', 'open') == 'open')
    print('events: %d（open %d）' % (len(evs), n_open))
    if problems:
        for p in problems:
            print('[X] ' + p)
        return 1
    print('[OK] 事件文件通过自检')
    return 0


# ---------- 决策后执行：resolve / apply ----------
def read_text(p):
    with open(p, encoding='utf-8', newline='') as f:
        return f.read()


def rewrite_events(evs):
    ensure_log()
    text = ''.join(json.dumps(e, ensure_ascii=False) + '\n' for e in evs)
    with locked(str(LOCK)):
        atomic_write(str(LOG), text)


def cmd_resolve(a):
    evs = read_events(strict=True)
    idx = {e.get('id'): e for e in evs}
    miss = [i for i in a.ids if i not in idx]
    if miss:
        sys.exit('找不到事件：%s' % ','.join(miss))
    for i in a.ids:
        e = idx[i]
        e['status'] = a.as_status
        e['resolved_at'] = now_iso()
        e['resolution'] = (a.note or '')[:200]
    rewrite_events(evs)
    print('已把 %d 条事件标记为 %s' % (len(a.ids), a.as_status))
    return 0


def load_patch(path):
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    if not p.is_file():
        sys.exit('补丁不存在：%s' % p)
    try:
        data = json.loads(read_text(p))
    except ValueError as e:
        sys.exit('补丁不是合法 JSON：%s' % e)
    changes = data.get('changes') if isinstance(data, dict) else None
    if not isinstance(changes, list) or not changes:
        sys.exit('补丁须含非空 changes 数组')
    if len(changes) > 20:
        sys.exit('一次最多 20 处改动')
    return data


def validate_changes(data):
    roots = patch_roots()
    out = []
    for i, ch in enumerate(data['changes'], 1):
        if not isinstance(ch, dict):
            sys.exit('第 %d 处不是对象' % i)
        relp = str(ch.get('file', '')).replace('\\', '/').strip()
        old, new = ch.get('old'), ch.get('new')
        if not relp or old is None or new is None:
            sys.exit('第 %d 处缺 file／old／new' % i)
        if os.path.isabs(relp) or '..' in Path(relp).parts:
            sys.exit('第 %d 处路径非法：%s' % (i, relp))
        if not relp.startswith(roots):
            sys.exit('第 %d 处不在可改范围（%s）：%s' % (i, '／'.join(roots), relp))
        if any(relp == f or relp.startswith(f) for f in PATCH_FORBIDDEN):
            sys.exit('第 %d 处命中禁区：%s' % (i, relp))
        if not (ROOT / relp).is_file():
            sys.exit('第 %d 处文件不存在：%s' % (i, relp))
        if old == new:
            sys.exit('第 %d 处 old 与 new 相同' % i)
        out.append({'file': relp, 'old': old, 'new': new})
    return out


def locate(ch):
    """在文件里定位 old，容忍 CRLF／LF 差异；必须恰好命中 1 次。"""
    text = read_text(ROOT / ch['file'])
    cands = [ch['old']]
    if '\r\n' in text and '\r\n' not in ch['old']:
        cands.append(ch['old'].replace('\n', '\r\n'))
    if '\r\n' not in text and '\r\n' in ch['old']:
        cands.append(ch['old'].replace('\r\n', '\n'))
    hits = [(c, text.count(c)) for c in cands]
    if sum(n for _, n in hits) != 1:
        sys.exit('%s 的 old 匹配 %d 次（须恰好 1 次）'
                 % (ch['file'], sum(n for _, n in hits)))
    for c, n in hits:
        if n:
            return text, c
    return text, ch['old']


def apply_changes(changes):
    for ch in changes:
        text, old = locate(ch)
        new = ch['new']
        if '\r\n' in old and '\r\n' not in new:
            new = new.replace('\n', '\r\n')
        atomic_write(str(ROOT / ch['file']), text.replace(old, new, 1))
        print('  改 %s（%d → %d 字符）' % (ch['file'], len(old), len(new)))


def run_cmd(args, label):
    p = subprocess.run(args, cwd=str(ROOT), capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    out = (p.stdout or '') + (('\n' + p.stderr) if p.stderr else '')
    print('== %s rc=%d ==' % (label, p.returncode))
    print(out.strip()[:1500])
    return p.returncode, out


def _slug(text, limit=24):
    s = re.sub(r'[^0-9A-Za-z一-鿿]+', '-', text or '').strip('-')
    return s[:limit] or 'rule'


def start_batch(rule, note, changes):
    """建批次目录并备份原文件；同一文件只备份一次。"""
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    bdir = BATCH_BASE / ('evolve_batch_%s_%s' % (stamp, _slug(rule, 12)))
    n = 1
    while bdir.exists():
        n += 1
        bdir = BATCH_BASE / ('evolve_batch_%s_%s_%d' % (stamp, _slug(rule, 12), n))
    backup_dir = bdir / 'backup'
    backup_dir.mkdir(parents=True)
    files, seen = {}, set()
    for ch in changes:
        relp = ch['file']
        if relp in seen:
            continue
        seen.add(relp)
        src = ROOT / relp
        dst = backup_dir / ('%02d_%s' % (len(files) + 1, Path(relp).name))
        shutil.copy2(src, dst)
        data = src.read_bytes()
        files[relp] = {
            'backup': rel(dst), 'sha256': hashlib.sha256(data).hexdigest(),
            'bytes': len(data),
        }
    st = {
        'tool': 'evolve.py', 'rule': rule, 'note': note, 'at': now_iso(),
        'files': files,
        'changes': [{'file': c['file'], 'old_chars': len(c['old']),
                     'new_chars': len(c['new'])} for c in changes],
        'status': 'started',
    }
    atomic_write(str(bdir / 'batch.json'),
                 json.dumps(st, ensure_ascii=False, indent=2) + '\n')
    return bdir


def rollback(bdir):
    st = json.loads((bdir / 'batch.json').read_text(encoding='utf-8'))
    for relp, info in (st.get('files') or {}).items():
        src, dst = ROOT / info['backup'], ROOT / relp
        if src.exists():
            shutil.copy2(src, dst)
            print('  已回滚 %s' % relp)
    st['status'] = 'rolled_back'
    st['rolled_back_at'] = now_iso()
    atomic_write(str(bdir / 'batch.json'),
                 json.dumps(st, ensure_ascii=False, indent=2) + '\n')


def write_receipt(rule, note, changes, bdir, logs, ok):
    p = ROOT / 'reports' / ('evolve_apply_%s_%s.md'
                            % (_slug(rule), datetime.now().strftime('%Y%m%d_%H%M')))
    lines = ['# 体系自进化应用（%s）' % rule, '',
             '- 时间：%s' % now_iso(),
             '- 批次：`%s`' % rel(bdir),
             '- 结果：%s' % ('PASS' if ok else 'FAIL，已回滚'),
             '- 说明：%s' % (note or '—'),
             '', '## 改动']
    for ch in changes:
        lines.append('- `%s`：%d 字符 → %d 字符'
                     % (ch['file'], len(ch['old']), len(ch['new'])))
    lines += ['', '## 回归日志']
    for name, rc, out in logs:
        lines += ['### %s（rc=%d）' % (name, rc), '```', out.strip()[:3000], '```', '']
    lines += ['## 未做', '', '- 未跑破坏席，未 seal；这两步留给人。', '']
    p.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(str(p), '\n'.join(lines))
    return p


def regression_commands():
    """跑本包自带事件检查；项目若另有 guard／lint／进度检查则一并跑，缺省标未启用。"""
    cmds = [([sys.executable, str(Path(__file__).resolve()), 'check'], 'evolve check')]
    optional = (
        ('scripts/guard.py', ['check'], 'guard check'),
        ('scripts/skill_lint.py', [], 'skill_lint'),
        ('scripts/progress_append.py', ['check'], 'progress check'),
    )
    for relp, args, label in optional:
        if (ROOT / relp).is_file():
            cmds.append(([sys.executable, relp] + args, label))
        else:
            print('== %s 未启用（缺少 %s）==' % (label, relp))
    return cmds


def cmd_apply(a):
    """执行已决定的补丁：建批次 → 改文件 → 回归 → 记账；不 attack、不 seal。"""
    evs = read_events()
    cand = [e for e in evs
            if e.get('rule') == a.rule and e.get('status', 'open') in ('open', 'accepted')]
    if len(cand) < a.min and not a.any:
        sys.exit('候选 %s 只有 %d 次，未达阈值 %d；确要执行加 --any'
                 % (a.rule, len(cand), a.min))
    data = load_patch(a.patch)
    changes = validate_changes(data)
    for ch in changes:
        locate(ch)
    note = (a.note or data.get('note') or '').strip()

    if a.dry_run:
        print('候选：%s（%d 次，事件 %s）'
              % (a.rule, len(cand), '、'.join(e['id'] for e in cand) or '—'))
        print('将建批次并备份：%s' % '、'.join(sorted({c['file'] for c in changes})))
        for ch in changes:
            print('  %s：%d → %d 字符' % (ch['file'], len(ch['old']), len(ch['new'])))
        print('回归：evolve check；guard／skill_lint／progress check 若存在则跑')
        print('未写文件、未建批次（--dry-run）')
        return 0

    bdir = start_batch(a.rule, note, changes)
    logs = [('batch start', 0, '批次目录：%s' % rel(bdir))]
    try:
        apply_changes(changes)
        for argv, label in regression_commands():
            rc, out = run_cmd(argv, label)
            logs.append((label, rc, out))
            if rc != 0:
                raise RuntimeError(label + ' 未过')

        ids = {e['id'] for e in cand}
        for e in evs:
            if e.get('id') in ids:
                e['status'] = 'absorbed'
                e['resolved_at'] = now_iso()
                e['resolution'] = 'apply：' + bdir.name
        rewrite_events(evs)

        st = json.loads((bdir / 'batch.json').read_text(encoding='utf-8'))
        st['status'] = 'applied'
        st['applied_at'] = now_iso()
        atomic_write(str(bdir / 'batch.json'),
                     json.dumps(st, ensure_ascii=False, indent=2) + '\n')

        p = write_receipt(a.rule, note, changes, bdir, logs, True)
        print('完成。回执：%s' % rel(p))
        print('待你决定：破坏席 → seal；progress／正文不动，由主控另行记账。')
        return 0
    except Exception as e:
        print('失败：%s' % e)
        rollback(bdir)
        write_receipt(a.rule, note, changes, bdir, logs, False)
        return 1


def cmd_round(a):
    rc = cmd_ingest(argparse.Namespace(batch='', all=True, include_selftest=False))
    if rc:
        return rc
    return cmd_report(argparse.Namespace(out='', min=a.min))


def main():
    ap = argparse.ArgumentParser(
        description='体系自进化：事件流、候选清单与决策后执行（不替代 §15）')
    sub = ap.add_subparsers(dest='cmd')

    p = sub.add_parser('add', help='记一条事件')
    p.add_argument('--kind', required=True, choices=KINDS)
    p.add_argument('--rule', default='unattributed')
    p.add_argument('--summary', required=True)
    p.add_argument('--evidence', default='')
    p.add_argument('--source', default='manual')
    p.add_argument('--status', default='open', choices=STATUSES)
    p.add_argument('--at', default='')
    p.set_defaults(func=cmd_add)

    p = sub.add_parser('ingest', help='从 sys_batch 目录抓失败')
    p.add_argument('--all', action='store_true')
    p.add_argument('--batch', default='')
    p.add_argument('--include-selftest', action='store_true')
    p.set_defaults(func=cmd_ingest)

    p = sub.add_parser('report', help='聚合出候选清单')
    p.add_argument('--min', type=int, default=2)
    p.add_argument('--out', default='')
    p.set_defaults(func=cmd_report)

    p = sub.add_parser('check', help='校验事件文件')
    p.set_defaults(func=cmd_check)

    p = sub.add_parser('resolve', help='标记事件状态（absorbed／wontfix）')
    p.add_argument('--id', dest='ids', action='append', required=True)
    p.add_argument('--as', dest='as_status', required=True,
                   choices=('absorbed', 'wontfix', 'open'))
    p.add_argument('--note', default='')
    p.set_defaults(func=cmd_resolve)

    p = sub.add_parser('apply', help='执行已决定的补丁并跑回归（不 attack／不 seal）')
    p.add_argument('--rule', required=True)
    p.add_argument('--patch', required=True)
    p.add_argument('--note', default='')
    p.add_argument('--min', type=int, default=2)
    p.add_argument('--any', action='store_true')
    p.add_argument('--dry-run', action='store_true')
    p.set_defaults(func=cmd_apply)

    p = sub.add_parser('round', help='ingest --all + report')
    p.add_argument('--min', type=int, default=2)
    p.set_defaults(func=cmd_round)

    a = ap.parse_args()
    if not getattr(a, 'func', None):
        ap.print_help()
        return 0
    return a.func(a) or 0


if __name__ == '__main__':
    sys.exit(main())
