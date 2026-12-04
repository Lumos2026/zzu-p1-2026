"""Deterministic data checks; not a semantic assessor. Python 3.8+ stdlib."""
import json, re, sys
from collections import Counter
from pathlib import Path

MODE='latex'

def diag(ok, tag):
    return [] if ok else [tag]

def inspect(mode,x):
    problems=[]
    log = x['log']
    patterns = ['undefined (?:references|citations|control sequence)', '(?:Reference|Citation) .+ undefined', 'multiply[- ]defined', '^! ', 'Fatal error']
    problems += diag(not any((re.search(p, log, re.I | re.M) for p in patterns)), 'TeX error or unresolved reference/citation')
    problems += diag(type(x.get('exit_code')) is int and x['exit_code'] == 0 and (x.get('pdf_exists') is True), 'no verified successful PDF build')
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
