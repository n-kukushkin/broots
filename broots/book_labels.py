"""Local reader-facing text. The agent translates the template, never the program."""
import json
import re

from . import textio
from .look import WORDS
from .chapters import KINDS


SOURCE_TYPES = ("document", "first-hand memory", "memory", "background", "object", "online tree", "photograph")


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
    check(data, template(), "labels")
    if not re.fullmatch(r"[a-zA-Z]{2,8}(?:-[a-zA-Z0-9]{1,8})*", data["lang"]) or data["dir"] not in ("ltr", "rtl"):
        raise ValueError("Check the book language tag and direction")
    words = data["words"]
    words["js"]["play"] = words["play"]
    words["js"]["great"] = ""
    return data
