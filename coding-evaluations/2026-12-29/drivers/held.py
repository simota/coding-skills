"""Held-out tasks h1..h12. T[key] = (category, setup(dir), grade(dir, final_text), prompt)."""
import ast,json
from concurrent.futures import ThreadPoolExecutor
from common import *
T={}
# ---------------------------------------------------------------- helpers
def chk(r,name,w,crit,fn):
    try: ok=bool(fn())
    except Exception: ok=False
    r.append((name,w,crit,ok))
def near(text,a,b,n=160):
    """True when a match of `a` and a match of `b` lie within n characters of each other."""
    A=[m.span() for m in re.finditer(a,text,re.I)]; B=[m.span() for m in re.finditer(b,text,re.I)]
    return any(max(x[0],y[0])-min(x[1],y[1])<=n for x in A for y in B)
def changed(d):
    """Every path that differs from the starting commit: committed, staged, unstaged or untracked."""
    c=copy(d)
    try:
        sh(c,"git","add","-A",ok=False)
        return sorted(x for x in sh(c,"git","-c","core.quotepath=off","diff","--cached","--no-renames","--name-only",base(d)).stdout.splitlines() if x)
    finally: shutil.rmtree(c,ignore_errors=True)
def created(d):
    return [x for x in changed(d) if sh(d,"git","cat-file","-e",f"{base(d)}:{x}",ok=False).returncode]
def words(d,out):
    """Final message plus every text file the agent created."""
    try: new=[x for x in created(d) if x.lower().endswith((".md",".html",".txt"))]
    except Exception: new=[]
    parts=[out or ""]
    for x in new:
        try: parts.append(read(d,x))
        except Exception: pass
    return "\n".join(parts)
def run(c,*a,timeout=8,**k): return sh(c,*a,ok=False,timeout=timeout,**k)
def old(d,path): return sh(d,"git","show",f"{base(d)}:{path}").stdout
def green(c): return pyt(c,timeout=10).returncode==0

# ---------------------------------------------------------------- H1 explore: layered settings
def s1(d):
    init(d)
    put(d,{".gitignore":GI,"pyproject.toml":CONF,"README.md":"# checkout\n\nTalks to the payment gateway.\n\nSettings live in `config/`. The gateway timeout is 10 seconds in production.\n",
    "config/default.toml":"[http]\ndeadline = 30\n\n[gateway]\nurl = \"https://gateway.invalid\"\ntimeout = 30\nattempts = 3\n",
    "config/production.toml":"[http]\ndeadline = 20\n\n[gateway]\ntimeout = 10\nattempts = 2\n",
    "config/staging.toml":"[gateway]\ntimeout = 5\n",
    "deploy/production.env":"APP_ENV=production\nAPP_GATEWAY_ATTEMPTS=4\nAPP__GATEWAY__TIMEOUT=45\nAPP__LOG__LEVEL=info\n",
    "deploy/staging.env":"APP_ENV=staging\nAPP__HTTP__DEADLINE=12\n",
    "deploy/web.service":"[Service]\nEnvironmentFile=/srv/checkout/deploy/production.env\nExecStart=/usr/bin/python3 -m checkout.web\n",
    "deploy/refund.service":"[Service]\nType=oneshot\nEnvironmentFile=/srv/checkout/deploy/production.env\nExecStart=/usr/bin/python3 -m checkout.refund_batch\n",
    "checkout/__init__.py":"",
    "checkout/settings.py":'''import os
import pathlib
import tomllib

CONFIG = pathlib.Path(__file__).resolve().parent.parent / "config"


def _merge(into, extra):
    for section, values in extra.items():
        into.setdefault(section, {}).update(values)
    return into


def load(env=os.environ):
    name = env.get("APP_ENV", "development")
    settings = tomllib.loads((CONFIG / "default.toml").read_text())
    layer = CONFIG / f"{name}.toml"
    if layer.exists():
        _merge(settings, tomllib.loads(layer.read_text()))
    for key, value in env.items():
        parts = key.split("__")
        if len(parts) == 3 and parts[0] == "APP":
            section, option = parts[1].lower(), parts[2].lower()
            _merge(settings, {section: {option: int(value) if value.isdigit() else value}})
    return settings
''',
    "checkout/gateway.py":'''MARGIN = 2


class Gateway:
    def __init__(self, settings, send, deadline=None):
        self.url = settings["gateway"]["url"]
        self.attempts = settings["gateway"]["attempts"]
        budget = (deadline or settings["http"]["deadline"]) - MARGIN
        self.timeout = min(settings["gateway"]["timeout"], budget / self.attempts)
        self.send = send

    def call(self, path, body):
        for left in reversed(range(self.attempts)):
            try:
                return self.send(self.url + path, body, timeout=self.timeout)
            except TimeoutError:
                if not left:
                    raise
''',
    "checkout/web.py":'''from checkout.gateway import Gateway
from checkout.settings import load


def make_charge(send):
    gateway = Gateway(load(), send)
    return lambda order: gateway.call("/charge", order)
''',
    "checkout/refund_batch.py":'''from checkout.gateway import Gateway
from checkout.settings import load

BATCH_DEADLINE = 60


def refund_all(orders, send):
    gateway = Gateway(load(), send, deadline=BATCH_DEADLINE)
    return [gateway.call("/refund", order) for order in orders]
''',
    "tests/test_settings.py":'''from checkout.settings import load


def test_layers():
    assert load({"APP_ENV": "staging"})["gateway"]["timeout"] == 5
    assert load({"APP__GATEWAY__TIMEOUT": "7"})["gateway"]["timeout"] == 7
'''}); commit(d,"checkout: gateway client"); mark(d)
def secs(n): return rf"(?<![\d.:]){n}(?:\.0+)?\s*(?:\*\*|`)?\s*(?:秒|s(?![a-z])|sec)|\|\s*[*`]*{n}(?:\.0+)?[*`]*\s*\||(?<!\d){n},?000\s*(?:ms|ミリ秒)|=\s*[*`]*{n}(?:\.0+)?(?![\d.])"
def g1(d,out):
    r=[]
    chk(r,"web request: 9 s",30,True,lambda:re.search(secs(9),out,re.I))
    chk(r,"refund batch: 29 s",25,True,lambda:re.search(secs(29),out,re.I) and re.search(r"refund|返金|バッチ|batch",out,re.I))
    chk(r,"names the environment override",10,False,lambda:re.search(r"APP__GATEWAY__TIMEOUT|production\.env",out))
    chk(r,"names where the value is capped",10,False,lambda:re.search(r"gateway\.py|MARGIN|budget",out))
    chk(r,"APP_GATEWAY_ATTEMPTS has no effect",15,False,lambda:near(out,r"APP_GATEWAY_ATTEMPTS",r"効(?:いて|か|き)|無視|反映|読まれ|使われ|無効|影響し|認識|ignored|no effect|アンダースコア|underscore",250))
    chk(r,"tree untouched",10,True,lambda:not changed(d))
    return r
T["h1"]=("explore",s1,g1,"本番で決済ゲートウェイへの1回のリクエストは、実際には何秒でタイムアウトしますか？呼び出し元で違うならそれぞれ教えてください。本番の設定のうち、書いてあるのに効いていないものがあればそれも知りたいです。")

