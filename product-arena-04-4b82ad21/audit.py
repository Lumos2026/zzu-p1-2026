"""Deterministic data checks; not a semantic assessor. Python 3.8+ stdlib."""
import json, re, sys
from collections import Counter
from pathlib import Path

MODE='intro'

def pkey(value):
    return str(value).strip()

def nonempty(value):
    return bool(pkey(value)) and value is not None

def diag(ok, tag):
    return [] if ok else [tag]

def inspect(mode,x):
    problems=[]
    for r in x['claims']:
        if r.get('kind') in ('gap', 'finding', 'contribution', 'prior_work'):
            problems += diag(bool(r.get('locators')) and all((nonempty(l) for l in r['locators'])), 'assertive sentence lacks citations or artifact anchors')
        if r.get('kind') == 'contribution':
            problems += diag(r.get('status') in ('executed', 'planned', 'unconfirmed'), 'contribution execution status missing')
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
