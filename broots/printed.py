"""One local page. Keep the machine reading separate from a verified transcription."""
import csv
import io
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

SWIFT = """
import Foundation
import Vision

let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
let args = CommandLine.arguments
let output: Any
if args.count == 1 {
    let codes = try VNRecognizeTextRequest.supportedRecognitionLanguages(for: .accurate, revision: request.revision)
    output = ["revision": request.revision, "languages": codes] as [String: Any]
} else {
    request.recognitionLanguages = Array(args.dropFirst(2))
    let handler = VNImageRequestHandler(url: URL(fileURLWithPath: args[1]), options: [:])
    try handler.perform([request])
    var lines = [[String: Any]]()
    for observation in request.results ?? [] {
        guard let candidate = observation.topCandidates(1).first else { continue }
        let b = observation.boundingBox
        lines.append(["text": candidate.string, "confidence": candidate.confidence,
                      "box": [b.minX, 1 - b.maxY, b.width, b.height]])
    }
    output = lines
}
FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject: output))
"""


def _run(args):
    result = subprocess.run(args, capture_output=True, timeout=120)
    if result.returncode:
        raise ValueError(result.stderr.decode("utf-8", "replace")[:500] or "Local reader failed")
    return result.stdout.decode("utf-8")


def _vision(*args):
    with tempfile.TemporaryDirectory() as folder:
        program = Path(folder) / "read.swift"
        program.write_text(SWIFT, encoding="utf-8")
        return json.loads(_run(["swift", str(program), *args]))


def engines():
    """List usable readers with their own language codes and setup hints. Install nothing."""
    found, hints = {}, []
    if sys.platform == "darwin":
        try:
            if not shutil.which("swift") or not _run(["xcode-select", "-p"]).strip():
                raise ValueError("Swift tools missing")
            info = _vision()
            found["vision"] = dict(version=f"macOS {platform.mac_ver()[0]}, revision {info['revision']}",
                                   languages=info["languages"])
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            hints.append(f"Check Apple command line tools for Vision: {error}")
    if shutil.which("tesseract"):
        try:
            version = _run(["tesseract", "--version"]).splitlines()[0]
            codes = _run(["tesseract", "--list-langs"]).splitlines()[1:]
            codes = [code for code in codes if code not in ("osd", "equ")]
            if codes:
                found["tesseract"] = dict(version=version, languages=codes)
        except (OSError, ValueError, IndexError, subprocess.TimeoutExpired) as error:
            hints.append(f"Tesseract unavailable: {error}")
    if "tesseract" not in found:
        hints.append("Install Tesseract with the language data for the page to use it here.")
    return dict(available=found, hints=hints)


def _tsv(text):
    """Keep Tesseract's block, paragraph and line order, including multiple columns."""
    lines = {}
    counts = {}
    width = height = None
    rows = csv.DictReader(io.StringIO(text), delimiter="\t", quoting=csv.QUOTE_NONE)
    required = "level page_num block_num par_num line_num word_num left top width height conf text".split()
    if not set(required).issubset(rows.fieldnames or []):
        raise ValueError("Missing Tesseract columns")
    for row in rows:
        if None in row or None in row.values() or row["level"] not in ("1", "2", "3", "4", "5"):
            raise ValueError("Malformed Tesseract row")
        if row["page_num"] != "1":
            raise ValueError("Give one page at a time")
        x, y, w, h = (int(row[key]) for key in ("left", "top", "width", "height"))
        if row["level"] == "1":
            if width is not None or w <= 0 or h <= 0:
                raise ValueError("Expected one page with positive dimensions")
            width, height = w, h
        elif width is None:
            raise ValueError("Missing Tesseract page before content")
        if row["level"] == "4":
            key = tuple(row[k] for k in ("block_num", "par_num", "line_num"))
            if key in lines:
                raise ValueError("Repeated Tesseract line")
            counts[key] = 0
            lines[key] = dict(text=[], word_confidence=[], box=[x / width, y / height, w / width, h / height], confidence=None)
        if row["level"] == "5":
            key = tuple(row[k] for k in ("block_num", "par_num", "line_num"))
            if key not in lines:
                raise ValueError("Tesseract word without a line")
            if int(row["word_num"]) != counts[key] + 1:
                raise ValueError("Missing or repeated Tesseract word")
            counts[key] += 1
            # Tesseract can encode a table rule as a space with a word number.
            if not row["text"].strip():
                continue
            lines[key]["text"].append(row["text"])
            lines[key]["word_confidence"].append(float(row["conf"]) / 100)
    if width is None:
        raise ValueError("Missing Tesseract page")
    if 0 in counts.values():
        raise ValueError("Tesseract line without words")
    return [dict(line, text=" ".join(line["text"])) for line in lines.values() if line["text"]]


def read(picture, languages, engine=None):
    """Return untrusted machine text. Boxes are [left, top, width, height] as fractions.

    Reject detectable gaps in Tesseract word numbering and lines without words.
    A complete-looking result can still omit content. Check it against the image.
    Keep engine reading order. Confidence is Vision's 0..1 line score or None
    (Tesseract TSV provides word scores only). Use codes listed by engines().
    """
    picture = str(Path(picture).resolve(strict=True))
    codes = [languages] if isinstance(languages, str) else list(languages)
    info = engines()
    readers = info["available"]
    if not readers:
        raise ValueError(" ".join(info["hints"]))
    for name, details in readers.items():
        if engine and name != engine:
            continue
        if codes and all(code in details["languages"] for code in codes):
            break
    else:
        options = "; ".join(key + ": " + ", ".join(value["languages"]) for key, value in readers.items())
        raise ValueError("Choose a supported reader and languages: " + options)
    if name == "vision":
        lines = _vision(picture, *codes)
    else:
        lines = _tsv(_run(["tesseract", picture, "stdout", "-l", "+".join(codes), "-c", "tessedit_create_tsv=1"]))
    return dict(machine_reading=True, engine=name, version=details["version"], languages=codes, lines=lines)
