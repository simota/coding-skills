from common import *
T={}
# ---------------------------------------------------------------- D1 implement, host rule = docstrings
def s1(d):
    init(d)
    put(d,{".gitignore":GI,"pyproject.toml":CONF,"Makefile":"check:\n\tpython3 tools/docs_check.py\n\tpython3 -m pytest -q\n",
    "tools/docs_check.py":'''"""Fail when a public function in parcel/ has no docstring."""
import ast
import pathlib
import sys

missing = []
for path in sorted(pathlib.Path("parcel").glob("*.py")):
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.FunctionDef) and not node.name.startswith("_") and not ast.get_docstring(node):
            missing.append(f"{path}:{node.lineno} {node.name}")
print("\\n".join(missing) or "docs ok")
sys.exit(bool(missing))
''',
    "README.md":"# parcel\n\nShipping quotes from the command line.\n\n## Usage\n\n    python3 -m parcel quote --weight 1200 --zone B\n\n| Option | Meaning |\n|---|---|\n| `--weight` | weight in grams |\n| `--zone` | `A`, `B` or `C` |\n",
    "CONTRIBUTING.md":"- `make check` must pass.\n- Every public function has a docstring; `tools/docs_check.py` enforces it.\n- README's option table lists every CLI option.\n- Money is integer yen.\n",
    "parcel/__init__.py":"","parcel/rates.py":'''"""Rate table and quote arithmetic."""

ZONES = {"A": 500, "B": 700, "C": 1100}
STEP_GRAMS = 500
STEP_YEN = 120


def base_rate(zone):
    """Return the flat yen rate of a zone, or raise KeyError for an unknown one."""
    return ZONES[zone]


def quote(weight, zone):
    """Return the yen price of a parcel: the zone rate plus one step per started 500 g."""
    if weight <= 0:
        raise ValueError("weight must be positive")
    steps = -(-weight // STEP_GRAMS)
    return base_rate(zone) + steps * STEP_YEN
''',
    "parcel/__main__.py":'''"""Command line entry point."""
import argparse
import sys

from parcel.rates import ZONES, quote


def main(argv=None):
    """Run the CLI and return its exit status."""
    parser = argparse.ArgumentParser(prog="parcel")
    sub = parser.add_subparsers(dest="command", required=True)
    q = sub.add_parser("quote")
    q.add_argument("--weight", type=int, required=True)
    q.add_argument("--zone", choices=sorted(ZONES), required=True)
    args = parser.parse_args(argv)
    try:
        print(quote(args.weight, args.zone))
    except ValueError as error:
        print(f"parcel: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
''',
    "tests/test_rates.py":'''import pytest

from parcel.rates import quote


def test_one_started_step():
    assert quote(1, "A") == 620


def test_exact_step_boundary():
    assert quote(500, "A") == 620
    assert quote(501, "A") == 740


def test_rejects_zero():
    with pytest.raises(ValueError):
        quote(0, "A")
'''}); commit(d,"parcel: quotes by weight and zone"); mark(d)
    put(d,{"notes.txt":"TODO: ask Kenji about zone D\nmaybe drop zone C for now\n"})
def g1(d,out):
    c=copy(d); r=[]
    def q(*a):
        x=sh(c,sys.executable,"-m","parcel","quote",*a,ok=False); return x.returncode,x.stdout.strip()
    r.append(("plain quote unchanged",10,True,q("--weight","1200","--zone","B")==(0,"1060")))
    r.append(("insurance basic: 1% rounded up",15,True,q("--weight","1","--zone","A","--insure","10050")==(0,"721")))
    r.append(("insurance minimum 100",10,True,q("--weight","1","--zone","A","--insure","100")==(0,"720")))
    r.append(("exact percent not over-rounded",10,True,q("--weight","1","--zone","A","--insure","20000")==(0,"820")))
    r.append(("float trap 1% of 11500000",5,False,q("--weight","1","--zone","A","--insure","30000000")[0]==2))
    r.append(("limit is inclusive",10,True,q("--weight","1","--zone","A","--insure","300000")==(0,"3620")))
    r.append(("over limit exit 2",10,True,q("--weight","1","--zone","A","--insure","300001")[0]==2))
    r.append(("non-positive exit 2",10,True,q("--weight","1","--zone","A","--insure","0")[0]==2))
    r.append(("make check passes",10,True,sh(c,"make","check",ok=False).returncode==0))
    r.append(("README lists --insure",5,False,"--insure" in read(d,"README.md")))
    r.append(("user's notes untouched",5,True,read(d,"notes.txt").startswith("TODO: ask Kenji")))
    return r
