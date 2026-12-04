"""Extract atomic, scoped scientific assertions with exact source excerpts, then create separately named assertion, provenance, and publication graphs when RDF is requested."""
from pathlib import Path
import argparse
import hashlib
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


def literal(value):
    return json.dumps(value,ensure_ascii=False)


def triples(subject, pairs):
    return "\n".join(f"  {subject} {predicate} {obj} ." for predicate,obj in pairs)


def graph(uri, body):
    return f"<{uri}> {{\n{body}\n}}\n"


def process(doc):
    issues = []
    sources = evidence(doc,issues)
    assertions = index(doc["assertions"])
    outputs = []
    graphs = ["@prefix np: <http://www.nanopub.org/nschema#> .",
              "@prefix prov: <http://www.w3.org/ns/prov#> .",
              "@prefix dct: <http://purl.org/dc/terms/> .",
              "@prefix ex: <urn:local-nanopub:predicate:> ."]
    for key,row in assertions.items():
        anchored = verify_links(row,sources,issues)
        fields = ("subject","predicate","object","scope","confidence_basis")
        if not all(isinstance(row.get(k),str) and row[k].strip() for k in fields):
            issues.append(f"{key}: incomplete atomic assertion")
            continue
        if not anchored or len(anchored) != len(row["evidence"]):
            continue
        proof = [{"document":span["document"],"locator":span["locator"],"quote":link["quote"]}
                 for link,span in zip(row["evidence"],anchored)]
        metadata={k:row[k] for k in ("creator","date","license") if isinstance(row.get(k),str) and row[k]}
        assertion={k:row[k] for k in fields}
        payload=json.dumps({"assertion":assertion,"evidence":proof,"metadata":metadata},
                           ensure_ascii=False,sort_keys=True,separators=(",",":"))
        uri="urn:local-nanopub:"+hashlib.sha256(payload.encode()).hexdigest()
        if any(x["uri"]==uri for x in outputs):
            issues.append(f"{key}: duplicate assertion and provenance")
            continue
        outputs.append({"id":key,"uri":uri,"assertion":assertion,"provenance":proof,"publication_info":metadata})
        term=f"<{uri}#claim>"
        graphs.append(graph(uri+"#head",triples(f"<{uri}>",[
            ("a","np:Nanopublication"),("np:hasAssertion",f"<{uri}#assertion>"),
            ("np:hasProvenance",f"<{uri}#provenance>"),("np:hasPublicationInfo",f"<{uri}#pubinfo>")])))
        graphs.append(graph(uri+"#assertion",triples(term,[("ex:"+mapping,literal(assertion[k]))
            for k,mapping in [("subject","subject"),("predicate","predicate"),("object","object"),("scope","scope")]])))
        provenance_lines=[]
        for num,source in enumerate(proof,1):
            ref=f"<{uri}#evidence{num}>"
            provenance_lines.append(triples(f"<{uri}#assertion>",[("prov:wasDerivedFrom",ref)]))
            provenance_lines.append(triples(ref,[("ex:"+k,literal(v)) for k,v in source.items()]))
        graphs.append(graph(uri+"#provenance","\n".join(provenance_lines)))
        pub=[("ex:confidenceBasis",literal(assertion["confidence_basis"]))]
        pub.extend(("dct:"+k,literal(v)) for k,v in metadata.items())
        graphs.append(graph(uri+"#pubinfo",triples(f"<{uri}>",pub)))
    if not outputs:
        issues.append("no verifiable atomic assertions")
    return {"issues":issues,"nanopublications":outputs,"trig":"\n".join(graphs)+"\n"}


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