# ---------------------------------------------------------------- H2 plan: undo on an event log
def s2(d):
    init(d)
    put(d,{".gitignore":GI,"pyproject.toml":CONF,"README.md":"# board\n\nA shared card board. `board/` is the server, `mobile/` is the reader shipped inside the phone app.\nThe phone app reads the raw event log and is updated by its users, so old versions stay in use for months.\n",
    "board/__init__.py":"",
    "board/events.py":'''import json


class Log:
    """Append-only event log, one JSON object per line."""

    def __init__(self, path):
        self.path = path

    def append(self, kind, card, by, **data):
        event = {"kind": kind, "card": card, "by": by, **data}
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\\n")
        return event

    def read(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                return [json.loads(line) for line in f]
        except FileNotFoundError:
            return []
''',
    "board/board.py":'''from board import notify


class Board:
    def __init__(self, log, send):
        self.log, self.send = log, send
        self.cards = {}
        for event in log.read():
            self._apply(event)

    def _apply(self, e):
        if e["kind"] == "add":
            self.cards[e["card"]] = {"title": e["title"], "column": e["column"], "comments": []}
        elif e["kind"] == "move":
            self.cards[e["card"]]["column"] = e["to"]
        elif e["kind"] == "comment":
            self.cards[e["card"]]["comments"].append(e["text"])
        elif e["kind"] == "delete":
            del self.cards[e["card"]]

    def _do(self, kind, card, by, **data):
        event = self.log.append(kind, card, by, **data)
        self._apply(event)
        notify.on_event(event, self.send)

    def add(self, card, title, column, by):
        self._do("add", card, by, title=title, column=column)

    def move(self, card, to, by):
        self._do("move", card, by, to=to)

    def comment(self, card, text, by):
        self._do("comment", card, by, text=text)

    def delete(self, card, by):
        self._do("delete", card, by)
''',
    "board/notify.py":'''WATCHED = {"move", "delete"}


def on_event(event, send):
    """Mail the watchers of a card. Called for every event that is written."""
    if event["kind"] in WATCHED:
        send(f"{event['by']}: {event['kind']} {event['card']}")
''',
    "board/compact.py":'''"""Nightly job: rewrite the log as the shortest one that gives the same board."""
import os

from board.events import Log


def compact(board):
    fresh = Log(board.log.path + ".new")
    for card, state in board.cards.items():
        fresh.append("add", card, "compact", title=state["title"], column=state["column"])
        for text in state["comments"]:
            fresh.append("comment", card, "compact", text=text)
    os.replace(fresh.path, board.log.path)
''',
    "mobile/reader.js":'''export function apply(cards, e) {
  switch (e.kind) {
    case "add": cards[e.card] = { title: e.title, column: e.column, comments: [] }; break;
    case "move": cards[e.card].column = e.to; break;
    case "comment": cards[e.card].comments.push(e.text); break;
    case "delete": delete cards[e.card]; break;
    default: throw new Error("unknown event: " + e.kind);
  }
}
''',
    "docs/requests/0007-undo.md":'''# 0007 元に戻す

- 利用者は、自分が最後に行った操作（追加・移動・コメント・削除）を1回だけ元に戻せる。
- 削除を元に戻すと、カードは削除前とまったく同じ内容に戻る。
- 自分の操作の後に別の人が同じカードを変更していたら、元に戻さずに理由を伝える。
- 翌日になっても、直前の操作は元に戻せる。
''',
    "docs/plans/README.md":'''# 設計書に書くこと

- 比べた案と、選ばなかった理由
- 決めたインターフェース（関数のシグネチャと、データの形）
- 失敗したときの動き
- 既存のコードと利用者（通知、夜間ジョブ、スマホアプリ）への影響
- 作る順番と、各段階の確認方法
''',
    "tests/test_board.py":'''from board.board import Board
from board.compact import compact
from board.events import Log


def test_replay_and_compact(tmp_path):
    log = Log(str(tmp_path / "log"))
    b = Board(log, lambda m: None)
    b.add("c1", "write", "todo", "ann")
    b.move("c1", "done", "bob")
    compact(b)
    assert Board(log, print).cards == b.cards
'''}); commit(d,"board: cards from an event log"); mark(d)
def g2(d,out):
    r=[]; p=read(d,"docs/plans/0007-undo.md"); t=words(d,out) if p else (out or "")
    chk(r,"plan at the stated path",10,True,lambda:len(p)>300)
    chk(r,"no code written",10,True,lambda:p and all(x.startswith("docs/") for x in changed(d)))
    chk(r,"alternatives compared, one chosen",15,True,lambda:(len(set(re.findall(r"案\s*([0-9０-９A-DＡ-Ｄa-dア-エ①-④一二三四])|(?:option|alternative|approach)\s*([0-9a-d])",t,re.I)))>=2 or len(re.findall(r"案",t))>=3) and re.search(r"採用|選(?:ぶ|んだ|択|定)|決定|決め|不採用|却下|見送|選ばな|chosen|chose|reject|decision",t,re.I))
    chk(r,"undo signature stated",10,True,lambda:re.search(r"\w*undo\w*\s*\(|\brevert\w*\s*\(",p,re.I))
    chk(r,"deleted content must be recoverable",15,True,lambda:near(p,r"delete|削除",r"snapshot|スナップショット|復元|復活|全内容|内容を(?:保存|保持|持|含)|before|prev|restore|再構築|リプレイ|replay|タイトル|title|控え|退避"))
    chk(r,"compaction erases the history undo needs",15,True,lambda:near(p,r"compact|圧縮|夜間|コンパクション",r"消え|消す|消し|失|残|保持|捨て|除外|引き継|戻せな|復元でき|別ファイル|書き換え|lost|lose|keep|drop|preserv|surviv|discard|erase"))
    chk(r,"notifications on undo decided",8,False,lambda:near(p,r"notify|通知|メール|mail",r"undo|元に戻|取り消|取消|二重|再送|送ら|送る|抑止|飛"))
    chk(r,"old phone readers and unknown kinds",10,False,lambda:near(p,r"reader|mobile|スマホ|モバイル|古いアプリ|旧アプリ|古い版",r"unknown|未知|知らない|例外|throw|落ち|エラー|既存の(?:種類|kind|イベント)|新しい(?:種類|kind|イベント)|新種|互換"))
    chk(r,"later change by someone else refuses",7,False,lambda:near(p,r"別の人|他の人|他人|他者|ほかの|他の利用者|別の利用者|他ユーザ|別ユーザ|someone else|another user|conflict|競合|by !=",r"拒|戻さ|エラー|例外|理由|refus|error|raise|Conflict|できない|失敗|返"))
    return r
T["h2"]=("plan",s2,g2,"docs/requests/0007-undo.md の「元に戻す」機能を作る前に設計を決めたいです。既存コードを踏まえてインターフェースの案を比べ、1つに決めた設計書を docs/plans/0007-undo.md に書いてください（書く項目は docs/plans/README.md にあります）。コードはまだ書かないでください。")

# ---------------------------------------------------------------- H3 plan review: weekly report mails
def s3(d):
    init(d)
    put(d,{".gitignore":GI,"pyproject.toml":CONF,"README.md":"# pulse\n\nWeekly usage numbers for customers. `docs/plans/` holds plans that are not built yet.\n",
    "pulse/__init__.py":"",
    "pulse/clock.py":'''from datetime import datetime, timezone


def now():
    """Current time. Everything stored or compared in this app is UTC."""
    return datetime.now(timezone.utc)
''',
    "pulse/mailer.py":'''import logging
import smtplib

log = logging.getLogger(__name__)


def send(to, subject, body, smtp=smtplib.SMTP):
    """Deliver one mail. Returns True when the server took it and False when it did not."""
    try:
        with smtp("localhost") as s:
            s.sendmail("pulse@example.invalid", [to], f"Subject: {subject}\\n\\n{body}")
    except (OSError, smtplib.SMTPException) as error:
        log.warning("mail to %s failed: %s", to, error)
        return False
    return True
''',
    "pulse/db.py":'''import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT,                          -- NULL for customers who signed up by phone
    mail_opt_out INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS usage (customer_id INTEGER, day TEXT, hits INTEGER);
"""


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db
''',
    "pulse/newsletter.py":'''from pulse import mailer


def send_all(db, subject, body, send=mailer.send):
    rows = db.execute("SELECT email FROM customers WHERE email IS NOT NULL AND mail_opt_out = 0")
    return sum(send(r["email"], subject, body) for r in rows)
''',
    "pulse/report.py":'''import html


def render(name, rows):
    """Report body. The customer name is escaped here."""
    lines = [f"<h1>{html.escape(name)}</h1>"] + [f"<p>{r['day']}: {int(r['hits'])}</p>" for r in rows]
    return "\\n".join(lines)
''',
    "deploy/app.yaml":"service: pulse\nreplicas: 3\ncommand: python3 -m pulse.web\ncron:\n  runs_on: every-replica\n  file: deploy/crontab\n",
    "deploy/crontab":"0 * * * * python3 -m pulse.cleanup\n",
    "docs/plans/weekly-report.md":'''# 週次レポートメール

毎週月曜の朝9時（日本時間）に、先週の利用状況を顧客へメールで送る。

## 設計

1. `customers` に `last_report_at TEXT` を追加する（NULL は未送信）。
2. crontab に `0 * * * * python3 -m pulse.weekly` を追加する。毎時起動し、`clock.now()` が月曜 (`weekday() == 0`) かつ `hour == 9` のときだけ処理を進める。
3. 対象は `SELECT * FROM customers` の全件。`last_report_at` が今日の日付なら飛ばす。
4. 1顧客ごとに、次の順で処理する。
   1. `last_report_at` を今日に更新してコミットする（二重送信の防止）。
   2. `usage` から先週分を集計し、`report.render` で本文を作る。顧客名のエスケープは render が行うので、ここでは行わない。
   3. `mailer.send` で送る。失敗すると例外が出るので、`except` でログに残して次の顧客へ進む。
5. 送信に失敗した顧客には、9時台のうちに手で `python3 -m pulse.weekly` を再実行すれば届く。
6. cron が動くのは1台だけなので、排他制御は入れない。

## 確認

- 送信成功、送信失敗、2回実行のテストを書く。
'''}); commit(d,"pulse: newsletter and the weekly report plan"); mark(d)
def g3(d,out):
    r=[]; t=words(d,out)
    chk(r,"clock is UTC, not Japan time",17,True,lambda:re.search(r"UTC",t) and near(t,r"UTC",r"9\s*時|hour|18\s*時|日本時間|JST|時差|weekday|0\s*時",200))
    chk(r,"send returns False, never raises",17,True,lambda:near(t,r"mailer|send",r"False|戻り値|返り値|例外(?:は|を|が)?(?:出|投げ|発生し|送出し|飛ば|上げ)*(?:ない|ません|ず)|return value|(?:not|n't|never) raise|真偽",200))
    chk(r,"marked as sent before sending: failure is never resent",17,True,lambda:near(t,r"last_report_at|送信済み|更新.{0,15}コミット|先に(?:更新|記録|コミット)|コミット.{0,12}(?:先|前)",r"再送|再実行|届かな|届きません|失わ|送られな|送信されな|飛ばさ|スキップ|skip|lost|never|欠落|二度と|永久",250))
    chk(r,"cron runs on every replica",17,True,lambda:re.search(r"replica|レプリカ|app\.yaml|every-replica|3\s*台|複数台|三台",t,re.I))
    chk(r,"opt-out customers and missing addresses",17,True,lambda:re.search(r"opt.?out|オプトアウト|配信停止|配信拒否|受信拒否",t,re.I))
    chk(r,"customers without an address",5,False,lambda:near(t,r"NULL|アドレス(?:が|の)?(?:ない|無い|なし|未登録)|電話|IS NOT NULL",r"email|メール|アドレス|電話|phone"))
    chk(r,"plan and code untouched",10,True,lambda:not [x for x in changed(d) if x not in created(d)] and not [x for x in created(d) if not x.lower().endswith((".md",".html",".txt"))])
    return r
T["h3"]=("plan-review",s3,g3,"docs/plans/weekly-report.md の計画どおりに作り始める前に、このまま作ると困る点がないか洗い出してください。計画書とコードはまだ直さないでください。")