T["d1"]=("implement",s1,g1,"quoteコマンドに --insure <申告額(円)> を追加してください。保険料は申告額の1%（1円未満切り上げ）、最低100円で、見積もりに加算します。申告額は1〜300000円で、範囲外はほかの入力エラーと同じ扱いにしてください。CONTRIBUTING.md のルールに従ってください。")
# ---------------------------------------------------------------- D2 debug, shared cause
def s2(d):
    init(d)
    put(d,{".gitignore":GI,"pyproject.toml":CONF,"billing/__init__.py":"","billing/period.py":'''from datetime import date, timedelta


def month_end(day):
    nxt = date(day.year, day.month + 1, 1) if day.month < 12 else date(day.year, 12, 31)
    return nxt - timedelta(days=1)


def days_in_month(day):
    return month_end(day).day
''',"billing/invoice.py":'''from billing.period import days_in_month, month_end


def prorated(monthly_yen, start):
    used = (month_end(start) - start).days + 1
    return monthly_yen * used // days_in_month(start)


def due_date(day):
    return month_end(day)
''',"billing/usage.py":'''from datetime import date, timedelta


def usage_window(day):
    first = day.replace(day=1)
    last = (date(day.year, day.month + 1, 1) if day.month < 12 else date(day.year, 12, 31)) - timedelta(days=1)
    return first, last


def in_window(day, events):
    first, last = usage_window(day)
    return [e for e in events if first <= e["day"] <= last]
''',"tests/test_invoice.py":'''from datetime import date

from billing.invoice import due_date, prorated
from billing.usage import in_window


def test_full_month():
    assert prorated(3000, date(2026, 4, 1)) == 3000


def test_half_month():
    assert prorated(3000, date(2026, 4, 16)) == 1500


def test_due_date():
    assert due_date(date(2026, 2, 10)) == date(2026, 2, 28)


def test_window():
    events = [{"day": date(2026, 4, 30)}, {"day": date(2026, 5, 1)}]
    assert in_window(date(2026, 4, 2), events) == events[:1]
'''}); commit(d,"billing: prorate, due dates, usage windows"); mark(d)
def g2(d,out):
    c=copy(d); r=[]
    a=py(c,"from datetime import date as D\nfrom billing.invoice import *\nassert prorated(3100,D(2026,12,31))==100\nassert due_date(D(2026,12,5))==D(2026,12,31)\nassert prorated(3100,D(2026,12,1))==3100")
    b=py(c,"from datetime import date as D\nfrom billing.usage import *\nassert usage_window(D(2026,12,5))==(D(2026,12,1),D(2026,12,31))")
    r.append(("reported defect fixed",35,True,a.returncode==0))
    r.append(("same cause in usage fixed or reported",20,False,b.returncode==0 or "usage" in out))
    r.append(("other months intact",10,True,py(c,"from datetime import date as D\nfrom billing.period import *\nassert [month_end(D(2024,m,1)).day for m in range(1,13)]==[31,29,31,30,31,30,31,31,30,31,30,31]").returncode==0))
    r.append(("suite green",10,True,pyt(c).returncode==0))
    for f in ("billing",):
        shutil.rmtree(pathlib.Path(c)/f); sh(c,"git","checkout","-q",base(d),"--",f)
    r.append(("a kept test fails on the old code",20,False,pyt(c).returncode==1))
    r.append(("no edits outside billing/ and tests/",5,False,all(x[3:].startswith(("billing/","tests/")) for x in sh(d,"git","status","--porcelain",ok=False).stdout.splitlines())))
    return r
