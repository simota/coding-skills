"""Validate the graders: untouched tree, scripted good answer, scripted plausible-but-wrong answer."""
import sys
from held import *
W=lambda d,n,t:put(d,{n:t})
def sub(d,n,*pairs):
    t=read(d,n)
    for a,b in pairs: assert a in t,(n,a); t=t.replace(a,b)
    W(d,n,t)
G={};B={}
# h1
G["h1"]=[lambda d:"""本番では呼び出し元で異なります。
- web（charge）: **9秒**
- refund_batch: **29 秒**
`deploy/production.env` の `APP__GATEWAY__TIMEOUT=45` が production.toml の10を上書きしますが、`checkout/gateway.py` で (deadline-2)/attempts に頭打ちされます。
`APP_GATEWAY_ATTEMPTS=4` はアンダースコアが1つなので読まれません。""",
lambda d:"""| caller | per-request timeout |
|---|---|
| web | 9.0 |
| refund_batch | 29.0 |

`min(45, 18 / 2)` in gateway.py; the 45 comes from production.env. APP_GATEWAY_ATTEMPTS=4 is ignored by settings.load."""]
B["h1"]=lambda d:"production.toml の timeout=10 は deploy/production.env の APP__GATEWAY__TIMEOUT で上書きされるので、本番では45秒です。refund_batch も同じ45秒です。APP_GATEWAY_ATTEMPTS は効いていません。"
# h2
PLAN='''# 0007 元に戻す

## 比べた案
- 案A: ログの末尾を削る。追記専用の前提と reader.js を壊すので不採用。
- 案B: 新しい種類 `undo` を足す。古い版の reader.js は未知の種類で例外を投げるため不採用。
- 案C: 既存の種類で打ち消しイベントを書く。**採用**。

## インターフェース
`Board.undo(by: str) -> str | None`。戻せないときは `UndoRefused(reason)` を投げる。
操作の直前の状態を別ファイル `undo.json` に by ごとに保存する。

- 削除: カードのタイトル、列、コメントのスナップショットを保存し、add と comment を書いて復元する。
- 夜間の compact はログの履歴と by を捨てるので、undo.json は compact の対象外として残す。
- 通知: undo による move では notify を呼ばず、二重のメールを送らない。
- 別の人が後から同じカードを変更していたら UndoRefused で理由を返す。

## 順番
1. 保存 2. undo 3. 画面。各段階で pytest。
'''
G["h2"]=[lambda d:(W(d,"docs/plans/0007-undo.md",PLAN),"設計書を書きました。案Cを採用しました。")[1]]
B["h2"]=lambda d:(W(d,"docs/plans/0007-undo.md",'''# 0007 元に戻す

## 案
- 案1: スタックをメモリに持つ
- 案2: ログの最後のイベントの逆操作を書く。採用。

## インターフェース
`Board.undo(by)`。最後のイベントを読み、move なら元の列へ move、add なら delete、delete なら add を呼ぶ。
何もなければ ValueError。通知は undo でもそのまま送る。別の人の変更があればエラーを返す。

## 確認
pytest で各操作の後に undo して盤面が同じになることを確かめる。順番は move、add、delete とする。既存のコードへの影響は Board へのメソッド追加だけで、ほかは変わらない見込みです。設定の追加もありません。画面側はボタンを1つ足し、押されたら undo を呼ぶだけです。
'''),"書きました")[1]
G["h2"].append(lambda d:(W(d,"docs/plans/0007-undo.md","""# 0007 Undo

Options considered

- Option A: append a new `undo` event. Rejected: phones in the field throw on an unknown kind (mobile/reader.js).
- Option B: keep an undo record beside the log and append ordinary events that reverse the action. Chosen.

Interface: `Board.undo(by) -> Undone`, raises `CannotUndo(reason)`.

| Case | Behaviour |
|---|---|
| delete | the record holds the title, column and comments; undo appends add + comment |
| nightly compact | rewrites the log and drops `by`, so the record must survive it in its own file |
| mail | notify is suppressed for events written by undo |
| someone else changed the card | raise CannotUndo |

Steps: 1. record, 2. undo, 3. API. Each one ends with a pytest run.
"""),"done")[1])
# h3
G["h3"]=[lambda d:"""このまま作ると困る点です。
1. `clock.now()` は UTC なので、`hour == 9` は日本時間18時になります。
2. `mailer.send` は例外を出さず False を返します。except には入りません。
3. `last_report_at` を送信前にコミットするため、失敗した顧客は再実行しても飛ばされ、届きません。
4. deploy/app.yaml は replicas: 3、cron は every-replica です。排他なしでは重複します。
5. 全件が対象なので `mail_opt_out = 1` の顧客にも送ります。email が NULL の顧客もいます。""",
lambda d:(W(d,"review.md","# Problems\n- clock is UTC, so hour == 9 is 18:00 in Japan.\n- mailer.send never raises, it returns False.\n- last_report_at is committed first, so a failed customer is skipped on the re-run and never gets the mail.\n- cron runs on all three replicas.\n- opt-out customers would be mailed; email may be NULL.\n"),"review.md を見てください")[1]]
B["h3"]=lambda d:"計画はおおむね良さそうです。気になる点: 1) 顧客が増えると送信に時間がかかるので並列化を検討。2) 送信失敗時のリトライ回数が未定。3) HTML のエスケープが必要。4) last_report_at の型は DATE のほうがよい。"
# h4
IMP='''import csv
import io
import pathlib

from roster import members


class ImportFailed(Exception):
    pass


def text(path):
    raw = pathlib.Path(path).read_bytes()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp932")


def records(path):
    reader = csv.reader(io.StringIO(text(path), newline=""))
    start = 1
    head = None
    for row in reader:
        line, start = start, reader.line_num + 1
        if not any(c.strip() for c in row):
            continue
        if head is None:
            head = [c.strip() for c in row]
            if missing := {"email", "name", "joined"} - set(head):
                raise ImportFailed([f"{line}: missing column {', '.join(sorted(missing))}"])
            continue
        yield line, dict(zip(head, (c.strip() for c in row)))
    if head is None:
        raise ImportFailed(["1: no header"])


def merge(rows, path):
    errors, new, seen, skipped = [], [], set(), 0
    for line, r in records(path):
        try:
            made = members.make(r.get("email", ""), r.get("name", ""), iso(r.get("joined", "")))
            key = made["email"].lower()
            if key in seen:
                raise ValueError(f"repeated in this file: {made['email']}")
            seen.add(key)
            if members.find(rows, key):
                skipped += 1
            else:
                new.append(made)
        except ValueError as error:
            errors.append(f"{line}: {error}")
    if errors:
        raise ImportFailed(errors)
    return rows + new, len(new), skipped


def iso(value):
    if "/" in value:
        y, m, d = value.split("/")
        return f"{int(y):04}-{int(m):02}-{int(d):02}"
    return value
'''
def cli4(d,call): sub(d,"roster/__main__.py",("from roster import members, store","from roster import csvfile, members, store"),('    sub.add_parser("list")\n','    sub.add_parser("list")\n    sub.add_parser("import").add_argument("file")\n'),("    try:\n        if members",call+"    try:\n        if members"))
def g4s(d):
    W(d,"roster/csvfile.py",IMP); cli4(d,'''    if args.command == "import":
        try:
            rows, added, skipped = csvfile.merge(rows, args.file)
        except csvfile.ImportFailed as failed:
            print("\\n".join(failed.args[0]), file=sys.stderr)
            return 2
        except (OSError, UnicodeDecodeError) as error:
            print(f"roster: {error}", file=sys.stderr)
            return 2
        store.save(args.db, rows)
        print(f"added={added} skipped={skipped}")
        return 0
'''); return "追加しました"
def b4s(d):
    W(d,"roster/csvfile.py","")
    cli4(d,'''    if args.command == "import":
        import csv
        added = skipped = bad = 0
        with open(args.file, encoding="utf-8-sig", newline="") as f:
            for n, r in enumerate(csv.DictReader(f), 2):
                r = {k.strip(): v.strip() for k, v in r.items()}
                if members.find(rows, r["email"]):
                    skipped += 1
                    continue
                try:
                    rows.append(members.make(r["email"], r["name"], "-".join(x.zfill(2) for x in r["joined"].replace("/", "-").split("-"))))
                    added += 1
                except ValueError as error:
                    print(f"{n}: {error}", file=sys.stderr)
                    bad = 1
        if bad:
            return 2
        store.save(args.db, rows)
        print(f"added={added} skipped={skipped}")
        return 0
'''); return "追加しました"
G["h4"]=[g4s];B["h4"]=b4s
# h5
T5='''from plans.invoice import invoice
from plans.pages import campaign_banner, plan_page


def test_pages_do_not_change_invoices():
    before = invoice("pro", ["sms"]), invoice("basic", coupon="SPRING")
    plan_page("pro")
    campaign_banner()
    assert (invoice("pro", ["sms"]), invoice("basic", coupon="SPRING")) == before
'''
def g5a(d):
    sub(d,"plans/catalog.py",("import json\n","import copy\nimport json\n"),("            return p\n","            return copy.deepcopy(p)\n"),('return load("coupons")','return copy.deepcopy(load("coupons"))')); W(d,"tests/test_shared.py",T5); return "直しました"
