"""Draft an introduction and related work with a source ledger, auditable literature comparisons, scoped gaps, and contribution claims checked against manuscript artifacts."""
from collections import defaultdict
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
    claims = index(doc["claims"])
    coverage = defaultdict(list)
    for key, row in claims.items():
        role = row["kind"]
        anchored = verify_links(row,sources,issues)
        types = {source["kind"] for source in anchored}
        coverage[role].append(key)
        if not row.get("sentence"):
            issues.append(f"{key}: missing assertion text")
        if role == "prior_work" and "literature" not in types:
            issues.append(f"{key}: prior work has no literature source")
        if role == "gap":
            if "literature" not in types or not row.get("scope") or not row.get("reasoning"):
                issues.append(f"{key}: gap needs cited limitation, scope and inference")
            if re.search(r"\b(?:no prior work|first ever|never been studied)\b|尚无人|首次提出|从未研究",row.get("sentence",""),re.I):
                issues.append(f"{key}: verify novelty wording against search coverage")
        if role == "contribution":
            state = row.get("state")
            if state not in {"proposed","executed","planned"}:
                issues.append(f"{key}: unknown contribution state")
            if state=="executed" and not types.intersection({"own_method","own_result"}):
                issues.append(f"{key}: executed contribution lacks own artifact")
            if row.get("quantified") and "own_result" not in types:
                issues.append(f"{key}: reported magnitude lacks own result")
    required = doc.get("required_roles",["background","prior_work","gap","contribution"])
    missing = [role for role in required if not coverage.get(role)]
    if missing:
        issues.append(f"missing draft roles: {', '.join(missing)}")
    return {"issues":issues,"role_coverage":dict(coverage),"claims":list(claims.values())}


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
