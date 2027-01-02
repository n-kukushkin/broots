"""Local reader-facing text. The agent translates the template, never the program."""
import json
import re

from . import textio
from .look import WORDS
from .chapters import KINDS


ALIASES = {"first hand memory": "first-hand memory", "photo": "photograph"}
SOURCE_TYPES = ("document", "first-hand memory", "memory", "background", "object", "online tree", "photograph",
                "index", "not stated")


def source_type(kind, words):
    labels = words.get("source_types")
    if labels is None:
        return kind
    # The note in parentheses belongs to the family, even in translated editions.
    base = re.sub(r"\s*\([^()]*\)$", "", kind)
    key = base.casefold()
    key = ALIASES.get(key, key)
    if key not in SOURCE_TYPES:
        return kind
    if key not in labels:
        raise ValueError(f"Add {key!r} to source_types in --labels using --label-template")
    return labels[key] + kind[len(base):]


def template():
    # Beyond three generations use a count instead of English word construction.
    js = dict(WORDS["js"], pause="Pause")
    del js["great"]
    words = dict(WORDS, js=js, kinds=KINDS, source_types={key: key for key in SOURCE_TYPES})
    return {"lang": "en", "dir": "ltr", "words": words}


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Repeated book label")
    return obj


def check(value, sample, key):
    if isinstance(sample, dict):
        if not isinstance(value, dict) or set(value) != set(sample):
            raise ValueError(f"Check keys in {key} against --label-template")
        for name, item in sample.items():
            check(value[name], item, key + "." + name)
    elif isinstance(sample, list):
        if not isinstance(value, list) or len(value) != len(sample):
            raise ValueError(f"Keep all entries in {key}")
        for item, original in zip(value, sample):
            check(item, original, key)
    else:
        # Labels also occur inside quoted attributes and formatted chart captions.
        if not isinstance(value, str) or not value.strip() or re.search(r'[<>"&\x00-\x1f]', value):
            raise ValueError(f"Use plain text in {key}")
        if value.count("{}") != sample.count("{}") or re.search(r"[{}]", value.replace("{}", "")):
            raise ValueError(f"Keep the original empty braces in {key}")


def read(path):
    try:
        data = json.loads(textio.bounded(path, 256 << 10).decode("utf-8-sig"), object_pairs_hook=unique)
    except RecursionError:
        raise ValueError("Invalid book labels") from None
    expected = template()
    # Older editions need the new labels only when those sources are shown.
    if isinstance(data, dict) and isinstance(data.get("words"), dict):
        labels = data["words"].get("source_types")
        for key in ("index", "not stated"):
            if isinstance(labels, dict) and key not in labels:
                del expected["words"]["source_types"][key]
    check(data, expected, "labels")
    if not re.fullmatch(r"[a-zA-Z]{2,8}(?:-[a-zA-Z0-9]{1,8})*", data["lang"]) or data["dir"] not in ("ltr", "rtl"):
        raise ValueError("Check the book language tag and direction")
    words = data["words"]
    # Keep screen reader names in the same language as the visible edition.
    words["js"].update(play=words["play"], sections=words["title"],
                       document=words["source_types"]["document"],
                       picture=words["source_types"]["photograph"])
    words["js"]["great"] = ""
    return data
