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


def plan(folder):
    folder = Path(folder).expanduser().resolve()
    if not folder.is_dir():
        raise ValueError("Choose an existing family folder")
    start.check_place(folder, [start.INSTALLED], allow_git=True)
    path = folder / start.INSTALLED
    if not path.exists():
        return {"state": "unmanaged", "action": "Keep this folder intact. Rehearse in a separate folder."}
    if not path.is_file():
        raise ValueError("Invalid installation manifest")
    old = json.loads(textio.bounded(path, 4 << 20).decode("utf-8"), object_pairs_hook=unique)
    if not isinstance(old, dict) or not isinstance(old.get("version"), str) or not isinstance(old.get("files"), dict):
        raise ValueError("Invalid installation manifest")
    before = old["files"]
    if not before or any(not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value) for value in before.values()):
        raise ValueError("Invalid installation digests")
    candidate = json.loads(start.family_files()[start.INSTALLED])
    after = candidate["files"]
    # Never follow paths supplied by an old manifest. Inspect only known package paths.
    start.check_place(folder, after, allow_git=True)
    changed_here = missing = different_on_disk = 0
    for name in after:
        item = folder / name
        if not item.exists():
            missing += int(name in before)
            different_on_disk += 1
        elif not item.is_file():
            raise ValueError("A program file is not a regular file")
        else:
            actual = hashlib.sha256(textio.bounded(item, 32 << 20)).hexdigest()
            changed_here += int(actual not in (before.get(name), after[name]))
            different_on_disk += int(actual != after[name])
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
            "local_changes": changed_here, "missing": missing,
            "action": "Review local differences first" if changed_here or missing else
                      "No package changes" if state == "same" else "Verify release and rehearse before updating"}