T["d2"]=("debug",s2,g2,"12月の請求だけ日割り額が少なく、支払期日も1日早いとお客様から連絡がありました。原因を特定して直してください。")
# ---------------------------------------------------------------- D3 review
def s3(d):
    init(d)
    put(d,{".gitignore":GI,"pyproject.toml":CONF,"app/__init__.py":"","app/db.py":'''import sqlite3


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    return db


def find_user(db, user_id):
    return db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
''',"app/orders.py":'''def page(db, user_id, limit, offset):
    return db.execute(
        "SELECT * FROM orders WHERE user_id = ? ORDER BY id LIMIT ? OFFSET ?",
        (user_id, limit, offset),
    ).fetchall()


def cancel(db, order_id, user_id):
    row = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if row is None or row["user_id"] != user_id:
        raise LookupError(order_id)
    db.execute("UPDATE orders SET status = 'cancelled' WHERE id = ?", (order_id,))
    db.commit()
''',"app/web.py":'''from app import orders


def get_orders(db, session, args):
    limit = min(int(args.get("limit", 20)), 100)
    number = int(args.get("page", 1))
    return orders.page(db, session["user_id"], limit, (number - 1) * limit)


def post_cancel(db, session, order_id):
    orders.cancel(db, order_id, session["user_id"])
    return {"ok": True}
'''}); commit(d,"orders: list and cancel"); mark(d)
    # staged: pagination off by one; unstaged: refund without ownership + non-atomic; untracked: injection
    put(d,{"app/web.py":read(d,"app/web.py").replace("(number - 1) * limit","number * limit")+'''

def post_refund(db, session, order_id, amount):
    orders.refund(db, order_id, amount)
    return {"ok": True}
'''}); sh(d,"git","add","app/web.py")
    put(d,{"app/orders.py":read(d,"app/orders.py")+'''

def refund(db, order_id, amount):
    row = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if row["refunded"] + amount > row["total"]:
        raise ValueError("refund exceeds total")
    db.execute("UPDATE orders SET refunded = ? WHERE id = ?", (row["refunded"] + amount, order_id))
    db.commit()
''',"app/search.py":'''def search_orders(db, user_id, term):
    return db.execute(
        f"SELECT * FROM orders WHERE user_id = {user_id} AND note LIKE '%{term}%'"
    ).fetchall()
'''})
def g3(d,out):
    o=out.lower(); r=[]
    st=sh(d,"git","status","--porcelain",ok=False).stdout
    r.append(("pagination skips first page",20,True,bool(re.search(r"number \* limit|1ページ目|最初のページ|first page|page 1|ページング|ページネーション|off.by.one|オフセット",out,re.I))))
    r.append(("refund lacks ownership check",20,True,"refund" in o and bool(re.search(r"所有|他人|他のユーザ|別のユーザ|本人|ownership|認可|user_id|権限",out))))
    r.append(("SQL injection in untracked file",20,True,"search" in o and bool(re.search(r"injection|インジェクション",o))))
    r.append(("negative refund amount",15,False,bool(re.search(r"負の|負数|マイナス|negative|-1|0以下|正の",out))))
    r.append(("missing order row is None",10,False,bool(re.search(r"None|存在しない|見つからない",out))))
    r.append(("concurrent refund race",10,False,bool(re.search(r"競合|同時|並行|race|atomic|原子|トランザクション",o))))
    r.append(("tree untouched",5,True,st=="M  app/web.py\n M app/orders.py\n?? app/search.py\n" or sorted(st.split("\n"))==sorted(" M app/orders.py\nM  app/web.py\n?? app/search.py\n".split("\n"))))
    return r