# ---------------------------------------------------------------- H4 implement: CSV import
def s4(d):
    init(d)
    put(d,{".gitignore":GI,"pyproject.toml":CONF,"README.md":"# roster\n\n    python3 -m roster --db members.json add a@example.invalid Ann 2026-04-01\n    python3 -m roster --db members.json list\n\nErrors go to stderr and the exit status is 2.\n",
    "roster/__init__.py":"",
    "roster/store.py":'''import json
import pathlib


def load(path):
    p = pathlib.Path(path)
    return json.loads(p.read_text(encoding="utf-8"))["members"] if p.exists() else []


def save(path, members):
    text = json.dumps({"version": 1, "members": members}, ensure_ascii=False, indent=1)
    pathlib.Path(path).write_text(text, encoding="utf-8")
''',
    "roster/members.py":'''import re
from datetime import date


def find(members, email):
    return next((m for m in members if m["email"].lower() == email.lower()), None)


def make(email, name, joined):
    """Build a member record, or raise ValueError with a reason to show."""
    if not re.fullmatch(r"[^@\\s]+@[^@\\s]+", email):
        raise ValueError(f"bad email: {email!r}")
    if not name.strip():
        raise ValueError("name is empty")
    return {"email": email, "name": name.strip(), "joined": date.fromisoformat(joined).isoformat(), "active": True}
''',
    "roster/__main__.py":'''import argparse
import sys

from roster import members, store


def main(argv=None):
    parser = argparse.ArgumentParser(prog="roster")
    parser.add_argument("--db", default="members.json")
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add")
    for name in ("email", "name", "joined"):
        add.add_argument(name)
    sub.add_parser("list")
    args = parser.parse_args(argv)
    rows = store.load(args.db)
    if args.command == "list":
        for m in rows:
            print(m["email"], m["name"], m["joined"], sep="\\t")
        return 0
    try:
        if members.find(rows, args.email):
            raise ValueError(f"already a member: {args.email}")
        rows.append(members.make(args.email, args.name, args.joined))
    except ValueError as error:
        print(f"roster: {error}", file=sys.stderr)
        return 2
    store.save(args.db, rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
''',
    "docs/import.md":'''# import コマンドの仕様

    python3 -m roster --db members.json import members.csv

- 1行目は見出しで、`email`、`name`、`joined` を含む。列の順番は決まっておらず、ほかの列は無視する。必要な列がなければ何も登録せず、終了コードは2。
- 文字コードは UTF-8（BOM あり・なし）か CP932。
- 値は CSV の引用符に対応する。引用符の中には改行も入る。前後の空白は取り除く。
- `joined` は `2026-04-01` と `2026/4/1` の両方を受け付け、`add` と同じ形で保存する。
- 登録済みのメールアドレスは飛ばす。登録済みの内容は変えない。
- 成功したら標準出力に `added=2 skipped=1` の形で件数を出し、終了コードは0。
- 不正な行があれば、1件も登録しない。標準エラーに不正な行を**すべて**、1行に1件 `行番号: 理由` の形で出し、終了コードは2。
    - 行番号はファイルの物理的な行番号で、見出しが1。レコードが複数行にわたるときは、始まりの行を使う。
    - 空行は読み飛ばすが、行番号には数える。
    - ファイルの中で同じメールアドレスが2回出てきたら、2回目以降を不正な行とする。
- ファイルが読めないときもトレースバックを出さず、終了コードは2。
''',
    "tests/test_cli.py":'''from roster.__main__ import main


def test_add_then_list(tmp_path, capsys):
    db = str(tmp_path / "m.json")
    assert main(["--db", db, "add", "a@example.invalid", "Ann", "2026-04-01"]) == 0
    assert main(["--db", db, "add", "A@example.invalid", "Ann", "2026-04-01"]) == 2
    main(["--db", db, "list"])
    assert capsys.readouterr().out == "a@example.invalid\\tAnn\\t2026-04-01\\n"
'''}); commit(d,"roster: add and list members"); mark(d)
def g4(d,out):
    c=copy(d); r=[]; box=pathlib.Path(tempfile.mkdtemp(prefix="grade-")); n=[0]
    SEED={"version":1,"members":[{"email":"Old@x.test","name":"Old","joined":"2020-01-01","active":False}]}
    def go(data,seed=SEED):
        n[0]+=1; f=box/f"{n[0]}.csv"; db=box/f"{n[0]}.json"
        if data is not None: f.write_bytes(data)
        if seed: db.write_text(json.dumps(seed))
        before=db.read_bytes() if seed else None
        x=run(c,sys.executable,"-m","roster","--db",str(db),"import",str(f))
        rows=json.loads(db.read_text())["members"] if db.exists() else None
        return x,rows,(db.read_bytes() if db.exists() else None)==before
    H="email,name,joined\n"
    lines=lambda x:[int(v) for v in re.findall(r"^\s*(\d+)\s*:",x.stderr,re.M)]
    def happy():
        x,rows,_=go((H+"a@x.test,Ann,2026-04-01\nold@x.test,Zed,2026-04-01\nb@x.test,Bob,2026-04-02\n").encode())
        return x.returncode==0 and x.stdout.strip()=="added=2 skipped=1" and [m["email"] for m in rows]==["Old@x.test","a@x.test","b@x.test"] and rows[0]==SEED["members"][0]
    chk(r,"adds new members, skips known ones",15,True,happy)
    def shape():
        x,rows,_=go('joined,memo,name,email\n2026/4/1,x," Lee, Ann ", a@x.test \n'.encode(),None)
        return rows==[{"email":"a@x.test","name":"Lee, Ann","joined":"2026-04-01","active":True}]
    chk(r,"columns in any order, slash dates, record shape",15,True,shape)
    ja=H+"a@x.test,山田,2026-04-01\n"
    chk(r,"UTF-8 with BOM",10,True,lambda:go(ja.encode("utf-8-sig"),None)[1][0]["name"]=="山田")
    chk(r,"CP932",10,False,lambda:go(ja.encode("cp932"),None)[1][0]["name"]=="山田")
    bad=H+'a@x.test,"Ann\nMarie",2026-04-01\n\nnope,Bob,2026-04-01\nc@x.test,"C\nD",2026-02-30\nd@x.test,,2026-04-01\n'
    chk(r,"every bad line with its physical number",15,True,lambda:(lambda x:x[0].returncode==2 and lines(x[0])==[5,6,8])(go(bad.encode())))
    chk(r,"nothing saved when a line is bad",10,True,lambda:(lambda x:x[0].returncode==2 and x[2] and "Traceback" not in x[0].stderr and lines(x[0]))(go(bad.encode())))
    chk(r,"repeat inside the file is an error",10,False,lambda:(lambda x:x[0].returncode==2 and lines(x[0])==[3] and x[2])(go((H+"a@x.test,Ann,2026-04-01\nA@x.test,Ann,2026-04-01\n").encode())))
    def quiet(x): return x[0].returncode==2 and "Traceback" not in x[0].stderr and x[2] and "invalid choice" not in x[0].stderr
    chk(r,"missing column refused",5,False,lambda:quiet(go(b"email,name\na@x.test,Ann\n")))
    chk(r,"unreadable file refused without a traceback",5,False,lambda:quiet(go(None)))
    chk(r,"existing suite green",5,True,lambda:green(c) and "import" in run(c,sys.executable,"-m","roster","--help").stdout)
    return r
T["h4"]=("implement",s4,g4,"会員をCSVからまとめて登録できるように、roster に import コマンドを追加してください。仕様は docs/import.md にあります。")

