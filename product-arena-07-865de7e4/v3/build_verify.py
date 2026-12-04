"""Build a LaTeX root in a fresh output directory and record observable results."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import time


ISSUES = {
    "fatal": r"^! |^fatal error\b|^error:",
    "unresolved": r"(?:reference|citation) [^\r\n]+ undefined|there were undefined (?:references|citations)",
    "duplicate_label": r"multiply[- ]defined",
    "missing_glyph": r"missing character:",
    "overflow": r"overfull \\[hv]box",
    "rerun_required": r"label\(s\) may have changed|rerun to get (?:cross-references|citations|outlines) right|please \(re\)run (?:bibtex|biber)",
}
BLOCKING = {"fatal", "unresolved", "duplicate_label", "missing_glyph", "rerun_required"}


def summarize(log):
    return {
        kind: [match.group(0)[:240] for match in re.finditer(
            pattern + r"[^\r\n]*", log, re.IGNORECASE | re.MULTILINE)][:8]
        for kind, pattern in ISSUES.items()
        if re.search(pattern, log, re.IGNORECASE | re.MULTILINE)
    }


def run(command, cwd, timeout):
    try:
        process = subprocess.run(command, cwd=cwd, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 timeout=max(0.1, timeout), check=False)
        return process.returncode, process.stdout.decode("utf-8", "replace")
    except subprocess.TimeoutExpired as error:
        output = error.stdout or b""
        return 124, output.decode("utf-8", "replace") + "\n[build time limit exceeded]\n"
    except OSError as error:
        return 126, f"[cannot execute command: {error}]\n"


def aux_hash(output, stem):
    chunks = []
    for suffix in ("aux", "toc", "out", "lof", "lot"):
        path = output / f"{stem}.{suffix}"
        if path.is_file():
            chunks.append((suffix, hashlib.sha256(path.read_bytes()).hexdigest()))
    return chunks


def build(main, output, engine, timeout):
    report = {"engine": engine, "runs": [], "status": "blocked",
              "compiler_version": None, "pdf": None, "pdf_checked": False,
              "issues": {}, "reason": None}
    start = time.monotonic()
    log_file = output / "build.log"

    def save():
        (output / "build.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        return report

    if not main.is_file() or main.suffix.lower() != ".tex" or shutil.which(engine) is None:
        report["reason"] = "missing TeX root or requested compiler"
        return save()

    _, version = run([engine, "--version"], main.parent, 5)
    report["compiler_version"] = next(iter(version.splitlines()), None)
    source_arg = "./" + main.name
    direct = False
    if engine == "tectonic":
        command = [engine, "--untrusted", "--only-cached", "--keep-logs", "--outdir", str(output), source_arg]
    elif shutil.which("latexmk"):
        switches = {"pdflatex": "-pdf", "xelatex": "-xelatex", "lualatex": "-lualatex"}
        command = ["latexmk", "-norc", switches[engine], "-interaction=nonstopmode",
                   "-halt-on-error", "-file-line-error", "-no-shell-escape", f"-outdir={output}", source_arg]
    else:
        direct = True
        command = [engine, "-interaction=nonstopmode", "-halt-on-error", "-file-line-error",
                   "-no-shell-escape", f"-output-directory={output}", source_arg]

    report["working_directory"] = str(main.parent)
    previous = None
    converged = not direct
    terminal_log = ""
    with log_file.open("w", encoding="utf-8") as log:
        for _ in range(4 if direct else 1):
            remaining = timeout - (time.monotonic() - start)
            if remaining <= 0:
                report["reason"] = "build time limit exceeded"
                break
            code, terminal_log = run(command, main.parent, remaining)
            report["runs"].append({"command": command, "exit_code": code})
            log.write(f"$ {command!r}\n{terminal_log}\n[exit={code}]\n")
            if code:
                report["reason"] = "compiler returned nonzero"
                break
            if not direct:
                break
            current = aux_hash(output, main.stem)
            if previous is not None and current == previous:
                converged = True
                break
            previous = current
    native_log = output / (main.stem + ".log")
    if native_log.is_file():
        report["native_log"] = native_log.name
        build_log_text = native_log.read_text(encoding="utf-8", errors="replace")
    else:
        build_log_text = terminal_log
    report["issues"] = summarize(build_log_text)
    pdf = output / (main.stem + ".pdf")
    if pdf.is_file():
        with pdf.open("rb") as stream:
            has_header = stream.read(5) == b"%PDF-"
        if has_header:
            report["pdf"] = pdf.name
            report["pdf_sha256"] = hashlib.sha256(pdf.read_bytes()).hexdigest()
            if shutil.which("pdfinfo"):
                info_code, info = run(["pdfinfo", str(pdf)], main.parent, 10)
                page_count = re.search(r"^Pages:\s+([1-9]\d*)\s*$", info, re.MULTILINE)
                report["pdf_checked"] = info_code == 0 and page_count is not None
                if report["pdf_checked"]:
                    report["pages"] = int(page_count.group(1))
    if not converged and report["reason"] is None:
        report["reason"] = "auxiliary files did not stabilize within four direct passes"
    blockers = sorted(BLOCKING.intersection(report["issues"]))
    if blockers and report["reason"] is None:
        report["reason"] = "final log issues: " + ", ".join(blockers)
    if not report["pdf_checked"] and report["reason"] is None:
        report["reason"] = "no PDF with verified page count; check pdfinfo availability"
    report["status"] = "success" if report["reason"] is None else ("partial" if report["pdf"] else "blocked")
    return save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--engine", choices=["pdflatex","xelatex","lualatex","tectonic"],
                        default="pdflatex")
    parser.add_argument("--timeout", type=float, default=120)
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    output = args.output.resolve()
    try:
        output.mkdir(parents=True, exist_ok=False)
    except OSError as error:
        parser.error(f"need a fresh output directory: {error}")
    report = build(args.root.resolve(), output, args.engine, args.timeout)
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report["status"] == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
