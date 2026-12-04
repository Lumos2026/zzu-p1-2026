"""Deterministic data checks; not a semantic assessor. Python 3.8+ stdlib."""
import json, re, sys
from collections import Counter
from pathlib import Path

MODE='citations'

def pkey(value):
    return str(value).strip()

def nonempty(value):
    return bool(pkey(value)) and value is not None

def diag(ok, tag):
    return [] if ok else [tag]

def unique(rows, field="id"):
    values=[r.get(field) for r in rows]
    return diag(all(nonempty(v) for v in values) and len(values)==len(set(values)),f"missing/duplicate {field}")

def normdoi(d):
    return re.sub(r"^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)","",pkey(d),flags=re.I).lower()

def inspect(mode,x):
    problems=[]
    refs = x['references']
    uses = x['uses']
    ids = {r['id'] for r in refs}
    problems += unique(refs)
    dois = [normdoi(r['doi']) for r in refs if nonempty(r.get('doi'))]
    problems += diag(len(dois) == len(set(dois)), 'duplicate DOI needs review')
    problems += diag(set(uses) <= ids, 'unknown citation key')
    if 'ordinals' in x:
        problems += diag(x['ordinals'] == {k: i for i, k in enumerate(dict.fromkeys(uses), 1)}, 'numbering not in first-use order')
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
