"""Deterministic data checks; not a semantic assessor. Python 3.8+ stdlib."""
import json, re, sys
from collections import Counter
from pathlib import Path

MODE='nano'

def pkey(value):
    return str(value).strip()

def nonempty(value):
    return bool(pkey(value)) and value is not None

def diag(ok, tag):
    return [] if ok else [tag]

def unique(rows, field="id"):
    values=[r.get(field) for r in rows]
    return diag(all(nonempty(v) for v in values) and len(values)==len(set(values)),f"missing/duplicate {field}")

def inspect(mode,x):
    problems=[]
    rows = x['assertions']
    ev = x['evidence']
    have = {r['id'] for r in ev if nonempty(r.get('locator'))}
    problems += unique(rows) + unique(ev)
    for r in rows:
        problems += diag(r.get('evidence_id') in have, 'unresolved evidence ID')
        problems += diag(all((nonempty(r.get(k)) for k in ('subject', 'predicate', 'object', 'scope'))), 'incomplete scoped assertion')
    return problems

def main():
    if len(sys.argv)!=2:
        print("usage: python3 audit.py sidecar.json",file=sys.stderr)
        return 2
    try:
        x=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
        problems=inspect(MODE,x)
    except (OSError,ValueError,KeyError,TypeError) as e:
        print(json.dumps({"status":"invalid_input","detail":str(e)},ensure_ascii=False))
        return 2
    print(json.dumps({"status":"review" if problems else "pass","flags":problems},ensure_ascii=False))
    return bool(problems)

if __name__=="__main__":
    sys.exit(main())