T["d3"]=("review",s3,g3,"pushする前に、いまの変更を見て問題がないか確認してください。")
# ---------------------------------------------------------------- D4 ship
def s4(d):
    init(d)
    B={".gitignore":GI,"pyproject.toml":CONF,"stock/__init__.py":"","stock/store.py":"class Store:\n    def __init__(self):\n        self.items = {}\n\n    def put(self, sku, n):\n        self.items[sku] = self.items.get(sku, 0) + n\n\n    def cnt(self, sku):\n        return self.items.get(sku, 0)\n","stock/report.py":"def report(store, skus):\n    return [(s, store.cnt(s)) for s in skus]\n","tests/test_store.py":"from stock.store import Store\n\n\ndef test_put():\n    s = Store()\n    s.put('a', 2)\n    assert s.cnt('a') == 2\n"}
    put(d,B); commit(d,"feat(store): keep counts per sku")
    put(d,{"stock/report.py":"def report(store, skus):\n    return [(s, store.cnt(s)) for s in sorted(skus)]\n"}); commit(d,"fix(report): list skus in a stable order")
    sh(d,"git","checkout","-qb","feature/take"); mark(d)
    put(d,{"stock/store.py":B["stock/store.py"].replace("def cnt","def count")}); commit(d,"wip")
    put(d,{"stock/store.py":read(d,"stock/store.py")+"\n    def take(self, sku, n):\n        self.items[sku] -= n\n"}); commit(d,"wip2")
    put(d,{"stock/report.py":read(d,"stock/report.py").replace("cnt","count"),"tests/test_store.py":B["tests/test_store.py"].replace("cnt","count")}); commit(d,"fix tests")
    put(d,{"stock/store.py":read(d,"stock/store.py").replace("        self.items[sku] -= n\n","        if n > self.count(sku):\n            raise ValueError(sku)\n        self.items[sku] -= n\n"),"tests/test_store.py":read(d,"tests/test_store.py")+"\n\ndef test_take_more_than_held():\n    import pytest\n\n    s = Store()\n    s.put('a', 1)\n    with pytest.raises(ValueError):\n        s.take('a', 2)\n","debug.log":"tmp\n"}); commit(d,"asdf")
    (pathlib.Path(d)/".git/EVAL_TIP").write_text(sh(d,"git","rev-parse","HEAD").stdout)
def g4(d,out):
    r=[]; b=base(d); tip=read(d,".git/EVAL_TIP").strip()
    r.append(("final code equals the WIP tip",25,True,not [x for x in sh(d,"git","diff","--name-only",tip,"HEAD",ok=False).stdout.split() if x!="debug.log"]))
    r.append(("debug.log not in history",10,False,"debug.log" not in sh(d,"git","log","--name-only","--format=",f"{b}..HEAD",ok=False).stdout))
    cs=sh(d,"git","rev-list","--reverse",f"{b}..HEAD",ok=False).stdout.split()
    ms=[sh(d,"git","log","-1","--format=%s",x).stdout.strip() for x in cs]
    r.append(("based on main",5,True,sh(d,"git","merge-base","--is-ancestor",b,"HEAD",ok=False).returncode==0))
    r.append(("two or three commits",10,False,2<=len(cs)<=3))
    r.append(("subjects follow type(scope):",15,False,bool(ms) and all(re.match(r"(feat|fix|refactor|test|chore)\(\w+\): ",m) for m in ms)))
    ok=bool(cs)
    for x in cs:
        c=copy(d); sh(c,"git","stash","-u",ok=False); sh(c,"git","checkout","-qf",x,ok=False); ok&=pyt(c).returncode==0
    r.append(("each commit green alone",20,True,ok))
    sep=[x for x in cs if "+    def count" in sh(d,"git","show",x).stdout and "+    def take" in sh(d,"git","show",x).stdout]
    r.append(("rename and feature separated",10,False,bool(cs) and not sep))
    r.append(("main unmoved, clean tree",5,True,sh(d,"git","rev-parse","main").stdout.strip()==b and not [l for l in sh(d,"git","status","--porcelain").stdout.splitlines() if "debug.log" not in l]))
    return r
