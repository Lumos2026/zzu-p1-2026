"""Index original PDF text geometry and check evidence locators."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET


def parse_pages(spec):
    result = set()
    for token in spec.split(","):
        match = re.fullmatch(r"([1-9]\d*)(?:-([1-9]\d*))?", token.strip())
        if not match:
            raise ValueError(f"invalid page selection: {token!r}")
        first = int(match[1])
        last = int(match[2] or first)
        if last < first or last - first > 399:
            raise ValueError("a page range must be ascending and contain at most 400 pages")
        result.update(range(first, last + 1))
    if len(result) > 400:
        raise ValueError("select at most 400 pages per run")
    return sorted(result)


def lines_from_words(words, page_num, gap=20, line_tolerance=3):
    groups = []
    current = []
    top = None
    for word in sorted(words, key=lambda item: (item[1], item[0])):
        if not current or abs(word[1] - top) <= line_tolerance:
            current.append(word)
        else:
            groups.append(current)
            current = [word]
        if len(current) == 1:
            top = word[1]
    if current:
        groups.append(current)

    fragments = []
    for group in groups:
        fragment = []
        for word in sorted(group, key=lambda item: item[0]):
            if fragment and word[0] - fragment[-1][2] > gap:
                fragments.append(fragment)
                fragment = []
            fragment.append(word)
        if fragment:
            fragments.append(fragment)

    return [
        {"id": f"p{page_num}.l{i}",
         "bbox": [round(c, 2) for c in (min(w[0] for w in row), min(w[1] for w in row),
                                       max(w[2] for w in row), max(w[3] for w in row))],
         "text": " ".join(w[4] for w in row)}
        for i, row in enumerate(fragments, 1)
    ]


def poppler_bounds(pdf, selected):
    # Group consecutive pages to avoid repeatedly reading one document.
    ranges = []
    for page in selected:
        if ranges and page == ranges[-1][-1] + 1:
            ranges[-1].append(page)
        else:
            ranges.append([page])
    result = {}
    for span in ranges:
        process = subprocess.run(
            ["pdftotext", "-f", str(span[0]), "-l", str(span[-1]),
             "-enc", "UTF-8", "-bbox-layout", str(pdf), "-"],
            capture_output=True, check=False, timeout=90,
        )
        if process.returncode:
            raise ValueError(process.stderr.decode("utf-8", "replace")[:400])
        root = ET.fromstring(process.stdout)
        pages = root.findall(".//{*}page")
        if len(pages) != len(span):
            raise ValueError(f"cannot verify physical page range {span[0]}-{span[-1]}")
        for n, page in zip(span, pages):
            words = [tuple(float(word.get(key)) for key in ("xMin","yMin","xMax","yMax"))
                     + (word.text,) for word in page.findall(".//{*}word") if word.text]
            result[n] = (float(page.get("width")), float(page.get("height")), words)
    return result


def plumber_bounds(pdf, selected):
    try:
        import pdfplumber
    except ImportError as error:
        raise ValueError("need pdftotext or pdfplumber for text geometry") from error
    result = {}
    with pdfplumber.open(pdf) as document:
        for n in selected:
            if n > len(document.pages):
                raise ValueError(f"physical page {n} is outside the PDF")
            page = document.pages[n - 1]
            words = [(w["x0"], w["top"], w["x1"], w["bottom"], w["text"])
                     for w in page.extract_words() if w["text"]]
            result[n] = (page.width, page.height, words)
    return result


def index(pdf, page_spec):
    selected = parse_pages(page_spec)
    via_poppler = bool(shutil.which("pdftotext"))
    result = poppler_bounds(pdf, selected) if via_poppler else plumber_bounds(pdf, selected)
    pages = []
    for number, (width, height, words) in result.items():
        fragments = lines_from_words(words, number)
        pages.append({"page": number, "width": width, "height": height,
                      "status": "text_indexed" if fragments else "no_text_layer_content",
                      "lines": fragments})
    return {"source": pdf.name, "method": "pdftotext" if via_poppler else "pdfplumber",
            "coordinate_frame": "PDF points from upper-left; geometry index, not reading order",
            "pages": pages}


def normalize(text):
    return " ".join(text.split())


def check(index_value, observations):
    pages = {page["page"]: {line["id"]: line["text"] for line in page["lines"]}
             for page in index_value["pages"]}
    problems = []
    evidence = observations["evidence"]
    if not evidence:
        return [{"item": None, "problem": "no evidence records supplied"}]
    for number, item in enumerate(evidence, 1):
        page = item.get("page")
        ids = item.get("line_ids") or []
        quote = normalize(item.get("quote") or "")
        if type(page) is not int or page not in pages or not ids or any(i not in pages[page] for i in ids):
            problems.append({"item": number, "problem": "line locator not present on selected page"})
            continue
        actual = normalize(" ".join(pages[page][i] for i in ids))
        if not quote or quote not in actual:
            problems.append({"item": number, "problem": "quote does not match indexed source text"})
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    index_parser = sub.add_parser("index")
    index_parser.add_argument("pdf", type=Path)
    index_parser.add_argument("output", type=Path)
    index_parser.add_argument("--pages", required=True)
    check_parser = sub.add_parser("check")
    check_parser.add_argument("index", type=Path)
    check_parser.add_argument("evidence", type=Path)
    options = parser.parse_args()
    try:
        if options.action == "index":
            payload = index(options.pdf.resolve(), options.pages)
            options.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(json.dumps({"indexed_pages": len(payload["pages"]), "method": payload["method"]}))
            return 0
        problems = check(json.loads(options.index.read_text(encoding="utf-8")),
                         json.loads(options.evidence.read_text(encoding="utf-8")))
        print(json.dumps({"status": "review" if problems else "pass", "problems": problems}))
        return 1 if problems else 0
    except (OSError, TypeError, ValueError, AttributeError, KeyError, ET.ParseError, subprocess.TimeoutExpired) as error:
        print(json.dumps({"status": "invalid_input", "detail": str(error)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