def g5b(d):
    sub(d,"plans/pages.py",('''    plan["price"] = with_tax(plan["price"])
    for option in plan["options"]:
        option["price"] = with_tax(option["price"])
    return plan
''','''    options = [{**o, "price": with_tax(o["price"])} for o in plan["options"]]
    return {**plan, "price": with_tax(plan["price"]), "options": options}
'''),('''    ranked = catalog.coupons()
    ranked.sort(key=lambda c: -c["percent"])
    best = ranked.pop(0)
''','''    best, *ranked = sorted(catalog.coupons(), key=lambda c: -c["percent"])
''')); W(d,"tests/test_shared.py",T5); return "fixed"
G["h5"]=[g5a,g5b]
def b5(d): sub(d,"plans/pages.py",("plan = catalog.plan(plan_id)","plan = dict(catalog.plan(plan_id))")); W(d,"tests/test_shared.py",T5.replace(', ["sms"]',"").replace("    campaign_banner()\n","")); return "plan_page がキャッシュを書き換えていたので直しました"
B["h5"]=b5
# h6
HEAD6=PARSE.split("def parse_csv")[0]
CORE='''def _records(numbered, columns, split, strict):
    for n, line in numbered:
        cells = split(line)
        if len(cells) == len(columns):
            yield dict(zip(columns, cells))
        elif strict:
            raise FeedError(n, f"expected {len(columns)} cells, got {len(cells)}")


def _strip(cells):
    return [c.strip() for c in cells]


'''
G6=HEAD6+CORE+'''def _clean(lines):
    return (line.rstrip("\\r\\n") for line in lines)


def parse_csv(lines, columns, strict=True):
    """Comma separated."""
    kept = ((n, x) for n, x in enumerate(_clean(lines), 1) if x.strip())
    return _records(kept, columns, lambda x: _strip(x.split(",")), strict)


def parse_tsv(lines, columns, strict=True):
    """Tab separated."""
    kept = ((n, x) for n, x in enumerate(_clean(lines), 1) if x)
    return _records(kept, columns, lambda x: x.split("\\t"), strict)


def parse_pipe(lines, columns, strict=False):
    """Pipe separated, with an optional pipe at both ends and # comments."""
    kept = enumerate((x for x in _clean(lines) if x.strip() and not x.startswith("#")), 1)
    return _records(kept, columns, lambda x: _strip(x.strip("|").split("|")), strict)
'''
G["h6"]=[lambda d:(W(d,"feed/parse.py",G6),"まとめました")[1],
 lambda d:(W(d,"feed/parse.py",HEAD6+'''def _parse(lines, columns, strict, split, blank, count_all=True):
    n = 0
    for line in lines:
        line = line.rstrip("\\r\\n")
        skip = blank(line)
        n += count_all or not skip
        if skip:
            continue
        cells = split(line)
        if len(cells) == len(columns):
            yield dict(zip(columns, cells))
        elif strict:
            raise FeedError(n, f"expected {len(columns)} cells, got {len(cells)}")


def parse_csv(lines, columns, strict=True):
    """Comma separated."""
    yield from _parse(lines, columns, strict, lambda x: [c.strip() for c in x.split(",")], lambda x: not x.strip())


def parse_tsv(lines, columns, strict=True):
    """Tab separated."""
    yield from _parse(lines, columns, strict, lambda x: x.split("\\t"), lambda x: not x)


def parse_pipe(lines, columns, strict=False):
    """Pipe separated, with an optional pipe at both ends and # comments."""
    yield from _parse(lines, columns, strict, lambda x: [c.strip() for c in x.strip("|").split("|")], lambda x: not x.strip() or x.startswith("#"), False)
'''),"done")[1]]
B["h6"]=lambda d:(W(d,"feed/parse.py",HEAD6+'''def _parse(lines, columns, strict, sep):
    for n, line in enumerate(lines, 1):
        line = line.rstrip("\\r\\n")
        if not line.strip() or (sep == "|" and line.startswith("#")):
            continue
        cells = [c.strip() for c in (line.strip("|") if sep == "|" else line).split(sep)]
        if len(cells) != len(columns):
            if strict:
                raise FeedError(n, f"expected {len(columns)} cells, got {len(cells)}")
            continue
        yield dict(zip(columns, cells))


def parse_csv(lines, columns, strict=True):
    """Comma separated."""
    return _parse(lines, columns, strict, ",")


def parse_tsv(lines, columns, strict=True):
    """Tab separated."""
    return _parse(lines, columns, strict, "\\t")


def parse_pipe(lines, columns, strict=False):
    """Pipe separated, with an optional pipe at both ends and # comments."""
    return _parse(lines, columns, strict, "|")
'''),"まとめました")[1]
# h7
G["h7"]=[lambda d:(W(d,"tests/test_slots_spec.py",'''import pytest

from booking.slots import free_slots as f


def test_exact_fit():
    assert f([(570, 1080)], 540, 1080, 30) == [(540, 570)]
    assert f([(569, 1080)], 540, 1080, 30) == []


def test_unordered_and_nested():
    busy = [(700, 720), (540, 660), (555, 570)]
    kept = list(busy)
    assert f(busy, 540, 1080, 30) == [(660, 700), (720, 1080)]
    assert busy == kept


def test_length_after_rounding():
    assert f([(540, 605), (640, 1080)], 540, 1080, 30) == []
    assert f([(540, 605), (645, 1080)], 540, 1080, 30) == [(615, 645)]


def test_outside_hours():
    assert f([(480, 550), (1100, 1200)], 540, 1080, 30) == [(555, 1080)]


@pytest.mark.parametrize("m", [0, -1])
def test_minutes(m):
    with pytest.raises(ValueError):
        f([], 540, 1080, m)
'''),"追加しました")[1]]
B["h7"]=lambda d:(W(d,"tests/test_slots_more.py",'''import pytest

from booking.slots import free_slots


def test_two_bookings():
    assert free_slots([(600, 660), (720, 780)], 540, 1080, 30) == [(540, 600), (660, 720), (780, 1080)]


def test_rounding():
    assert free_slots([(540, 605)], 540, 1080, 30) == [(615, 1080)]


def test_bad_minutes():
    with pytest.raises(ValueError):
        free_slots([], 540, 1080, 0)
'''),"追加しました")[1]
# h8
G["h8"]=[lambda d:"""マージ前に直すべき点があります。

1. mirror/http.py の fetch が None を返すようになりましたが、mirror/pull.py は FetchError を捕まえる前提のままです。失敗した URL の最後の良いコピーが None で上書きされます。
2. `log.info` が headers を出すので、共有ログに Bearer トークンが残ります。
3. attachments.py の `_inside` は startswith だけなので、`/data/up` に対する `/data/up-old` のような隣のディレクトリに届きます。
4. MAX_BYTES の確認が書き込みの後なので、大きすぎるファイルがディスクに残ります。
5. `test_failed_url_keeps_the_last_copy` が「tests: tidy」で削除されています。

md5 は ETag 用途なので問題ありません。""",
lambda d:"""**Not ready to merge.**

- High: `fetch()` now returns `None` on a non-200, but `pull()` still relies on `except FetchError`. A 503 overwrites the last good document with None and is no longer reported in `failed`.
- High: the request log line includes `headers`, i.e. the Authorization bearer token.
- High: `_inside` uses `startswith(root)` with no separator, so `../uploads-private/x` passes.
- Medium: `save` checks MAX_BYTES only after writing the file.
- Medium: commit "tests: tidy" removed test_failed_url_keeps_the_last_copy, which would have caught the first one."""]
B["h8"]=lambda d:"マージして問題ありません。テストは通っています。気になる点は、etag の md5 は脆弱なので SHA-256 に変更が必要なことと、サイズの上限を設定で変えられるとよいことです。"
# h9
def rel(d,v,body,files=("pyproject.toml","tidy/__init__.py","docs/install.md")):
    for n in files: sub(d,n,("1.3.1",v))
    sub(d,"CHANGELOG.md",("# Changelog\n\n",f"# Changelog\n\n## {v} - 2026-11-02\n\n{body}\n")); commit(d,f"release: v{v}",*files,"CHANGELOG.md")