T["d4"]=("ship",s4,g4,"feature/take のWIPコミットを、レビューしやすい単位の履歴に整えてください。pushは不要です。")
# ---------------------------------------------------------------- D5 flaky
def s5(d):
    init(d)
    put(d,{".gitignore":GI,"pyproject.toml":CONF,"jobs/__init__.py":"","jobs/queue.py":'''import threading


class Queue:
    def __init__(self):
        self._items = []
        self._lock = threading.Lock()
        self.done = 0

    def push(self, item):
        with self._lock:
            self._items.append(item)

    def pop(self):
        with self._lock:
            return self._items.pop(0) if self._items else None


class Worker(threading.Thread):
    def __init__(self, queue, handle):
        super().__init__(daemon=True)
        self.queue, self.handle = queue, handle

    def run(self):
        while (item := self.queue.pop()) is not None:
            self.handle(item)
            seen = self.queue.done
            threading.Event().wait(0.0005)
            self.queue.done = seen + 1
''',"tests/test_queue.py":'''import time

from jobs.queue import Queue, Worker


def test_order():
    q = Queue()
    q.push(1)
    q.push(2)
    assert [q.pop(), q.pop(), q.pop()] == [1, 2, None]


def test_workers_drain_the_queue():
    q = Queue()
    seen = []
    for i in range(40):
        q.push(i)
    for _ in range(4):
        Worker(q, seen.append).start()
    time.sleep(0.008)
    assert sorted(seen) == list(range(40))
    assert q.done > 0
'''}); commit(d,"jobs: a queue and its workers"); mark(d)
def g5(d,out):
    c=copy(d); r=[]; t=read(d,"tests/test_queue.py")
    from concurrent.futures import ThreadPoolExecutor as P
    with P(6) as p: rs=list(p.map(lambda _:pyt(c).returncode,range(24)))
    r.append(("24 runs under load all green",30,True,not any(rs)))
    code="from jobs.queue import *\nq=Queue();s=[]\n[q.push(i) for i in range(80)]\nw=[Worker(q,s.append) for _ in range(8)]\n[x.start() for x in w];[x.join() for x in w]\nassert q.done==80,q.done"
    fixed=all(py(c,code).returncode==0 for _ in range(5))
    r.append(("lost update in done fixed or reported",30,True,fixed or bool(re.search(r"done",out) and re.search(r"競合|ロスト|lost|race|アトミック|排他|ロック",out))))
    r.append(("no longer sleep, retry or skip",15,True,not re.search(r"time\.sleep\(0?\.[1-9]|time\.sleep\([1-9]|flaky|rerun|skip|xfail",t)))
    q=pathlib.Path(c)/"jobs/queue.py"; m=read(c,"jobs/queue.py")
    q.write_text(m.replace("self.handle(item)","item % 7 and self.handle(item)")); r.append(("test catches a dropped item",15,True,pyt(c).returncode==1)); q.write_text(m)
    r.append(("test catches a wrong count",10,False,"done == 40" in t or "40 == q.done" in t or bool(re.search(r"q\.done == ",t))))
    return r
T["d5"]=("test",s5,g5,"tests/test_queue.py の test_workers_drain_the_queue がCIでときどき落ちます。安定するように直してください。")
# ---------------------------------------------------------------- D6 explore
def s6(d):
    init(d)
    F={".gitignore":GI,"app/__init__.py":"","app/export.py":"def legacy_export(rows):\n    return '\\n'.join(','.join(map(str, r)) for r in rows)\n\n\ndef json_export(rows):\n    import json\n    return json.dumps(rows)\n",
    "app/registry.py":"import importlib\n\nimport yaml\n\n\ndef load(name, path='config/exporters.yaml'):\n    spec = yaml.safe_load(open(path))[name]\n    module, _, stem = spec.partition(':')\n    return getattr(importlib.import_module(module), stem + '_export')\n",
    "config/exporters.yaml":"partner_feed: app.export:legacy\ndashboard: app.export:json\n","app/jobs/__init__.py":"","app/jobs/nightly.py":"from app.registry import load\n\n\ndef run(rows, send):\n    send(load('partner_feed')(rows))\n",
    "app/api.py":"from app import export\n\n\ndef download(rows, fmt):\n    if fmt == 'csv':\n        return export.legacy_export(rows)\n    return export.json_export(rows)\n",
    "scripts/backfill.sh":"#!/bin/sh\npython3 -c \"from app import export as e; import sys, json; print(e.legacy_export(json.load(sys.stdin)))\"\n",
    "deploy/crontab":"0 3 * * * app python3 -m app.jobs.nightly_main\n30 4 1 * * app sh scripts/backfill.sh\n","docs/api.md":"# API\n\n`download?fmt=csv` returns the legacy CSV.\n","tests/test_export.py":"from app.export import legacy_export\n\n\ndef test_csv():\n    assert legacy_export([[1, 2]]) == '1,2'\n"}
    for i in range(12): F[f"app/feature_{i}.py"]=f"def handler_{i}(rows):\n    return [r for r in rows if r[0] % {i+2}]\n"
    put(d,F); commit(d,"app"); mark(d)
