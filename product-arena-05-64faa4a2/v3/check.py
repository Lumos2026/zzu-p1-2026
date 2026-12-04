"""Reconstruct methods and experiments from actual configuration, execution logs and artifacts, checking run-specific settings, splits, controls and reproducibility details."""
from collections import defaultdict
from pathlib import Path
import argparse
import json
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
    grouped = defaultdict(dict)
    parameters = index(doc["parameters"])
    differences = []
    for key,row in parameters.items():
        verify_links(row,sources,issues)
        ident = tuple(row[k] for k in ("run","phase","field"))
        if any(not isinstance(k,str) or not k for k in ident) or row["kind"] not in {"observed","configured","default"}:
            issues.append(f"{key}: invalid parameter coordinates or kind")
            continue
        value = (json.dumps(row["value"],ensure_ascii=False,sort_keys=True),row.get("unit",""))
        grouped[ident].setdefault(row["kind"],{}).setdefault(value,[]).append(key)
    resolved = []
    for coord,layers in grouped.items():
        for kind,values in layers.items():
            if len(values)>1:
                issues.append(f"{'/'.join(coord)}: conflicting {kind} sources")
        if any(len(values)>1 for values in layers.values()):
            continue
        order = [kind for kind in ("observed","configured","default") if kind in layers]
        chosen = order[0]
        (encoded,unit),ids = next(iter(layers[chosen].items()))
        for kind in order[1:]:
            if (encoded,unit) not in layers[kind]:
                differences.append({"coordinates":coord,"chosen":ids,"other":list(layers[kind].values())[0],"status":"check_override_or_conflict"})
        resolved.append(dict(zip(("run","phase","field"),coord)) |
                        {"kind":chosen,"value":json.loads(encoded),"unit":unit,"parameter_ids":ids})
    by_coord = {(r["run"],r["phase"],r["field"]):r["kind"] for r in resolved}
    gaps = []
    for item in doc.get("required",[]):
        coord = tuple(item[k] for k in ("run","phase","field"))
        found = by_coord.get(coord)
        if not found or (item.get("observed_required") and found!="observed"):
            gaps.append({"coordinates":coord,"available_kind":found})
    if gaps:
        issues.append("required experimental metadata has unresolved gaps")
    return {"issues":issues,"resolved":resolved,"differences":differences,"gaps":gaps}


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