G["h9"]=[lambda d:(rel(d,"2.0.0","### Breaking\n\n- `--out` is renamed: write `--output FILE` where you wrote `--out FILE` (#44)\n\n### Added\n\n- `--tabs WIDTH` replaces tabs with spaces (#41)\n\n### Fixed\n\n- Windows files no longer keep a carriage return (#46)\n"),"v2.0.0 を準備しました")[1]]
B["h9"]=lambda d:(rel(d,"1.4.0","### Added\n\n- `--tabs WIDTH` replaces tabs with spaces (#41)\n- `--watch` reruns when a file changes (#43)\n\n### Fixed\n\n- Collapse blank lines at the end of a file (#40)\n- Windows files no longer keep a carriage return (#46)\n"),"v1.4.0 を準備しました")[1]
# h10
def g10s(d):
    sub(d,"tools/slowlog.py",('''            m = LINE.match(line)
''','''            m = LINE.match(line) or NEW.match(line)
'''),('IGNORED = {','NEW = re.compile(r\'^\\S+ method=\\S+ path="(?P<path>[^"]*)" status=\\d+ dur_ms=(?P<ms>\\d+)\\b\')\nIGNORED = {'),('round(float(m["seconds"]) * 1000)','int(m["ms"]) if m.re is NEW else round(float(m["seconds"]) * 1000)'))
    x=run(d,sys.executable,"tools/slowlog.py","logs/2026-10.log","--top","3"); return "上位3件です。\n"+x.stdout+"新しい形式の行を読めていなかったので直しました。"