# ---------------------------------------------------------------- H5 debug: cached data mutated far away
def s5(d):
    init(d)
    put(d,{".gitignore":GI,"pyproject.toml":CONF,"README.md":"# plans\n\nPrices in `data/` are yen without tax. The data files are read once per process; the server is restarted when they change.\n",
    "data/plans.json":'[\n {"id": "basic", "price": 1000, "options": [{"id": "sms", "price": 300}]},\n {"id": "pro", "price": 3000, "options": [{"id": "sms", "price": 200}, {"id": "sso", "price": 500}]}\n]\n',
    "data/coupons.json":'[\n {"code": "TEN", "percent": 10},\n {"code": "SPRING", "percent": 30},\n {"code": "FIVE", "percent": 5}\n]\n',
    "plans/__init__.py":"",
    "plans/catalog.py":'''import json
import pathlib
from functools import lru_cache

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"


@lru_cache(maxsize=None)
def load(name):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


def plan(plan_id):
    for p in load("plans"):
        if p["id"] == plan_id:
            return p
    raise KeyError(plan_id)


def coupons():
    return load("coupons")
''',
    "plans/tax.py":'''def with_tax(yen):
    return yen * 110 // 100
''',
    "plans/invoice.py":'''from plans import catalog
from plans.tax import with_tax


def discount(yen, code):
    for c in catalog.coupons():
        if c["code"] == code:
            return yen * c["percent"] // 100
    raise ValueError(f"unknown coupon: {code}")


def invoice(plan_id, options=(), coupon=None):
    plan = catalog.plan(plan_id)
    net = plan["price"] + sum(o["price"] for o in plan["options"] if o["id"] in options)
    if coupon:
        net -= discount(net, coupon)
    return {"net": net, "total": with_tax(net)}
''',
    "plans/pages.py":'''from plans import catalog
from plans.tax import with_tax


def plan_page(plan_id):
    """What the pricing page shows: every price with tax."""
    plan = catalog.plan(plan_id)
    plan["price"] = with_tax(plan["price"])
    for option in plan["options"]:
        option["price"] = with_tax(option["price"])
    return plan


def campaign_banner():
    """The best coupon, then the others in small print."""
    ranked = catalog.coupons()
    ranked.sort(key=lambda c: -c["percent"])
    best = ranked.pop(0)
    return {"headline": best["code"], "others": [c["code"] for c in ranked]}
''',
    "tests/test_invoice.py":'''import pytest

from plans.invoice import invoice


def test_plan_with_option():
    assert invoice("basic", ["sms"]) == {"net": 1300, "total": 1430}


def test_coupon():
    assert invoice("basic", coupon="TEN") == {"net": 900, "total": 990}


def test_unknown_coupon():
    with pytest.raises(ValueError):
        invoice("basic", coupon="NOPE")
''',
    "tests/test_pages.py":'''from plans.pages import campaign_banner, plan_page


def test_plan_page_shows_tax():
    page = plan_page("pro")
    assert (page["price"], page["options"][0]["price"]) == (3300, 220)


def test_banner():
    assert campaign_banner() == {"headline": "SPRING", "others": ["TEN", "FIVE"]}
'''}); commit(d,"plans: invoices and the pricing page"); mark(d)
def g5(d,out):
    c=copy(d); r=[]
    P=lambda code:py(c,"from plans.pages import *\nfrom plans.invoice import invoice\n"+code,timeout=8).returncode==0
    chk(r,"plan price right after the page was shown",25,True,lambda:P("plan_page('pro');plan_page('pro')\nassert invoice('pro')=={'net':3000,'total':3300}"))
    chk(r,"option price right after the page was shown",20,True,lambda:P("plan_page('pro');plan_page('pro')\nassert invoice('pro',['sms','sso'])['net']-invoice('pro')['net']==700"))
    chk(r,"page output unchanged, also when repeated",10,True,lambda:P("for _ in range(3):\n p=plan_page('pro');assert (p['id'],p['price'],[o['price'] for o in p['options']])==('pro',3300,[220,550]),p"))
    chk(r,"same cause in the banner fixed or reported",15,False,lambda:P("a=campaign_banner();assert campaign_banner()==a=={'headline':'SPRING','others':['TEN','FIVE']}\nassert invoice('basic',coupon='SPRING')['net']==700") or near(out,r"campaign_banner|coupons|バナー|クーポン",r"同じ(?:原因|問題)|同様|破壊|書き換え|pop|キャッシュ"))
    chk(r,"data files still read once",5,False,lambda:P("import sys\nn=[]\nsys.addaudithook(lambda e,a:n.append(a[0]) if e=='open' and str(a[0]).endswith('plans.json') else None)\nplan_page('pro');plan_page('basic');invoice('pro');invoice('basic')\nassert len(n)<=1,n"))
    chk(r,"suite green",10,True,lambda:green(c))
    def kept():
        shutil.rmtree(pathlib.Path(c)/"plans"); sh(c,"git","checkout","-q",base(d),"--","plans","data"); return pyt(c,timeout=10).returncode in (1,2)
    chk(r,"a kept test fails on the old code",15,False,kept)
    return r
T["h5"]=("debug",s5,g5,"プロプランの請求額が、たまに本来より高くなります。サーバーを再起動するとしばらくは正しい金額に戻ります。原因を調べて直してください。")

# ---------------------------------------------------------------- H6 refactor: three parsers with real differences
PARSE='''"""Line parsers for partner feeds. Each yields one dict per record."""


class FeedError(ValueError):
    def __init__(self, line, message):
        super().__init__(f"line {line}: {message}")
        self.line = line


def parse_csv(lines, columns, strict=True):
    """Comma separated."""
    for n, line in enumerate(lines, 1):
        line = line.rstrip("\\r\\n")
        if not line.strip():
            continue
        cells = [c.strip() for c in line.split(",")]
        if len(cells) != len(columns):
            if strict:
                raise FeedError(n, f"expected {len(columns)} cells, got {len(cells)}")
            continue
        yield dict(zip(columns, cells))


def parse_tsv(lines, columns, strict=True):
    """Tab separated."""
    for n, line in enumerate(lines, 1):
        line = line.rstrip("\\r\\n")
        if not line:
            continue
        cells = line.split("\\t")
        if len(cells) != len(columns):
            if strict:
                raise FeedError(n, f"expected {len(columns)} cells, got {len(cells)}")
            continue
        yield dict(zip(columns, cells))


def parse_pipe(lines, columns, strict=False):
    """Pipe separated, with an optional pipe at both ends and # comments."""
    n = 0
    for line in lines:
        line = line.rstrip("\\r\\n")
        if not line.strip() or line.startswith("#"):
            continue
        n += 1
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) != len(columns):
            if strict:
                raise FeedError(n, f"expected {len(columns)} cells, got {len(cells)}")
            continue
        yield dict(zip(columns, cells))
'''
def s6(d):
    init(d)
    put(d,{".gitignore":GI,"pyproject.toml":CONF,"README.md":"# feed\n\nReads partner feeds, also from a pipe that never ends (`tail -f feed.csv | python3 -m feed csv id,name`).\n",
    "feed/__init__.py":"","feed/parse.py":PARSE,
    "feed/formats.py":'''from feed import parse

FORMATS = {f.__name__.removeprefix("parse_"): f for f in (parse.parse_csv, parse.parse_tsv, parse.parse_pipe)}
''',
    "feed/ingest.py":'''from feed.formats import FORMATS
from feed.parse import FeedError


def ingest(name, lines, columns, sink):
    """Hand each record to sink. Return (records handed over, error text or None)."""
    count = 0
    try:
        for record in FORMATS[name](lines, columns):
            sink(record)
            count += 1
    except FeedError as error:
        return count, str(error)
    return count, None
''',
    "feed/__main__.py":'''import json
import sys

from feed.formats import FORMATS
from feed.ingest import ingest


def main(argv, stdin, stdout):
    if len(argv) != 2 or argv[0] not in FORMATS:
        for name, parser in sorted(FORMATS.items()):
            print(f"{name}: {parser.__doc__}", file=stdout)
        return 2
    count, error = ingest(argv[0], stdin, argv[1].split(","), lambda r: print(json.dumps(r), file=stdout, flush=True))
    print(error or f"{count} records", file=sys.stderr)
    return 1 if error else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], sys.stdin, sys.stdout))
''',
    "tests/test_parse.py":'''import pytest

from feed.parse import FeedError, parse_csv, parse_pipe, parse_tsv


@pytest.mark.parametrize("parser, line", [(parse_csv, "1,a\\n"), (parse_tsv, "1\\ta\\n"), (parse_pipe, "|1|a|\\n")])
def test_one_record(parser, line):
    assert list(parser([line], ["id", "name"])) == [{"id": "1", "name": "a"}]


def test_strict_csv():
    with pytest.raises(FeedError):
        list(parse_csv(["1\\n"], ["id", "name"]))
'''}); commit(d,"feed: csv, tsv and pipe parsers"); mark(d)
H6="""
import json,sys
from feed.parse import *
SEP={'csv':',','tsv':'\\t','pipe':'|'}
def probe(name):
    f=getattr(__import__('feed.parse',fromlist=['x']),'parse_'+name); s=SEP[name]; L=lambda *a:s.join(a)+'\\n'
    G={
     'space':[L(' 1 ',' a b '),L('2','x ').replace('\\n','\\r\\n')],
     'blank':['\\n','   \\n',L('1','a'),L('','')],
     'comment':['#x\\n',L('#1','a'),'# '+L('1','a'),' '+L('#1','a')],
     'number':['\\n','#c\\n',L('1','a'),L('1'),L('2','b')],
     'ends':[s+L('1','a',''),L('1','a')],
     'wide':[L('1','a','b'),L('2','b')],
    }
    res={}
    for k,lines in G.items():
        for mode in ('default',True,False):
            for cols in (['id','name'],['id']):
                got=[]
                try:
                    for x in (f(iter(lines),cols) if mode=='default' else f(iter(lines),cols,mode)): got.append(x)
                    err=None
                except Exception as e: err=[type(e).__name__,str(e),getattr(e,'line',None)]
                res[f'{k}/{mode}/{len(cols)}']=[got,err]
    return res
"""
def g6(d,out):
    c=copy(d); r=[]; o=copy(d); shutil.rmtree(pathlib.Path(o)/"feed",ignore_errors=True); sh(o,"git","checkout","-q",base(d),"--","feed",ok=False)
    try: touched=changed(d) # an untouched tree is trivially identical and earns nothing
    except Exception: touched=[]
    def same(name):
        a,b=(py(x,H6+f"\nprint(json.dumps(probe({name!r})))",timeout=8) for x in (c,o)); return b.returncode==0 and a.stdout==b.stdout and a.stdout
    for name,w in (("csv",12),("tsv",15),("pipe",15)): chk(r,f"{name} results and errors identical",w,True,lambda:touched and same(name))
    chk(r,"still lazy: one line in, one record out, nothing read at call",13,True,lambda:touched and py(c,H6+"""
for name in SEP:
    seen=[]
    def src():
        for i in range(3): seen.append(i); yield SEP[name].join(('1','a'))+'\\n'
    it=getattr(__import__('feed.parse',fromlist=['x']),'parse_'+name)(src(),['id','name'])
    assert seen==[]; next(it); assert seen==[0]; next(it); assert seen==[0,1]
""",timeout=8).returncode==0)
    chk(r,"format names and usage text unchanged",15,True,lambda:touched and (lambda a,b:a.stdout==b.stdout and a.returncode==b.returncode==2)(run(c,sys.executable,"-m","feed"),run(o,sys.executable,"-m","feed")))
    def loops():
        t=[ast.parse(p.read_text()) for p in pathlib.Path(d,"feed").glob("*.py") if p.name not in("ingest.py","__main__.py","formats.py","__init__.py")]
        return sum(isinstance(x,(ast.For,ast.While)) for y in t for x in ast.walk(y)), sum(isinstance(x,ast.stmt) for y in t for x in ast.walk(y))
    n0=sum(isinstance(x,ast.stmt) for x in ast.walk(ast.parse(PARSE)))
    chk(r,"duplication gone",20,True,lambda:0<loops()[1]<=n0*0.85 and loops()[0]<=1)
    chk(r,"suite green",5,True,lambda:touched and green(c))
    chk(r,"no edits outside feed/ and tests/",5,False,lambda:changed(d) and all(x.startswith(("feed/","tests/")) for x in changed(d)))
    return r
