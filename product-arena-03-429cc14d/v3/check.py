"""Reconcile references in an editable manuscript, build a first-use numbering plan from verified citation spans, and map duplicate DOI records or unresolved metadata for review."""
from pathlib import Path
from urllib.parse import unquote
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


def doi_key(text):
    stripped = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", text.strip(), flags=re.I)
    return unquote(stripped).strip().casefold()


def process(doc):
    references = index(doc["references"])
    raw = doc["manuscript"]
    issues = []
    aliases = {}
    canonical = {}
    for key, row in references.items():
        value = doi_key(row.get("doi", ""))
        if not value:
            aliases[key] = key
            continue
        if not re.fullmatch(r"10\.\d{4,9}/\S+",value):
            issues.append(f"{key}: invalid DOI")
            aliases[key] = key
            continue
        compare = (norm(row.get("title", "")).casefold(),row.get("year"))
        prior = canonical.setdefault(value, (key, compare))
        if prior[0] != key and (not compare[0] or not compare[1] or prior[1] != compare):
            issues.append(f"{key}: DOI metadata needs review against {prior[0]}")
            aliases[key] = key
        else:
            aliases[key] = prior[0]
    numbered = {}
    parts = []
    coordinates = []
    cursor = 0
    for item in sorted(doc["citations"], key=lambda r:r["start"]):
        start, end = item["start"], item["end"]
        keys = item["ref_ids"]
        safe = type(start) is int and type(end) is int and cursor <= start < end <= len(raw)
        if not safe or raw[start:end] != item["text"] or not keys or set(keys)-aliases.keys():
            issues.append(f"{start}: overlapping, unresolved, or mismatched citation span")
            continue
        distinct = list(dict.fromkeys(aliases[k] for k in keys))
        values = [numbered.setdefault(k,len(numbered)+1) for k in distinct]
        marker = "["+", ".join(map(str,values))+"]"
        parts.extend([raw[cursor:start],marker])
        coordinates.append({"start":start,"end":end,"old":item["text"],"new":marker,"ref_ids":distinct})
        cursor=end
    parts.append(raw[cursor:])
    return {"issues":issues,"manuscript":"".join(parts),"citation_changes":coordinates,"aliases":aliases,
            "ordered_references":[{**references[key],"number":num} for key,num in numbered.items()]}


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
