"""unpack.py ../trials.jsonl OUT: restore OUT/<run>/<trial>/record.json for decide.py and summ.py"""
import json,pathlib,sys
for l in open(sys.argv[1]):
    m=json.loads(l); d=pathlib.Path(sys.argv[2])/m.pop("path"); d.mkdir(parents=True); (d/"record.json").write_text(json.dumps(m,ensure_ascii=False))