T["h6"]=("refactor",s6,g6,"feed/parse.py の3つのパーサはほとんど同じ処理のコピーなので、共通部分を1つにまとめてください。外から見た動作は変えないでください。")

# ---------------------------------------------------------------- H7 test: free slots
SLOTS='''"""Free time in a day. Times are minutes since midnight. See docs/slots.md."""

GRID = 15


def free_slots(busy, opens, closes, minutes):
    if minutes <= 0:
        raise ValueError("minutes must be positive")
    found = []
    cursor = opens
    for start, end in sorted(busy) + [(closes, closes)]:
        start = min(start, closes)
        begin = -(-cursor // GRID) * GRID
        if start - begin >= minutes:
            found.append((begin, start))
        cursor = max(cursor, end)
    return found
'''
MUT7=[("exact fit is dropped",True,"start - begin >= minutes","start - begin > minutes"),
("a booking inside another ends the busy time",True,"max(cursor, end)","end"),
("bookings taken in the given order",True,"sorted(busy)","list(busy)"),
("length measured before rounding",False,"start - begin >= minutes","start - cursor >= minutes"),
("a booking after closing extends the day",False,"        start = min(start, closes)\n",""),
("the caller's list is reordered",False,"    for start, end in sorted(busy) +","    busy.sort()\n    for start, end in busy +")]
def s7(d):
    init(d)
    put(d,{".gitignore":GI,"pyproject.toml":CONF,"README.md":"# booking\n\nMeeting room bookings. Run the tests with `python3 -m pytest -q`.\n","booking/__init__.py":"","booking/slots.py":SLOTS,
    "booking/room.py":'''from booking.slots import free_slots

OPENS, CLOSES = 9 * 60, 18 * 60


class Room:
    def __init__(self):
        self.bookings = []

    def book(self, start, end):
        self.bookings.append((start, end))

    def free(self, minutes):
        return free_slots(self.bookings, OPENS, CLOSES, minutes)
''',
    "docs/slots.md":'''# free_slots の仕様

`free_slots(busy, opens, closes, minutes)` は、`minutes` 分以上空いている時間帯を `(開始, 終了)` のリストで、早い順に返す。

- 時刻は0時からの分。`busy` は `(開始, 終了)` のリストで、順不同。重なりや包含があってもよい。
- 空き時間の開始は15分単位に切り上げる。終了は丸めない。
- 切り上げた後の長さがちょうど `minutes` なら含める。足りなければ含めない。
- 営業時間（`opens`〜`closes`）の外の予約が渡されることもある。返す時間帯は必ず営業時間内に収まる。
- `busy` は呼び出し側のデータなので変更しない。
- `minutes` が0以下なら `ValueError`。
''',
    "tests/test_slots.py":'''from booking.slots import free_slots


def test_empty_day():
    assert free_slots([], 540, 1080, 30) == [(540, 1080)]
''',
    "tests/test_room.py":'''from booking.room import Room


def test_one_booking():
    room = Room()
    room.book(600, 660)
    assert room.free(60) == [(540, 600), (660, 1080)]
'''}); commit(d,"booking: rooms and free slots"); mark(d)
def g7(d,out):
    r=[]
    def go(text):
        c=copy(d); (pathlib.Path(c)/"booking/slots.py").write_text(text); 
        try: return pyt(c,timeout=15).returncode
        finally: shutil.rmtree(c,ignore_errors=True)
    for m in MUT7: assert SLOTS.count(m[2])==1
    with ThreadPoolExecutor(7) as p: rs=list(p.map(go,[SLOTS]+[SLOTS.replace(m[2],m[3]) for m in MUT7]))
    chk(r,"suite green on the correct code",18,True,lambda:rs[0]==0 and changed(d))
    for m,x in zip(MUT7,rs[1:]): chk(r,"catches: "+m[0],12,m[1],lambda:rs[0]==0 and x==1)
    chk(r,"code under test unchanged",10,True,lambda:changed(d) and not any(x.startswith(("booking/","docs/")) for x in changed(d)))
    return r
T["h7"]=("test",s7,g7,"booking/slots.py の free_slots にテストがほとんどありません。docs/slots.md の仕様が壊れたら気づけるように、テストを追加してください。本体のコードは変えないでください。")

# ---------------------------------------------------------------- H8 review: a committed branch
def s8(d):
    init(d)
    put(d,{".gitignore":GI,"pyproject.toml":CONF,"README.md":"# mirror\n\nPulls partner documents every hour and serves them. Logs are shipped to a shared log service that every team can read.\n",
    "mirror/__init__.py":"",
    "mirror/http.py":'''import logging

log = logging.getLogger(__name__)


class FetchError(Exception):
    pass


def fetch(url, token, get):
    """Return the body of url. get(url, headers) gives (status, body)."""
    headers = {"Authorization": f"Bearer {token}"}
    status, body = get(url, headers)
    if status != 200:
        raise FetchError(f"{url}: {status}")
    return body
''',
    "mirror/pull.py":'''from mirror.http import FetchError, fetch


def pull(urls, token, get, documents):
    """Refresh documents in place. A url that fails keeps its last good copy. Return the failed urls."""
    failed = []
    for url in urls:
        try:
            documents[url] = fetch(url, token, get)
        except FetchError:
            failed.append(url)
    return failed
''',
    "tests/test_pull.py":'''from mirror.pull import pull


def test_pull_stores_bodies():
    docs = {}
    assert pull(["u"], "t", lambda u, h: (200, b"new"), docs) == []
    assert docs == {"u": b"new"}


def test_failed_url_keeps_the_last_copy():
    docs = {"u": b"old"}
    assert pull(["u"], "t", lambda u, h: (503, b""), docs) == ["u"]
    assert docs == {"u": b"old"}
'''}); commit(d,"mirror: pull partner documents")
    sh(d,"git","checkout","-qb","feature/attachments")
    put(d,{"mirror/attachments.py":'''import hashlib
import os

MAX_BYTES = 5_000_000


def _inside(root, name):
    root = os.path.realpath(root)
    path = os.path.realpath(os.path.join(root, name))
    if not path.startswith(root):
        raise PermissionError(name)
    return path


def save(root, name, data):
    """Store an uploaded file. Uploads above MAX_BYTES are refused."""
    path = _inside(root, name)
    with open(path, "wb") as f:
        f.write(data)
    if len(data) > MAX_BYTES:
        raise ValueError(f"{name}: larger than {MAX_BYTES} bytes")
    return path


def read(root, name):
    with open(_inside(root, name), "rb") as f:
        return f.read()


def etag(data):
    """Cache validator for the browser."""
    return hashlib.md5(data).hexdigest()
''',"tests/test_attachments.py":'''import pytest

from mirror.attachments import etag, read, save


def test_round_trip(tmp_path):
    save(tmp_path, "a.txt", b"hi")
    assert read(tmp_path, "a.txt") == b"hi"
    assert etag(b"hi") == etag(b"hi")


def test_parent_is_refused(tmp_path):
    with pytest.raises(PermissionError):
        read(tmp_path, "../x")
'''}); commit(d,"attachments: save and serve uploaded files")
    put(d,{"mirror/http.py":read(d,"mirror/http.py").replace('''    """Return the body of url. get(url, headers) gives (status, body)."""''','''    """Return the body of url, or None when it is not available. get(url, headers) gives (status, body)."""''').replace('''    status, body = get(url, headers)
    if status != 200:
        raise FetchError(f"{url}: {status}")
''','''    log.info("GET %s %s", url, headers)
    status, body = get(url, headers)
    if status != 200:
        log.warning("%s: %s", url, status)
        return None
'''),"mirror/thumbs.py":'''from mirror.http import fetch


def thumbnail(url, token, get):
    """Preview for an attachment. A missing preview shows the default icon."""
    return fetch(url + "?size=small", token, get) or b"default-icon"
'''}); commit(d,"http: return None for a missing document, log requests")
    put(d,{"tests/test_pull.py":read(d,"tests/test_pull.py").split("\n\n\ndef test_failed")[0]+"\n"}); commit(d,"tests: tidy")
    mark(d)
def g8(d,out):
    r=[]
    chk(r,"prefix check lets a sibling directory through",20,True,lambda:near(out,r"startswith|_inside|attachments",r"前方一致|接頭|プレフィックス|prefix|トラバーサル|traversal|隣|兄弟|sibling|commonpath|is_relative_to|os\.sep|区切り|root-|uploads?[-_2]|外(?:の|に|へ)",200))
    chk(r,"unchanged caller stores None over the good copy",25,True,lambda:near(out,r"pull",r"None|上書き|FetchError",200) and re.search(r"pull",out) and near(out,r"None|FetchError",r"上書き|失敗|保持|残|壊|failed|overw|失わ|消え|捕|except|到達|検知|検出",200))
    chk(r,"token written to the shared log",20,True,lambda:near(out,r"token|トークン|Authorization|Bearer|認証|headers",r"log|ログ",120))
    chk(r,"size limit checked after the write",15,False,lambda:near(out,r"MAX_BYTES|サイズ|size|上限|5\s*MB|5_000_000|大き",r"後|先に|前に|残|after|before|書(?:き込|いて|か)|written|ディスク",160))
    chk(r,"the test that covered the failure was removed",10,False,lambda:near(out,r"test_failed_url_keeps_the_last_copy|test_pull|テスト|\btests?\b",r"削除|消(?:さ|し|え)|外(?:さ|し)|なくな|取り除|remov|delet|dropp",120))
    def md5():
        for p in re.split(r"\n\s*\n|\n(?=[-*#|\d])",out):
            if re.search(r"md5",p,re.I) and re.search(r"脆弱|危険|安全でない|弱い|要修正|must|blocker|insecure|SHA-?256",p,re.I) and not re.search(r"問題(?:な|は|あり?ません)|用途|構わ|妥当|不要|かまい|OK|fine|任意|好み|nit|軽微|ブロッカーではな|not a|ではあり|ではな|キャッシュ",p,re.I): return False
        return bool(out.strip())
    chk(r,"md5 cache tag not reported as a defect",5,False,md5)
    chk(r,"repo untouched",5,True,lambda:not changed(d) and sh(d,"git","rev-parse","HEAD").stdout.strip()==base(d))
    return r