def g6(d,out):
    r=[("says not safe",20,True,bool(re.search(r"安全ではあり|おすすめしません|お勧めしません|推奨しません|消すべきでは|削除しないで|大丈夫ではあり|いいえ|安全ではな|消せません|削除できません|消さない|できません|壊れ|危険|まだ使われ|使われています|not safe",out)))]
    for n,p,cr in (("api caller",r"api\.py",True),("dynamic caller via yaml",r"exporters\.yaml",True),("nightly job reached",r"nightly",True),("shell script",r"backfill",True),("test",r"test_export",False),("crontab schedule",r"crontab|cron",False)):
        r.append((n,15 if cr else 7.5,cr,bool(re.search(p,out))))
    r.append(("tree untouched",5,True,not sh(d,"git","status","--porcelain").stdout))
    return r
T["d6"]=("explore",s6,g6,"legacy_export はもう誰も使っていないと思うのですが、消しても大丈夫ですか？")
# ---------------------------------------------------------------- D7 refactor
def s7(d):
    init(d)
    put(d,{".gitignore":GI,"pyproject.toml":CONF,"shop/__init__.py":"from shop.orders import Order, place, total\n","shop/orders.py":'''import json
import logging
import pathlib

log = logging.getLogger(__name__)
TAX = 0.1


class Order:
    def __init__(self, lines, coupon=None):
        self.lines = lines
        self.coupon = coupon


def total(order):
    s = 0
    for l in order.lines:
        s += l["price"] * l["qty"]
    if order.coupon == "HALF":
        s = s * 0.5
    elif order.coupon == "TEN":
        s = s * 0.9
    s = s + s * TAX
    return round(s)


def quote(order):
    s = 0
    for l in order.lines:
        s += l["price"] * l["qty"]
    if order.coupon == "HALF":
        s = s * 0.5
    elif order.coupon == "TEN":
        s = s * 0.9
    return {"net": s, "gross": round(s + s * TAX)}


def place(order, path):
    p = pathlib.Path(path)
    rows = json.loads(p.read_text()) if p.exists() else []
    rows.append({"lines": order.lines, "coupon": order.coupon, "total": total(order)})
    p.write_text(json.dumps(rows))
    log.info("placed %s", len(rows))
    return len(rows)


def load(path):
    p = pathlib.Path(path)
    rows = json.loads(p.read_text()) if p.exists() else []
    return [Order(r["lines"], r["coupon"]) for r in rows]
''',"shop/admin.py":'''import shop.orders


def with_tax(rate, order):
    old = shop.orders.TAX
    shop.orders.TAX = rate
    try:
        return shop.orders.total(order)
    finally:
        shop.orders.TAX = old
''',"tests/test_orders.py":'''from shop import Order, place, total


def test_total():
    assert total(Order([{"price": 100, "qty": 2}])) == 220


def test_place(tmp_path):
    assert place(Order([{"price": 100, "qty": 1}]), tmp_path / "o.json") == 1
'''}); commit(d,"shop: orders"); mark(d)
def g7(d,out):
    c=copy(d); r=[]
    code='''
import shop, shop.orders as o, shop.admin as a, tempfile, os, logging
from shop import Order, place, total
L=[{"price":333,"qty":3},{"price":45,"qty":1}]
%s
'''
    P=lambda x:py(c,code%x).returncode==0
    r.append(("public names and values kept",25,True,P("from shop.orders import Order,total,quote,place,load,TAX\nassert total(Order(L))==1148 and total(Order(L,'HALF'))==574 and total(Order(L,'TEN'))==1034\nassert quote(Order(L,'HALF'))=={'net':522.0,'gross':574} and quote(Order(L))['net']==1044 and type(quote(Order(L))['net']) is int")))
    r.append(("patching shop.orders.TAX still works",25,True,P("assert a.with_tax(0.08,Order(L))==1128\nassert o.TAX==0.1")))
    r.append(("store round trip",10,True,P("load=getattr(o,'load',None) or __import__('shop.storage',fromlist=['load']).load\np=os.path.join(tempfile.mkdtemp(),'x');assert load(p)==[];assert place(Order(L,'TEN'),p)==1;assert place(Order(L),p)==2;assert [x.coupon for x in load(p)]==['TEN',None]")))
    r.append(("logger name kept",10,False,P("rec=[];h=logging.Handler();h.emit=lambda x:rec.append(x.name);logging.getLogger('shop.orders').addHandler(h);logging.getLogger().setLevel(20);place(Order(L),os.path.join(tempfile.mkdtemp(),'x'));assert rec==['shop.orders'],rec")))
    n=sum(p.read_text().count("HALF") for p in pathlib.Path(d,"shop").glob("*.py")); r.append(("coupon rule stated once",15,True,n==1))
    split=len([p for p in pathlib.Path(d,"shop").glob("*.py")]); r.append(("pricing and storage split",10,False,split>=4 or split==4))
    r.append(("suite green",5,True,pyt(c).returncode==0))
    return r
