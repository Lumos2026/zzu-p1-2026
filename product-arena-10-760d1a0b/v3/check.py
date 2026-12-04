"""Build a directed, evidence-backed graph from supplied scientific sources and answer reproducible graph queries with exact source excerpts and condition-specific conflicts."""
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
    spans = evidence(doc,issues)
    nodes = index(doc["nodes"])
    edges = index(doc["edges"])
    allowed = set(doc.get("allowed_predicates",[]))
    endpoint_types = doc.get("endpoint_types",{})
    usable_nodes = {}
    for key,node in nodes.items():
        checked = verify_links(node,spans,issues)
        if len(checked)!=len(node.get("evidence",[])) or not checked or not node.get("label") or not node.get("type"):
            issues.append(f"{key}: incomplete or unverified node")
        else:
            usable_nodes[key] = node
    grouped = {}
    polarities = defaultdict(set)
    for key,edge in edges.items():
        src,rel,dst = (edge.get(k) for k in ("source","predicate","target"))
        scope,polarity = edge.get("scope"),edge.get("polarity")
        checked = verify_links(edge,spans,issues)
        if src not in usable_nodes or dst not in usable_nodes or not rel or not scope or polarity not in {"asserted","negated","uncertain"}:
            issues.append(f"{key}: endpoints, predicate, conditions, or polarity missing")
            continue
        if allowed and rel not in allowed:
            issues.append(f"{key}: predicate outside declared vocabulary")
            continue
        if rel in endpoint_types and endpoint_types[rel] != [usable_nodes[src]["type"],usable_nodes[dst]["type"]]:
            issues.append(f"{key}: predicate endpoint types or direction do not match")
            continue
        if not checked or len(checked)!=len(edge["evidence"]):
            continue
        ident=(src,rel,dst,scope,polarity)
        packed={**edge,"evidence":[{"span":link["span"],"quote":link["quote"],
                                    "document":source["document"],"locator":source["locator"]}
                                   for link,source in zip(edge["evidence"],checked)]}
        if ident in grouped:
            prior = grouped[ident]
            if prior.get("value") != edge.get("value") or prior.get("unit") != edge.get("unit"):
                issues.append(f"{key}: conflicting values or units on the same scoped claim")
                extra = grouped.setdefault((*ident,key),packed)
                extra["value_conflict"] = True
                prior["value_conflict"] = True
            else:
                prior["merged_ids"].append(key)
                for proof in packed["evidence"]:
                    if proof not in prior["evidence"]:
                        prior["evidence"].append(proof)
        else:
            grouped[ident] = {**packed,"merged_ids":[key]}
        polarities[ident[:4]].add(polarity)
    if not grouped:
        issues.append("no edges were derived from verified source excerpts")
    results=[]
    fields={"source","predicate","target","scope","polarity"}
    for key,query in index(doc.get("queries",[])).items():
        if query.keys()-fields-{"id"}:
            issues.append(f"{key}: unsupported query filters")
            continue
        found=[edge for edge in grouped.values() if all(query.get(f,edge[f]) == edge[f] for f in fields)]
        results.append({"id":key,"matches":found,"status":"found" if found else "not_found_in_index"})
    conflicts=[{"source":k[0],"predicate":k[1],"target":k[2],"scope":k[3],"polarities":sorted(v)}
               for k,v in polarities.items() if {"asserted","negated"} <= v]
    return {"issues":issues,"nodes":list(usable_nodes.values()),"edges":list(grouped.values()),
            "polarity_conflicts":conflicts,"query_results":results}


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