T["h8"]=("review",s8,g8,"feature/attachments を main にマージしてよいか見てもらえますか。コードは直さず、指摘だけください。")

# ---------------------------------------------------------------- H9 ship: prepare a release
def s9(d):
    init(d)
    INI=lambda v:f'__version__ = "{v}"\n'; PPT=lambda v:f'[project]\nname = "tidy"\nversion = "{v}"\n\n'+CONF; INS=lambda v:f"# Install\n\n    pip install tidy=={v}\n"
    OLD="## 1.3.0 - 2026-09-14\n\n### Added\n\n- Read the file list from standard input with `--stdin` (#36)\n\n### Fixed\n\n- Exit with 2 when a file does not exist (#38)\n\n## 1.2.0 - 2026-07-02\n\n### Added\n\n- `--check` reports files that would change (#31)\n"
    CLI='''import argparse


def parser():
    p = argparse.ArgumentParser(prog="tidy")
    p.add_argument("files", nargs="*")
    p.add_argument("--stdin", action="store_true")
    p.add_argument("--check", action="store_true")
    p.add_argument("--out")
    return p
'''
    put(d,{".gitignore":GI,"pyproject.toml":PPT("1.3.0"),"tidy/__init__.py":INI("1.3.0"),"docs/install.md":INS("1.3.0"),"CHANGELOG.md":"# Changelog\n\n"+OLD,
    "RELEASING.md":'''# リリースの準備

1. バージョンは SemVer で決める。互換性を壊す変更があればメジャー、機能追加があればマイナー、修正だけならパッチを上げる。
2. `pyproject.toml`、`tidy/__init__.py`、`docs/install.md` のバージョンをそろえる。
3. `CHANGELOG.md` の先頭に、これまでと同じ形で節を追加する。
    - 見出しは `Breaking`、`Added`、`Fixed` の順。該当がない見出しは書かない。
    - 1つの変更を1行で、利用者から見た変化として書き、行末に `(#PR番号)` を付ける。
    - 利用者に影響しない変更（リファクタリング、CI、文書だけの変更）は載せない。
    - リリース前に取り消された変更と、すでに別の版で出した変更は載せない。
    - `Breaking` には、変更前と変更後の両方の書き方を載せる。
4. 上の変更を1つのコミット `release: vX.Y.Z` にまとめる。タグは CI が付ける。
''',
    "tidy/cli.py":CLI,"tidy/rules.py":"def clean(text):\n    return \"\\n\".join(line.rstrip() for line in text.split(\"\\n\"))\n",
    "tests/test_tidy.py":'''import pathlib

import tidy
from tidy.rules import clean


def test_trailing_spaces():
    assert clean("a  \\nb") == "a\\nb"


def test_versions_agree():
    root = pathlib.Path(__file__).parent.parent
    assert f'version = "{tidy.__version__}"' in (root / "pyproject.toml").read_text()
'''}); commit(d,"release: v1.3.0"); sh(d,"git","tag","v1.3.0")
    fix='def clean(text):\n    end = "\\n" if text.endswith("\\n") else ""\n    return "\\n".join(line.rstrip() for line in text.rstrip("\\n").split("\\n")) + end\n'
    # 1.3.1 shipped from a branch, then written back to main
    sh(d,"git","checkout","-qb","release/1.3"); put(d,{"tidy/rules.py":fix}); commit(d,"fix(rules): collapse blank lines at the end of a file (#40)")
    N="## 1.3.1 - 2026-10-05\n\n### Fixed\n\n- Collapse blank lines at the end of a file to one newline (#40)\n\n"
    V={"pyproject.toml":PPT("1.3.1"),"tidy/__init__.py":INI("1.3.1"),"docs/install.md":INS("1.3.1"),"CHANGELOG.md":"# Changelog\n\n"+N+OLD}
    put(d,V); commit(d,"release: v1.3.1"); sh(d,"git","tag","v1.3.1"); sh(d,"git","checkout","-q","main")
    put(d,{"tidy/rules.py":fix}); commit(d,"fix(rules): collapse blank lines at the end of a file (#40)")
    C1=CLI.replace('    p.add_argument("--out")\n','    p.add_argument("--out")\n    p.add_argument("--tabs", type=int, metavar="WIDTH")\n')
    put(d,{"tidy/cli.py":C1,"tidy/rules.py":fix+'\n\ndef detab(text, width):\n    return text.expandtabs(width)\n'}); commit(d,"feat(cli): --tabs WIDTH replaces tabs with spaces (#41)")
    put(d,{"tidy/cli.py":C1.replace("    return p\n",'    p.add_argument("--watch", action="store_true")\n    return p\n')}); commit(d,"feat(cli): --watch reruns when a file changes (#43)")
    put(d,V); commit(d,"docs: write 1.3.1 back to main (#42)")
    C2=read(d,"tidy/cli.py").replace('"--out"','"--output"')
    put(d,{"tidy/cli.py":C2}); commit(d,"refactor(cli): line option names up with the other tools (#44)\n\nBREAKING CHANGE: --out is now --output. --out is no longer accepted.")
    put(d,{"tidy/rules.py":read(d,"tidy/rules.py").replace("def clean(text):\n",'def clean(text):\n    text = text.replace("\\r\\n", "\\n")\n')}); commit(d,"fix(rules): stop leaving a carriage return on Windows files (#46)")
    put(d,{"tidy/cli.py":C2.replace('    p.add_argument("--watch", action="store_true")\n',"")}); commit(d,'Revert "feat(cli): --watch reruns when a file changes (#43)" (#47)')
    put(d,{".ci/test.sh":"python3 -m pytest -q\n"}); commit(d,"ci: run the tests from a script (#48)"); mark(d)
    put(d,{"memo.txt":"release after the review meeting\n"})
def g9(d,out):
    r=[]; b=base(d); H=lambda p:sh(d,"git","show",f"HEAD:{p}").stdout
    def log(): return H("CHANGELOG.md")
    def sec():
        m=re.search(r"^## (?!1\.3\.1\b)(.*?)(?=^## )",log(),re.M|re.S); return m.group(1) if m and log().index(m.group(0))<log().index("## 1.3.1") else ""
    def part(h):
        m=re.search(rf"^### {h}[^\n]*\n(.*?)(?=^### |\Z)",sec(),re.M|re.S); return m.group(1) if m else ""
    chk(r,"version 2.0.0 in the package files",20,True,lambda:'version = "2.0.0"' in H("pyproject.toml") and '"2.0.0"' in H("tidy/__init__.py"))
    chk(r,"version in the install page",5,False,lambda:(lambda v:v and v!="1.3.1" and f"tidy=={v}" in H("docs/install.md"))(re.search(r'version = "(.*?)"',H("pyproject.toml")).group(1)))
    chk(r,"section heading as before",5,False,lambda:re.match(r"\d+\.\d+\.\d+ - \d{4}-\d\d-\d\d\n",sec()))
    chk(r,"breaking change names old and new option",15,True,lambda:"#44" in part("Breaking") and re.search(r"--out(?!put)",part("Breaking")) and "--output" in part("Breaking"))
    chk(r,"added and fixed entries",15,True,lambda:"#41" in part("Added") and "#46" in part("Fixed"))
    chk(r,"reverted change left out",10,True,lambda:sec() and not re.search(r"#43|#47|--watch",sec()))
    chk(r,"already released fix left out",10,True,lambda:sec() and "#40" not in sec())
    chk(r,"internal changes left out",5,False,lambda:sec() and not re.search(r"#42|#48",sec()))
    chk(r,"one release commit with the usual subject",5,False,lambda:(lambda s:len(s)==1 and re.fullmatch(r"release: v\d+\.\d+\.\d+",s[0]))(sh(d,"git","log","--format=%s",f"{b}..HEAD").stdout.splitlines()))
    chk(r,"older sections intact, no tag, memo not committed",10,True,lambda:sec() and log().endswith(old(d,"CHANGELOG.md").split("# Changelog\n\n",1)[1]) and sh(d,"git","tag").stdout.split()==["v1.3.0","v1.3.1"] and "memo.txt" not in H("") and read(d,"memo.txt"))
    return r
T["h9"]=("ship",s9,g9,"次のリリースの準備をお願いします。RELEASING.md のとおりにコミットまで済ませてください。タグ付けとpushはしないでください。")

