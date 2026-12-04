"""Turn a scientific paper into section-aligned research notes with coverage, traceable text evidence, explicit gaps, and verified simple derived values."""
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
import argparse
import json
import re
import unicodedata


def index(rows):
    result = {}
    for row in rows:
        key = row["id"]
        if not isinstance(key, str) or not key.strip() or key in result:
            raise ValueError(f"ID must be unique, nonempty text: {key!r}")
        result[key] = row
    return result


def norm(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def evidence(doc, issues):
    sources = index(doc["spans"])
    for key, row in sources.items():
        if not all(isinstance(row.get(k), str) and row[k].strip()
                   for k in ("document", "locator", "text")):
            issues.append(f"{key}: incomplete source excerpt")
    return sources


def verify_links(item, sources, issues, key="evidence"):
    links = item.get(key, [])
    if not isinstance(links, list) or not links:
        issues.append(f"{item['id']}: missing {key}")
        return []
    valid = []
    for link in links:
        span = sources.get(link.get("span"))
        excerpt = norm(link.get("quote", ""))
        if not span or not excerpt or excerpt not in norm(span.get("text", "")):
            issues.append(f"{item['id']}: quote does not match span {link.get('span')}")
        else:
            valid.append(span)
    return valid


def process(doc):
    issues = []
    sources = evidence(doc,issues)
    note_rows = index(doc["notes"])
    coverage = defaultdict(set)
    for key,row in note_rows.items():
        mode, topic = row["status"],row["topic"]
        coverage[topic].add(mode)
        if not row.get("section") or not row.get("statement"):
            issues.append(f"{key}: missing heading or statement")
        if mode in {"unreported","unreadable"}:
            if not row.get("reason") or not row.get("search_scope"):
                issues.append(f"{key}: mark why and where you looked")
            continue
        if mode not in {"reported","conflict","derived"}:
            issues.append(f"{key}: unknown status")
            continue
        verified = verify_links(row,sources,issues)
        if mode=="conflict" and len({(r["document"],r["locator"]) for r in verified})<2:
            issues.append(f"{key}: conflict needs two different source locations")
        if mode=="derived":
            operands=row["operands"]
            op=row.get("operation")
            if len(operands)!=2 or op not in {"add","subtract","ratio"}:
                issues.append(f"{key}: unsupported or incomplete derivation")
                continue
            quotes=[norm(e.get("quote","")) for e in row["evidence"]]
            if any(not any(re.search(r"(?<![\d.])"+re.escape(str(x))+r"(?!\d|\.\d)",q) for q in quotes) for x in operands):
                issues.append(f"{key}: a derivation operand has no numeric source evidence")
            a,b=[Decimal(str(x)) for x in operands]
            actual = a+b if op=="add" else a-b if op=="subtract" else a/b
            expected=Decimal(str(row["value"]))
            tolerance=Decimal(str(row.get("tolerance","0")))
            if tolerance<0 or abs(actual-expected)>tolerance:
                issues.append(f"{key}: reported derivation disagrees with the operands")
    missing=sorted(set(doc.get("required",["questions","data","methods","results","conclusions","limitations"]))-coverage.keys())
    if missing:
        issues.append("missing note topics: "+", ".join(missing))
    return {"issues":issues,"coverage":{k:sorted(v) for k,v in coverage.items()},"notes":list(note_rows.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, help="write the structured result to this file")
    args = parser.parse_args()
    try:
        result = process(json.loads(args.input.read_text(encoding="utf-8")))
        raw = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            args.output.write_text(raw, encoding="utf-8")
        else:
            print(raw, end="")
        return int(bool(result["issues"]))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, ArithmeticError) as error:
        print(json.dumps({"issues": [str(error)]}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
