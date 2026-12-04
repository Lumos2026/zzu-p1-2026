"""Deterministic data checks; not a semantic assessor. Python 3.8+ stdlib."""
import json, re, sys
from collections import Counter
from pathlib import Path

MODE='translation'

def pkey(value):
    return str(value).strip()

def nonempty(value):
    return bool(pkey(value)) and value is not None

def diag(ok, tag):
    return [] if ok else [tag]

def unique(rows, field="id"):
    values=[r.get(field) for r in rows]
    return diag(all(nonempty(v) for v in values) and len(values)==len(set(values)),f"missing/duplicate {field}")

def monetary_tokens(txt):
    return Counter(re.sub(r"\s+","",v) for v in re.findall(r"\[[0-9, –\-]+\]|\\(?:cite|ref|eqref)\{[^{}]+\}|(?<![A-Za-z0-9_.])[+\-−]?\d+(?:[.,]\d+)*(?:\s?(?:%|mm\b|mg\b|kg\b|Hz\b|ms\b|mL\b))?",txt))

def inspect(mode,x):
    problems=[]
    seg = x['segments']
    actual = [s.get('id') for s in seg]
    problems += unique(seg)
    problems += diag(actual == x['expected_ids'], 'segment omission, duplication or order change')
    for row in seg:
        if row.get('status', 'ok') == 'ok':
            problems += diag(monetary_tokens(row['source']) == monetary_tokens(row['target']), f"verify literal quantities/citations: {row.get('id')}")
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