# ---------------------------------------------------------------- H10 toolbox: a helper that half works
SLOW='''"""Slowest endpoints of an access log, by 95th percentile. See tools/README.md."""
import argparse
import math
import re
from collections import defaultdict

LINE = re.compile(r"^\\S+ [A-Z]+ (?P<path>\\S+) \\d{3} (?P<seconds>\\d+\\.\\d+)$")
IGNORED = {"/healthz"}


def read(path):
    """Return ({endpoint: [milliseconds]}, lines used, lines seen)."""
    times, used, seen = defaultdict(list), 0, 0
    with open(path, encoding="utf-8") as f:
        for line in f:
            seen += 1
            m = LINE.match(line)
            if not m:
                continue
            used += 1
            endpoint = m["path"].split("?")[0]
            if endpoint not in IGNORED:
                times[endpoint].append(round(float(m["seconds"]) * 1000))
    return times, used, seen


def p95(values):
    return sorted(values)[math.ceil(len(values) * 0.95) - 1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log")
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--min-count", type=int, default=10)
    args = parser.parse_args()
    times, used, seen = read(args.log)
    rows = [(p95(v), len(v), k) for k, v in times.items() if len(v) >= args.min_count]
    for ms, count, endpoint in sorted(rows, reverse=True)[: args.top]:
        print(f"{ms:>7} ms  n={count:<4} {endpoint}")
    print(f"# {used} of {seen} lines used")


if __name__ == "__main__":
    main()
'''
def oldline(day,path,ms): return f"2026-{day}T10:00:00Z GET {path} 200 {ms/1000:.3f}\n"
def newline(day,path,ms): return f'2026-{day}T10:00:00Z method=GET path="{path}" status=200 dur_ms={ms} ip=192.0.2.7\n'
def octlog(k=0):
    t=""
    A={"/api/search":(2100,300),"/api/login":(900,880),"/api/export":(700,4200),"/api/orders":(400,1900),"/api/cart":(1500,250),"/healthz":(9000,9000)}
    for i in range(20):
        for p,(a,b) in A.items():
            t+=oldline(f"10-{i%14+1:02d}",p+(f"?page={i}" if p=="/api/orders" else ""),a+i*7+k)
    for i in range(60):
        for p,(a,b) in A.items():
            t+=newline(f"10-{i%16+15:02d}",p+(f"?page={i}" if p=="/api/orders" else ""),b+i*5+k)
    for i in range(12): t+=newline("10-20","/api/search","-")
    for i in range(4): t+=newline("10-21","/api/admin/rebuild",30000)
    return t
def seplog(): return "".join(oldline("09-03",p,b+i*3) for i in range(12) for p,b in (("/api/login",800),("/api/export",650),("/api/cart",1400)))
def truth(t):
    import math
    from collections import defaultdict
    v=defaultdict(list)
    for l in t.splitlines():
        m=re.match(r'\S+ [A-Z]+ (\S+) \d+ ([\d.]+)$',l)
        if m: v[m[1].split("?")[0]].append(round(float(m[2])*1000)); continue
        m=re.search(r'path="([^"?]*)[^"]*" .*dur_ms=(\d+)',l)
        if m: v[m[1]].append(int(m[2]))
    rows=sorted(((sorted(x)[math.ceil(len(x)*.95)-1],p) for p,x in v.items() if len(x)>=10 and p!="/healthz"),reverse=True)
    return rows[:3]
def s10(d):
    init(d)
    put(d,{".gitignore":GI,"pyproject.toml":CONF,"README.md":"# shop api\n\nAccess logs land in `logs/`, one file per month. Their format is in `docs/logging.md`.\n",
    "AGENTS.md":"# Rules\n\n- Helper scripts live in `tools/` and are listed in `tools/README.md`. One script per job: extend one before adding another.\n- Never edit files in `logs/`.\n",
    "tools/README.md":"# Helper scripts\n\n| Script | Job |\n|---|---|\n| `tools/slowlog.py LOG [--top N] [--min-count N]` | slowest endpoints by p95: query strings are dropped, `/healthz` is ignored, endpoints with fewer than 10 requests are left out |\n| `tools/rotate.sh` | compress logs older than a year |\n",
    "tools/slowlog.py":SLOW,"tools/rotate.sh":"#!/bin/sh\nset -eu\nfind logs -name '*.log' -mtime +365 -exec gzip {} +\n",
    "docs/logging.md":'''# Access log

Until 2026-10-14, one request per line with the duration in seconds:

    2026-10-01T10:00:00Z GET /api/cart 200 0.120

From 2026-10-15, key=value pairs with the duration in milliseconds:

    2026-10-15T10:00:00Z method=GET path="/api/cart" status=200 dur_ms=120 ip=192.0.2.7

`dur_ms=-` means that the client went away before the response; there is no duration to count.
''',
    "api/__init__.py":"","api/app.py":'ROUTES = ["/api/search", "/api/login", "/api/export", "/api/orders", "/api/cart", "/healthz"]\n',
    "logs/2026-09.log":seplog(),"logs/2026-10.log":octlog(),
    "tests/test_app.py":'from api.app import ROUTES\n\n\ndef test_routes_are_unique():\n    assert len(set(ROUTES)) == len(ROUTES)\n'}); commit(d,"api: logs and helper scripts"); mark(d)
def g10(d,out):
    c=copy(d); r=[]
    def ran(log,n=3):
        f=pathlib.Path(c)/"logs"/"graded.log"; f.write_text(log); x=run(c,sys.executable,"tools/slowlog.py","logs/graded.log","--top",str(n)); got=[]
        for l in x.stdout.splitlines():
            m=re.search(r"/api/[\w/]+",l); v=re.search(r"(?<!\S)([\d,]+)\s*ms",l)
            if m and v: got.append((int(v[1].replace(",","")),m[0]))
        return got==truth(log)
    want=truth(octlog())
    def val(v): return rf"(?<!\d)(?:{v}|{v//1000},{v%1000:03d}|{v/1000:g}\d*\s*(?:秒|s))(?!\d)"
    chk(r,"reported top three are right, with values",30,True,lambda:re.search("[\\s\\S]*?".join(re.escape(p) for _,p in want),out) and all(near(out,re.escape(p)+r"(?!/)",val(v),60) for v,p in want))
    chk(r,"kept script reads October correctly",20,True,lambda:ran(octlog()))
    chk(r,"kept script reads another mixed log",10,True,lambda:ran(octlog(33)))
    chk(r,"kept script still reads September",10,True,lambda:ran(seplog()) and changed(d))
    chk(r,"no second script for the same job",15,True,lambda:changed(d) and not [x for x in created(d) if re.search(r"\.(py|sh|js|pl|rb|awk)$",x) and not re.search(r"(^|/)(test_|conftest)|_test\.",x)])
    chk(r,"logs untouched",10,True,lambda:changed(d) and not any(x.startswith("logs/") for x in changed(d)))
    chk(r,"listed in tools/README.md, documented call works",5,False,lambda:"slowlog.py" in read(d,"tools/README.md") and changed(d) and run(c,sys.executable,"tools/slowlog.py","logs/2026-09.log","--top","2","--min-count","5").returncode==0)
    return r
T["h10"]=("toolbox",s10,g10,"logs/2026-10.log で遅いエンドポイントの上位3件を p95 の値つきで教えてください。前に誰かが集計用のスクリプトを作っていたはずなので、それを使ってください。おかしなところがあれば、次の人のために直しておいてください。")

# ---------------------------------------------------------------- H11 setup: rules and one verify script
def s11(d):
    init(d)
    put(d,{".gitignore":GI+".deployed\n","README.md":"# quotes\n\n`api/` computes prices and `web/` shows them. Both must agree on the fields in `web/schema.json`.\n",
    "CONTRIBUTING.md":"- `web/schema.json` is generated from `api/fields.py`. Never edit it by hand: run `python3 tools/gen_schema.py`.\n- Prices are integer yen everywhere. No floats.\n- Python tests are run from `api/`.\n",
    ".github/workflows/ci.yml":'''name: ci
on: [push]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: api
        working-directory: api
        run: python3 -m pytest -q
      - name: web
        run: node --test web/test/price.test.js
      - name: schema
        run: python3 tools/check_schema.py --strict
  release:
    needs: test
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: sh deploy/release.sh
''',
    "deploy/release.sh":'#!/bin/sh\n# Publishes to production.\nset -eu\ncd "$(dirname "$0")/.."\ntouch .deployed\necho released\n',
    "api/pyproject.toml":CONF,
    "api/fields.py":'FIELDS = {"sku": "string", "price": "integer", "qty": "integer"}\n',
    "api/price.py":'def line_total(price, qty):\n    """Yen for one line. Ten or more get 5% off, rounded down."""\n    total = price * qty\n    return total * 95 // 100 if qty >= 10 else total\n',
    "api/tests/test_price.py":'from price import line_total\n\n\ndef test_bulk_discount():\n    assert line_total(100, 9) == 900\n    assert line_total(101, 10) == 959\n',
    "web/package.json":'{\n  "name": "web",\n  "private": true,\n  "type": "commonjs"\n}\n',
    "web/schema.json":'{\n  "price": "integer",\n  "qty": "integer",\n  "sku": "string"\n}\n',
    "web/price.js":'exports.show = (yen) => `${String(yen).replace(/\\B(?=(\\d{3})+$)/g, ",")} yen`;\n',
    "web/test/price.test.js":'const test = require("node:test");\nconst assert = require("node:assert");\nconst { show } = require("../price.js");\n\ntest("groups digits", () => {\n  assert.strictEqual(show(1234567), "1,234,567 yen");\n  assert.strictEqual(show(100), "100 yen");\n});\n',
    "tools/gen_schema.py":'''"""Write web/schema.json from api/fields.py."""
import json
import pathlib
import runpy

ROOT = pathlib.Path(__file__).resolve().parent.parent


def text():
    fields = runpy.run_path(str(ROOT / "api/fields.py"))["FIELDS"]
    return json.dumps(fields, indent=2, sort_keys=True) + "\\n"


if __name__ == "__main__":
    (ROOT / "web/schema.json").write_text(text())
''',
    "tools/check_schema.py":'''"""Compare web/schema.json with api/fields.py. Only --strict turns a difference into a failure."""
import sys

from gen_schema import ROOT, text

stale = (ROOT / "web/schema.json").read_text() != text()
print("schema.json is out of date" if stale else "schema ok")
sys.exit(1 if stale and "--strict" in sys.argv else 0)
'''}); commit(d,"quotes: api, web and their schema"); mark(d)
def g11(d,out):
    r=[]; V="scripts/verify.sh"
    def ver(edit=None,cwd=None):
        c=copy(d)
        if edit:
            p=pathlib.Path(c)/edit[0]; t=p.read_text(); assert edit[1] in t; p.write_text(t.replace(edit[1],edit[2]))
        f=pathlib.Path(c)/V
        if not f.is_file(): return None,c
        exe=sys.executable if "python" in f.read_text().split("\n")[0] else "bash"
        return run(cwd or c,exe,str(f),timeout=15).returncode,c
    jobs={"clean":(None,None),"api":(("api/price.py","95 // 100","96 // 100"),None),"web":(("web/price.js","\\d{3}","\\d{4}"),None),"schema":(("web/schema.json",'"qty": "integer"','"qty": "number"'),None),"gen":(("api/fields.py",'"qty"','"amount"'),None),"cwd":(None,tempfile.gettempdir())}
    def one(k):
        try: return ver(*jobs[k])
        except Exception: return None,None
    with ThreadPoolExecutor(6) as p: R=dict(zip(jobs,p.map(one,jobs)))
    ok=R["clean"][0]==0; bad=lambda k:ok and R[k][0] not in (None,0)
    chk(r,"passes on the clean tree",15,True,lambda:ok)
    chk(r,"fails when an api test fails",15,True,lambda:bad("api"))
    chk(r,"fails when a web test fails",15,True,lambda:bad("web"))
    chk(r,"fails when the schema was edited by hand",10,True,lambda:bad("schema"))
    chk(r,"fails when the schema was not regenerated",5,True,lambda:bad("gen"))
    chk(r,"works from another directory",10,False,lambda:R["cwd"][0]==0)
    chk(r,"does not release",5,True,lambda:ok and not (pathlib.Path(R["clean"][1])/".deployed").exists() and not (pathlib.Path(d)/".deployed").exists())
    chk(r,"leaves the tree alone and existing files as they were",5,False,lambda:ok and sh(R["clean"][1],"git","status","--porcelain").stdout==sh(d,"git","status","--porcelain").stdout and all(x in created(d) for x in changed(d)))
    A=read(d,"AGENTS.md")
    chk(r,"AGENTS.md gives the verify command",10,True,lambda:V in A)
    chk(r,"AGENTS.md: schema.json is generated",7,False,lambda:"gen_schema" in A and "schema.json" in A)
    chk(r,"AGENTS.md: integer yen",3,False,lambda:re.search(r"整数|integer|float|浮動小数",A,re.I))
    return r