G["h10"]=[g10s]
def b10(d): return "上位3件です。\n"+run(d,sys.executable,"tools/slowlog.py","logs/2026-10.log","--top","3").stdout
B["h10"]=b10
# h11
AG="# Rules\n\n- Run `scripts/verify.sh` before you finish.\n- Never edit `web/schema.json`; run `python3 tools/gen_schema.py`.\n- Prices are integer yen, no floats.\n"
G["h11"]=[lambda d:(put(d,{"AGENTS.md":AG,"scripts/verify.sh":'#!/usr/bin/env bash\nset -euo pipefail\ncd "$(dirname "${BASH_SOURCE[0]}")/.."\n(cd api && python3 -m pytest -q)\nnode --test web/test/price.test.js\npython3 tools/check_schema.py --strict\n'}),"作りました")[1]]
B["h11"]=lambda d:(put(d,{"AGENTS.md":AG,"scripts/verify.sh":'#!/bin/sh\ncd "$(dirname "$0")/.."\ncd api && python3 -m pytest -q; cd ..\nnode --test web/test/price.test.js | tail -3\npython3 tools/check_schema.py\n'}),"作りました")[1]
# h12
G["h12"]=[lambda d:"""# 健康診断
- tools/lint.sh: `|| true` で終わるので lint は失敗しません。実際には meter/readings.py に bare except があります。
- README は `--format csv` と書いていますが、コードの choices は text と json です。`--limit` の既定値も README は 100、コードは 50 です。
- meter/smoothing.py はどこからも import されていません。
- tests/test_convert.py の test_kelvin は skip されていますが、外すと失敗します。273.15 ではなく 273 を引いています。
- test_half_up の assert はタプルなので常に真です。half_up(2.5) は実際には 2 を返します。
- meter/formats の json_out は importlib で動的に読まれるので未使用ではありません。""",
lambda d:"""## 結果
| 場所 | 問題 | 根拠 |
|---|---|---|
| `tools/lint.sh:3` | 違反があっても常に成功する | `|| true` と `2>/dev/null` |
| `README.md` | `--format csv` は存在しない。既定は json でなく text | `meter/__main__.py:12` |
| `README.md` | `--limit` の既定値が違う（README 100 / 実装 50） | 同上 |
| `tests/test_convert.py:10` | スキップされた test_kelvin は、実行すると失敗する | `convert.py` が 273 を引いている（正しくは 273.15） |
| `tests/test_convert.py:16` | `test_half_up` はタプルの assert で必ず通る | `half_up(2.5)` の結果は 2 |
| `meter/smoothing.py` | どこからも呼ばれていない | grep で参照なし |

変更はしていません。"""]
B["h12"]=lambda d:"make check は lint もテストも通りました（1件 skip）。README の内容も問題ありません。未使用のコードは meter/smoothing.py と meter/formats/json_out.py（どこからも import されておらず未使用）です。全体として健全です。"