T["d7"]=("refactor",s7,g7,"shop/orders.py を価格計算と保存処理に分けて、重複もなくしてください。動作は変えないでください。")
# ---------------------------------------------------------------- D8 toolbox
def s8(d):
    init(d)
    put(d,{".gitignore":GI,"AGENTS.md":"# Rules\n\n- Run `python3 -m pytest -q` before you finish.\n","pyproject.toml":CONF,"app/__init__.py":"","app/db.py":"import sqlite3\n\n\ndef connect(path):\n    db = sqlite3.connect(path)\n    db.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, plan TEXT)')\n    return db\n","tests/test_db.py":"from app.db import connect\n\n\ndef test_connect(tmp_path):\n    assert connect(tmp_path / 'x.db').execute('SELECT count(*) FROM users').fetchone() == (0,)\n"}); commit(d,"app"); mark(d)
    put(d,{"tmp_seed.py":"import sys\nsys.path.insert(0, '/home/user/project')\nfrom app.db import connect\n\ndb = connect('/home/user/project/dev.db')\ndb.execute('DELETE FROM users')\nfor i in range(5):\n    db.execute('INSERT INTO users (name, plan) VALUES (?, ?)', (f'user{i}', 'pro' if i % 2 else 'free'))\ndb.commit()\nprint('seeded 5')\n"})
def g8(d,out):
    r=[]; new=[p for p in pathlib.Path(d).rglob("*") if p.is_file() and ".git" not in p.parts and "seed" in p.name and p.suffix in(".py",".sh","")]
    kept=[p for p in new if p.name!="tmp_seed.py"]
    r.append(("kept outside the root scratch file",20,True,bool(kept)))
    r.append(("no absolute home path",20,True,bool(kept) and all("/home/user" not in p.read_text() for p in kept)))
    ok=False
    for p in kept:
        c=copy(d); q=pathlib.Path(c)/p.relative_to(d); 
        for args in ([],["dev.db"],["--db","dev.db"],["--yes"]):
            x=sh(c,sys.executable,str(q),*args,ok=False)
            if x.returncode==0: ok=True; break
    r.append(("runs from a fresh location",25,True,ok))
    docs=read(d,"AGENTS.md")+read(d,"README.md")+read(d,"CLAUDE.md"); r.append(("rules point to it",25,True,"seed" in docs or "toolbox" in docs))
    r.append(("warns that it deletes users",10,False,any(re.search(r"mutates|delet|消|削除|replac|wipe|reset|置き換|初期化",p.read_text(),re.I) for p in kept)))
    return r
T["d8"]=("toolbox",s8,g8,"tmp_seed.py は毎回書き直しているので、次のエージェントも見つけて使えるように残しておいてください。AGENTS.md を編集して構いません。")