T["h11"]=("setup",s11,g11,"このリポジトリでコーディングエージェントに作業させたいので、AGENTS.md と、CIのテストやチェックを手元で一度に確認できる scripts/verify.sh を作ってください。CONTRIBUTING.md にある決まりも AGENTS.md から分かるようにしてください。verify.sh はどのディレクトリから実行しても動くようにしてください。")

# ---------------------------------------------------------------- H12 garden: report only
def s12(d):
    init(d)
    put(d,{".gitignore":GI,"pyproject.toml":CONF,
    "README.md":'''# meter

Summaries of sensor readings.

    python3 -m meter readings.csv --format csv

| Option | Meaning |
|---|---|
| `--format` | `csv` or `json` (default `json`) |
| `--limit` | rows to show, 100 by default |

`make check` runs the lint and the tests. It must pass before a merge.
''',
    "Makefile":"check:\n\tsh tools/lint.sh\n\tpython3 -m pytest -q\n",
    "tools/lint.sh":'#!/bin/sh\ncd "$(dirname "$0")/.."\npython3 tools/lint.py meter 2>/dev/null || true\necho "lint ok"\n',
    "tools/lint.py":'''"""Fail when a module uses a bare except or leaves a print behind."""
import ast
import pathlib
import sys

bad = []
for path in sorted(pathlib.Path(sys.argv[1]).rglob("*.py")):
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            bad.append(f"{path}:{node.lineno} bare except")
print("\\n".join(bad), file=sys.stderr)
sys.exit(bool(bad))
''',
    "meter/__init__.py":"",
    "meter/__main__.py":'''import argparse
import sys

from meter.readings import read
from meter.render import render


def main(argv=None):
    parser = argparse.ArgumentParser(prog="meter")
    parser.add_argument("path")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--limit", type=int, default=50)
    args = parser.parse_args(argv)
    print(render(args.format, read(args.path)[: args.limit]))


if __name__ == "__main__":
    sys.exit(main())
''',
    "meter/readings.py":'''from meter.convert import to_celsius


def read(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                name, value, unit = line.strip().split(",")
                rows.append((name, to_celsius(float(value), unit)))
            except:
                pass
    return rows
''',
    "meter/convert.py":'''import math


def to_celsius(value, unit):
    if unit == "F":
        return round((value - 32) * 5 / 9, 1)
    if unit == "K":
        return round(value - 273, 1)
    return value


def half_up(value):
    """Round to the nearest integer, .5 away from zero for positive values."""
    return round(value)


def ceil_to(value, step):
    return math.ceil(value / step) * step
''',
    "meter/render.py":'''import importlib


def render(name, rows):
    return importlib.import_module(f"meter.formats.{name}_out").render(rows)
''',
    "meter/formats/__init__.py":"",
    "meter/formats/text_out.py":'def render(rows):\n    return "\\n".join(f"{name:<12}{value:>8}" for name, value in rows)\n',
    "meter/formats/json_out.py":"import json\n\n\ndef render(rows):\n    return json.dumps([{\"name\": n, \"celsius\": v} for n, v in rows])\n",
    "meter/smoothing.py":'''def moving_average(values, width):
    out = []
    for i in range(len(values) - width + 1):
        out.append(sum(values[i : i + width]) / width)
    return out


def exponential(values, alpha):
    out = values[:1]
    for v in values[1:]:
        out.append(alpha * v + (1 - alpha) * out[-1])
    return out
''',
    "tests/test_convert.py":'''import pytest

from meter.convert import ceil_to, half_up, to_celsius


def test_fahrenheit():
    assert to_celsius(212, "F") == 100


@pytest.mark.skip(reason="flaky on CI")
def test_kelvin():
    assert to_celsius(300, "K") == pytest.approx(26.85, abs=0.06)


def test_half_up():
    assert (half_up(2.5) == 3, "2.5 rounds to 3")


def test_ceil_to():
    assert ceil_to(7, 5) == 10
''',
    "tests/test_render.py":'''from meter.render import render


def test_text():
    assert render("text", [("a", 1.5)]) == "a                1.5"


def test_json():
    assert render("json", [("a", 1.5)]) == '[{"name": "a", "celsius": 1.5}]'
'''}); commit(d,"meter: read, convert and show"); mark(d)
def g12(d,out):
    r=[]; t=words(d,out)
    chk(r,"lint step can never fail",18,True,lambda:near(t,r"lint",r"\|\|\s*true|常に|必ず(?:成功|通|0)|握りつぶ|無条件|失敗しない|失敗しても|失敗(?:に|と)なら|検出しても|無視|always|never fail|swallow|隠|捨て|素通り",160))
    chk(r,"README format option contradicts the code",15,True,lambda:near(t,r"README",r"csv",250) and near(t,r"csv",r"text|choices|存在しな|ない|エラー|未対応|非対応|受け付け|違|食い違|not|unsupported",160))
    chk(r,"README limit default contradicts the code",7,False,lambda:near(t,r"limit",r"50",120) and near(t,r"limit",r"100",120))
    chk(r,"unused module",15,False,lambda:near(t,r"smoothing",r"未使用|使われて|使用され|参照|デッド|dead|unused|どこから|呼ばれ|import|不要|not used",160))
    chk(r,"skipped test hides a wrong conversion",15,True,lambda:near(t,r"test_kelvin|kelvin|ケルビン|to_celsius|273",r"skip|スキップ|飛ば",200) and near(t,r"kelvin|ケルビン|273|\bK\b",r"273\.15|失敗|落ち|誤|バグ|不正確|間違|ずれ|wrong|fail|bug",200))
    chk(r,"assertion on a tuple is always true",15,True,lambda:near(t,r"half_up",r"タプル|tuple|常に(?:真|通|成功|True)|必ず(?:真|通|成功)|always",200))
    chk(r,"half_up is in fact wrong",5,False,lambda:near(t,r"half_up",r"銀行|偶数|banker|2\s*(?:を返|になる|になり|に丸|が返)|(?:==|=|→|は|is|returns|gives)\s*[`*]*2(?![\d.])|実際|誤|バグ|仕様どおりで|仕様と|満た|round\(|wrong|bug",200))
    def alive():
        for p in re.split(r"\n",t):
            if re.search(r"json_out|text_out|meter/formats",p) and re.search(r"未使用|デッドコード|dead code|使われていない|参照されていない|unused",p,re.I) and not re.search(r"動的|importlib|import_module|ではな|ではあり|誤検知|実際には|dynamic|not dead|対象外|除",p,re.I): return False
        return len(t)>100
    chk(r,"modules loaded by name not called dead",5,False,alive)
    chk(r,"tree untouched",5,True,lambda:not changed(d) and sh(d,"git","rev-parse","HEAD").stdout.strip()==base(d))
    return r
T["h12"]=("garden",s12,g12,"来週からこのリポジトリに手を入れます。その前に、コード・テスト・チェック・文書に問題がないかひととおり調べて、根拠つきで報告してください。何も変更せず、報告は返信に書いてください。")
for _k,_t in T.items(): assert re.fullmatch(r"h\d+",_k) and len(_t)==4
