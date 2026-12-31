"""Compare a candidate release with an installation without reading family records."""
import hashlib
import json
from pathlib import Path
import re

from . import start, textio


def fingerprint(files):
    return hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def unique(items):
    result = dict(items)
    if len(items) != len(result):
        raise ValueError("Repeated key in the installation manifest")
    return result


def read_manifest(path):
    if not path.is_file():
        raise ValueError("Invalid installation manifest")
    old = json.loads(textio.bounded(path, 4 << 20).decode("utf-8"), object_pairs_hook=unique)
    if not isinstance(old, dict) or not isinstance(old.get("version"), str) or not isinstance(old.get("files"), dict):
        raise ValueError("Invalid installation manifest")
    before = old["files"]
    if not before or any(not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value) for value in before.values()):
        raise ValueError("Invalid installation digests")
    return old


def inspect_files(folder, before, after):
    """Check only the destinations a candidate could write, including pending copies."""
    start.check_place(folder, after, allow_git=True)
    changed, pending = [], []
    writes = {}
    missing = different = 0
    for name, incoming in after.items():
        item = folder / name
        if not item.exists():
            writes[name] = item
            missing += int(name in before)
            different += 1
            continue
        if not item.is_file():
            raise ValueError("A program file is not a regular file")
        actual = hashlib.sha256(textio.bounded(item, 32 << 20)).hexdigest()
        if actual == incoming:
            continue
        different += 1
        if actual == before.get(name):
            writes[name] = item
            continue
        changed.append(name)
        if name.startswith(start.OWN + "program/") and not name.endswith(".md"):
            continue
        copy = start.OWN + "new/" + name
        start.check_place(folder, [copy], allow_git=True)
        draft = folder / copy
        if draft.exists():
            if not draft.is_file():
                pending.append(name)
                continue
            saved = hashlib.sha256(textio.bounded(draft, 32 << 20)).hexdigest()
            if saved == incoming:
                continue
            if saved != before.get(name):
                pending.append(name)
                continue
        writes[name] = draft
    return changed, pending, missing, different, writes


def plan(folder):
    folder = Path(folder).expanduser().resolve()
    if not folder.is_dir():
        raise ValueError("Choose an existing family folder")
    start.check_place(folder, [start.INSTALLED], allow_git=True)
    path = folder / start.INSTALLED
    if not path.exists():
        return {"state": "unmanaged", "action": "Keep this folder intact. Rehearse in a separate folder."}
    old = read_manifest(path)
    before = old["files"]
    candidate = json.loads(start.family_files()[start.INSTALLED])
    after = candidate["files"]
    changed, pending, missing, different_on_disk, _ = inspect_files(folder, before, after)
    left, right = before.keys(), after.keys()
    state = "same" if before == after and old["version"] == candidate["version"] else "different"
    if old["version"] == candidate["version"] and state == "different":
        state = "same-version-different-build"
    # Manifests describe intended installations. A kept guide or a partial
    # write can leave different bytes under exactly the same version.
    matches = different_on_disk == 0
    return {"candidate_files_match": matches, "candidate_files_different": different_on_disk,
            "state": state, "installed": old["version"], "candidate": candidate["version"],
            "installed_manifest": fingerprint(before), "candidate_manifest": fingerprint(after),
            "added": len(right - left), "removed": len(left - right),
            "changed": sum(before[k] != after[k] for k in left & right),
            "local_changes": len(changed), "pending_conflicts": len(pending), "missing": missing,
            "action": "Save edited copies from .broots/new first" if pending else
                      "Review local differences first" if changed or missing else
                      "No package changes" if state == "same" else "Verify release and rehearse before updating"}