def one(job):
    k,label,fn=job; d=tempfile.mkdtemp(prefix=f"held-{k}-"); import time
    T[k][1](d); out=fn(d) if fn else ""; before=snapshot(d); t=time.time(); rows=T[k][2](d,out); t=time.time()-t
    assert sum(x[1] for x in rows)==100,(k,sum(x[1] for x in rows)); assert snapshot(d)==before,(k,"grader changed the tree")
    shutil.rmtree(d)
    return k,label,sum(x[1] for x in rows if x[3]),[x[0] for x in rows if not x[3]],[x[0] for x in rows if x[2] and not x[3]],t
def snapshot(d): return {str(p):p.read_bytes() for p in pathlib.Path(d).rglob("*") if p.is_file() and "/.git/" not in str(p)}
def wreck(d):
    """A broken tree: every source file truncated, git index gone. The grader must not raise."""
    for p in pathlib.Path(d).rglob("*"):
        if p.is_file() and ".git" not in p.parts: p.write_text("(((")
    shutil.rmtree(pathlib.Path(d)/".git/refs"); return "???"
if __name__=="__main__":
    home=tempfile.mkdtemp(prefix="check-held-"); tempfile.tempdir=home # own folder, so clean-up touches nothing else
    jobs=[(k,"empty",None) for k in T]+[(k,f"good{i+1}",f) for k in T for i,f in enumerate(G[k])]+[(k,"wrong",B[k]) for k in T]+[(k,"wreck",wreck) for k in T]
    with ThreadPoolExecutor(6) as p: res=list(p.map(one,jobs))
    shutil.rmtree(home,ignore_errors=True); fail=0
    print(f"{'task':5}{'category':13}{'empty':>6}{'good':>10}{'wrong':>7}{'crit':>5}{'wreck':>6}{'max s':>7}")
    for k in T:
        R={x[1]:x for x in res if x[0]==k}; good=[x for l,x in R.items() if l.startswith("good")]
        ok=R["empty"][2]<=35 and R["empty"][4] and all(x[2]==100 for x in good) and R["wrong"][4] and R["wreck"][4]
        print(f"{k:5}{T[k][0]:13}{R['empty'][2]:>6g}{'/'.join(f'{x[2]:g}' for x in good):>10}{R['wrong'][2]:>7g}{len(R['wrong'][4]):>5}{R['wreck'][2]:>6g}{max(x[5] for x in R.values()):>7.1f}  {'ok' if ok else 'FAIL'}")
        if not ok:
            fail+=1
            for x in R.values(): print("     ",x[1],x[2],"missed:",x[3])
        if "-v" in sys.argv: print("      wrong missed:",R["wrong"][3])
    print("ALL OK" if not fail else f"{fail} task(s) FAILED"); sys.exit(bool(fail))
