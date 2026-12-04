"""Polish scientific prose sentence by sentence, delivering a complete editable revision and an exact, traceable change list while protecting empirical claims and qualifiers."""
from collections import Counter
from pathlib import Path
import argparse
import json
import re


def index(rows):
    result = {}
    for row in rows:
        key = row["id"]
        if not isinstance(key, str) or not key.strip() or key in result:
            raise ValueError(f"ID must be unique, nonempty text: {key!r}")
        result[key] = row
    return result


def literals(text):
    pattern = r"\\(?:cite\w*|ref|eqref)\{[^{}]+\}|\[[\d ,;–-]+\]|(?:Fig(?:ure)?\.?|Table|Eq\.)\s*\d+[a-z]?|(?<![A-Za-z0-9])[-−+]?(?:\d+(?:[.,]\d+)*|\.\d+)(?:[eE][-+]?\d+)?(?:\s?(?:%|mg|kg|mm|cm|Hz|s|mL|µm|μm|°C)\b|\s?%)?"
    return Counter(re.sub(r"\s+", "", m.group()).casefold() for m in re.finditer(pattern, text, re.I))


def meaning_signals(text):
    categories = {
        "uncertain": r"\b(?:may|might|could|possibly|possible|suggests?|likely|potentially|potential)\b|可能|或许|提示|尚不确定",
        "negation": r"\b(?:not|no|never|neither|without|cannot)\b|不|未|无",
        "causal": r"\b(?:caus(?:e|es|ed|al)|leads? to|results? in|responsible for)\b|导致|引起",
        "restriction": r"\b(?:only|unless|at least|at most|except|under the condition)\b|仅|除非|至少|至多",
    }
    return {category for category, pattern in categories.items() if re.search(pattern,text,re.I)}


def process(doc):
    original, revised = index(doc["sentences"]), index(doc["revisions"])
    issues = []
    if list(original) != list(revised):
        issues.append("sentence IDs were skipped, added, or reordered")
    changes = []
    for key, source in original.items():
        if key not in revised:
            continue
        entry = revised[key]
        before, after = source["text"], entry["text"]
        if not before.strip() or not after.strip() or not source.get("locator"):
            issues.append(f"{key}: missing text or location")
        if before == after:
            continue
        drift = sorted(meaning_signals(before) ^ meaning_signals(after))
        dangerous = literals(before) != literals(after)
        if dangerous:
            issues.append(f"{key}: protected numeric, unit, or reference tokens changed")
        if drift:
            issues.append(f"{key}: verify claim signals {', '.join(drift)}")
        if not entry.get("reason") or not entry.get("type"):
            issues.append(f"{key}: missing reason or change type")
        changes.append({"id":key,"locator":source["locator"],"before":before,"after":after,
                        "type":entry.get("type"),"reason":entry.get("reason"),
                        "confirmed":not (dangerous or drift)})
    return {"issues":issues,"coverage":{"source":len(original),"revised":len(revised)},
            "changes":changes,"ordered_revisions":[revised[i] for i in original if i in revised]}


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
