"""Protect scientific literals, restore them after translation, and check alignment."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

MARKER = re.compile(r"⟦PG_[0-9]+⟧")
UNIT = (
    r"(?:°[CF]|°|%|‰|[µμu]m|[µμu]L|[µμu]g|mm|cm|nm|km|mL|"
    r"mol|mmol|ms|s|min|h|mg|kg|g|kHz|Hz|mM|MPa|kPa|Pa|eV|dB|mV|V)"
)
NUMBER = r"[+−-]?(?:\d+(?:[.,]\d+)*|\.\d+)(?:[Ee][+−-]?\d+)?"
LITERAL = re.compile(
    r"(?P<math>\\\([^\n]*?\\\)|\\\[[\s\S]*?\\\]|\$\$[\s\S]*?\$\$|"
    r"(?<![\\$])\$(?!\$)[^$\n]+(?<!\\)\$(?!\$))"
    r"|(?P<doi>\b10\.\d{4,9}/[A-Za-z0-9._;()/:+-]+(?<![.,;:]))"
    r"|(?P<cite>\\(?:cite\w*|ref|eqref|autoref)(?:\[[^\]\n]*\]){0,2}\{[^{}\n]+\}"
    r"|\[\s*\d+(?:\s*[,;–−-]\s*\d+)*\s*\])"
    r"|(?P<label>\b(?:Fig(?:ure)?\.?|Table\.?|Eq(?:uation)?\.?)\s*"
    r"(?:\(\d+[A-Za-z]?\)|[A-Za-z]?\d+(?:\.\d+)*[A-Za-z]?))"
    r"|(?P<quantity>(?<![A-Za-z0-9_.])" + NUMBER
    + r"(?:\s*[–−-]\s*" + NUMBER + r")?"
    + r"(?:[ \t]*" + UNIT + r"(?![A-Za-z0-9]))?(?![A-Za-z0-9]))",
    re.IGNORECASE,
)


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n",
                          encoding="utf-8")


def segments(value):
    rows = value["segments"]
    if not isinstance(rows, list):
        raise ValueError("segments must be a list")
    ids = [row["id"] for row in rows]
    if any(not isinstance(key, (str, int)) or isinstance(key, bool) or key == ""
           for key in ids) or len(ids) != len(set(ids)):
        raise ValueError("segment IDs must be unique nonempty strings or integers")
    return rows


def protect(value):
    output = []
    for row in segments(value):
        source = row["source"]
        if MARKER.search(source):
            raise ValueError(f"{row['id']}: original contains a reserved marker")
        literals = {}

        def replace(match):
            marker = f"⟦PG_{len(literals) + 1:04d}⟧"
            literals[marker] = match.group()
            return marker

        masked = LITERAL.sub(replace, source)
        output.append({**row, "masked_source": masked, "literals": literals})
    return {"segments": output}


def restore(protected, translated):
    sources = segments(protected)
    targets = segments(translated)
    if [row["id"] for row in sources] != [row["id"] for row in targets]:
        raise ValueError("translated IDs do not match protected segment order")
    output = []
    for source, translated_row in zip(sources, targets):
        target = translated_row["target"]
        literals = source["literals"]
        actual = Counter(MARKER.findall(target))
        expected = Counter(literals.keys())
        if actual != expected:
            raise ValueError(
                f"{source['id']}: missing {(expected-actual).most_common()}, "
                f"duplicate or unknown {(actual-expected).most_common()}"
            )
        restored = MARKER.sub(lambda match: literals[match.group()], target)
        if "⟦PG_" in restored:
            raise ValueError(f"{source['id']}: damaged placeholder")
        output.append({"id": source["id"], "source": source["source"], "target": restored})
    return {"segments": output}


def fingerprint(text):
    tokens = []
    for match in LITERAL.finditer(text):
        value = match.group()
        if match.lastgroup in {"label", "quantity"}:
            value = re.sub(r"\s+", "", value)
        if match.lastgroup == "label":
            number = re.search(r"([A-Za-z]?\d+(?:\.\d+)*[A-Za-z]?)\)?$", value)
            if number:
                value = f"{value[0].lower()}:{number.group(1)}"
        tokens.append(value)
    return Counter(tokens)


def check(value):
    rows = segments(value)
    flags = []
    if [row["id"] for row in rows] != value["expected_ids"]:
        flags.append("segment omission, duplicate, or order changed")
    terms = value.get("termbase", [])
    for row in rows:
        label = str(row["id"])
        status = row.get("status")
        if status in {"unclear", "skipped", "unreadable", "partial", "pending"}:
            if not (row.get("notes") or row.get("reason")):
                flags.append(f"{label}: missing status reason")
            continue
        if status != "ok":
            flags.append(f"{label}: missing or invalid status")
            continue
        source, target = row.get("source", ""), row.get("target", "")
        if not source.strip() or not target.strip() or not row.get("locator"):
            flags.append(f"{label}: source, target or locator missing")
        orig, revised = fingerprint(source), fingerprint(target)
        if orig != revised:
            flags.append(f"{label}: check literals missing={dict(orig-revised)} added={dict(revised-orig)}")
        for term in terms:
            original = term.get("source_term", "")
            expected = term.get("target_term", "")
            if not original or not expected:
                continue
            if original.isascii():
                pattern = r"(?<![A-Za-z0-9])" + re.escape(original) + r"(?![A-Za-z0-9])"
                occurs = re.search(pattern, source, re.IGNORECASE)
            else:
                occurs = original in source
            variants = term.get("variants") or []
            if occurs and not any(word.casefold() in target.casefold() for word in [expected, *variants] if word):
                flags.append(f"{label}: verify locked term {original!r}")
    return flags


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check").add_argument("input")
    protect_cmd = sub.add_parser("protect")
    protect_cmd.add_argument("input")
    protect_cmd.add_argument("output")
    restore_cmd = sub.add_parser("restore")
    restore_cmd.add_argument("protected")
    restore_cmd.add_argument("translated")
    restore_cmd.add_argument("output")
    args = parser.parse_args()
    try:
        if args.command == "protect":
            save(args.output, protect(load(args.input)))
        elif args.command == "restore":
            save(args.output, restore(load(args.protected), load(args.translated)))
        else:
            flags = check(load(args.input))
            print(json.dumps({"status": "review" if flags else "pass", "flags": flags}, ensure_ascii=False))
            return 1 if flags else 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(json.dumps({"status": "invalid_input", "detail": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
