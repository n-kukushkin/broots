"""Whom one can write to: institutions, their channels, what they ask for, and their forms. Public facts only, each with the official page that says so.

    broots office [COUNTRY or ID] [--json]        what is known, how sure, and what is not
    broots office form ID --file DOWNLOADED       is this still the form we know?

The entries are in offices.json of the modules. "verified" means that somebody opened the official page and it says so for this channel and this kind of request.
After review_by an entry is out of date and has to be opened again. A form is never changed: a new edition is a new line that names the old one.
"""
import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

MODULES = Path(__file__).resolve().parent / "modules"
PARTS = ("institutions", "channels", "procedures", "forms")
CHANNELS = ("email", "post", "portal", "web form", "appointment")
TYPES = ("copy of a known page", "record search", "official certificate", "paid research")
STATES = ("verified", "provisional", "closed")
REQUIRES = ("eligibility", "kinship_proof", "consent", "identification", "attachments", "signature", "translation", "fee", "payment_from_abroad", "response_time")
NEEDS = {"institutions": ("id", "country", "language", "kind", "name", "name_source", "url", "not_known"), "channels": ("id", "institution", "purpose", "type", "address", "languages", "basis", "says", "checked", "review_by", "status"),
         "procedures": ("id", "institution", "channel", "type", "requires", "form", "checked", "review_by", "status"), "forms": ("id", "revision", "institution", "purpose", "language", "page", "file", "observed", "sha256", "supersedes", "status")}
MAY_BE_EMPTY = {"not_known", "languages", "address", "form", "supersedes", "file", "sha256", "channel"}


def load(folder=MODULES):
    """{part: [entries]} of all modules."""
    found = {part: [] for part in PARTS}
    for path in sorted(Path(folder).glob("*/offices.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for part in PARTS:
            found[part] += [{**one, "module": path.parent.name} for one in data.get(part, [])]
    return found


def problems(found, holders=()):
    """What is wrong with the entries, without the internet."""
    wrong, numbers = [], {part: [one.get("id", "?") for one in found[part]] for part in PARTS}

    def day(text):
        try:
            return isinstance(text, str) and date.fromisoformat(text).isoformat() == text
        except ValueError:
            return False
    link = lambda text: isinstance(text, str) and bool(re.match(r"https?://\S+$", text))
    for part in PARTS:
        seen = set()
        for one in found[part]:
            name = f"{part}: {one.get('id', '?')}"
            wrong += [f"{name}: {field} is missing" for field in NEEDS[part] if field not in one or not one[field] and field not in MAY_BE_EMPTY]
            key = (one.get("id"), one.get("revision"))
            wrong += [f"{name}: is there twice"] if key in seen else []
            seen.add(key)
            wrong += [f"{name}: {field} must be a day like 2026-12-29" for field in ("checked", "review_by", "observed") if field in one and not day(one[field])]
            wrong += [f"{name}: {field} must be a web address" for field in ("basis", "page", "file", "url", "name_source") if one.get(field) and not link(one[field])]
            wrong += [f"{name}: the status is one of {', '.join(STATES)}"] if "status" in one and one["status"] not in STATES else []
            wrong += [f"{name}: there is no institution {one['institution']}"] if "institution" in one and one["institution"] not in numbers["institutions"] else []
    for one in found["channels"]:
        wrong += [f"channels: {one['id']}: the type is one of {', '.join(CHANNELS)}"] if one.get("type") not in CHANNELS else []
        wrong += [f"channels: {one['id']}: this is no address of electronic mail"] if one.get("type") == "email" and not re.fullmatch(r"[^@\s]+@[^@\s]+\.\w+", one.get("address", "")) else []
    owner = {(part, one.get("id")): one.get("institution") for part in ("channels", "forms") for one in found[part]}
    for one in found["procedures"]:
        name = f"procedures: {one['id']}"
        wrong += [f"{name}: the type is one of {', '.join(TYPES)}"] if one.get("type") not in TYPES else []
        wrong += [f"{name}: there is no channel {ref}" for ref in one.get("channel", []) if ref not in numbers["channels"]]
        wrong += [f"{name}: there is no form {one['form']}"] if one.get("form") and one["form"] not in numbers["forms"] else []
        wrong += [f"{name}: {ref} belongs to another institution" for part, refs in (("channels", one.get("channel", [])), ("forms", [one.get("form")])) for ref in refs if owner.get((part, ref), one["institution"]) != one["institution"]]
        for field in REQUIRES:
            told = one.get("requires", {}).get(field) or {}
            wrong += [f"{name}: {field} needs a value, \"unknown\" if nobody knows"] if not told.get("value") else [f"{name}: {field} needs the page that says so"] if told["value"] != "unknown" and not link(told.get("basis")) else []
    for one in found["forms"]:
        wrong += [f"forms: {one['id']} {one['revision']}: sha256 must be 64 signs"] if one.get("sha256") and not re.fullmatch(r"[0-9a-f]{64}", one["sha256"]) else []
        wrong += [f"forms: {one['id']} {one['revision']}: there is no earlier edition {one['supersedes']}"] if one.get("supersedes") and (one["id"], one["supersedes"]) not in {(old["id"], old["revision"]) for old in found["forms"]} else []
    for number in dict.fromkeys(numbers["forms"]):
        same = [one for one in found["forms"] if one.get("id") == number]
        last = [one for one in same if one.get("revision") not in {other.get("supersedes") for other in same}]
        wrong += [f"forms: {number}: {len(last)} editions are not replaced by another one, it must be exactly one"] if len(last) != 1 else []
        line, now = set(), last[0]["revision"] if len(last) == 1 else ""  # from the newest back to the first: every edition once
        earlier = {one.get("revision"): one.get("supersedes") for one in same}
        while now and now not in line:
            line.add(now)
            now = earlier.get(now)
        wrong += [f"forms: {number}: these editions replace each other in a circle: {', '.join(sorted(set(earlier) - line))}"] if len(last) == 1 and set(earlier) - line else []
    return wrong + [f"holders: {row['id']}: there is no institution {ref}" for row in holders for ref in row.get("institutions", []) if ref not in numbers["institutions"]]


def stale(one, today=None):
    return one["review_by"] < (today or date.today()).isoformat()


def sure(one, today=None):
    return one["status"] == "verified" and not stale(one, today)


def institution(number, found=None):
    """One institution with everything that belongs to it."""
    found = load() if found is None else found
    one = next((one for one in found["institutions"] if one["id"] == number), None)
    if not one:
        raise ValueError(f"{number}: the directory has no such institution. Open its official page yourself and give --office, --page and the address it names")
    return {**one, **{part: [entry for entry in found[part] if entry["institution"] == number] for part in PARTS[1:]}}


def newest(forms, number):
    """The edition of a form that no other one replaces."""
    all_of_it = [one for one in forms if one["id"] == number]
    replaced = {one["supersedes"] for one in all_of_it}
    left = [one for one in all_of_it if one["revision"] not in replaced]
    return max(left, key=lambda one: one["observed"]) if left else None


def compare_form(number, data, found=None, today=None):
    """Is the file from the official page the edition we know? A new one is proposed as a new line; the old one stays."""
    known = newest((load() if found is None else found)["forms"], number)
    if not known:
        raise ValueError(f"{number}: the directory has no such form")
    mark, day = hashlib.sha256(data).hexdigest(), (today or date.today()).isoformat()
    if not known["sha256"]:
        return {"same": None, "known": known, "says": "nobody has kept a digest of the known edition, so they cannot be compared"}
    if mark == known["sha256"]:
        return {"same": True, "known": known, "says": f"the same file as {known['revision']}"}
    taken = {one["revision"] for one in (load() if found is None else found)["forms"] if one["id"] == number}
    name = next(name for name in (f"observed-{day}", *(f"observed-{day}-{at}" for at in range(2, len(taken) + 3))) if name not in taken)
    fresh = {key: value for key, value in known.items() if key != "module"}
    fresh.update(revision=name, observed=day, sha256=mark, supersedes=known["revision"], official_version="", effective_from="", status="provisional", fields={})
    return {"same": False, "known": known, "new": fresh, "says": f"another file than {known['revision']}. Read it as a whole: which fields are new, which are gone. An old draft must not be sent on the old form. A changed file may also be the same form saved again"}


def survey(found, wanted="", today=None):
    """Four lists: verified, provisional, out of date, and what nobody covers."""
    plain = wanted.casefold()
    chosen = {one["id"]: one for one in found["institutions"] if not plain or plain in (one["id"].casefold(), one["country"].casefold())}
    out = {"institutions": list(chosen.values()), "verified": [], "provisional": [], "out_of_date": [], "closed": [], "not_covered": [{"id": one["id"], "says": one["not_known"]} for one in chosen.values() if one["not_known"]]}
    for part in PARTS[1:]:
        for one in found[part]:
            if one["institution"] in chosen:
                out["closed" if one["status"] == "closed" else "out_of_date" if part != "forms" and stale(one, today) else one["status"]].append({"part": part, **one})
    return out


def shown(data):
    if not data["institutions"]:
        return "The directory has nothing under this name. That says nothing about the archives there: open the official page of the institution yourself, and see any-country.md."
    out = [f"{one['name']} ({one['id']}), {one['country']}. Letters in: {one['language']}. {one['url']}" for one in data["institutions"]]
    for key, title in (("verified", "VERIFIED on an official page"), ("provisional", "NOT CERTAIN: open the page again before you use it"), ("out_of_date", "OUT OF DATE: open the page again before you use it"), ("closed", "CLOSED")):
        out += ["", title] if data[key] else []
        for one in data[key]:
            what = f"{one['type']}: {one['address']}" if one["part"] == "channels" else f"{one['type']}; costs: {one['requires']['fee']['value']}" if one["part"] == "procedures" else f"form, {one['purpose']}, {one['revision']}: {one['file'] or one['page']}"
            out.append(f"- {one['institution']}: {what} (seen {one.get('checked') or one.get('observed')})")
    return "\n".join(out + (["", "NOT KNOWN"] if data["not_covered"] else []) + [f"- {one['id']}: {one['says']}" for one in data["not_covered"]])


def main(argv=None):
    parser = argparse.ArgumentParser(prog="broots office", description="Whom one can write to, and how sure that is.")
    parser.add_argument("what", nargs="?", default="", help="a country or the id of an institution; or: form")
    parser.add_argument("id", nargs="?", default="", help="after \"form\": the id of the form")
    parser.add_argument("--file", help="the form as downloaded from the official page today")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.what == "form":
            if not args.file:
                raise ValueError("give --file, the form as downloaded from the official page")
            data = compare_form(args.id, Path(args.file).read_bytes())
            print(json.dumps(data, ensure_ascii=False, indent=2) if args.json else data["says"] + ("\n" + json.dumps(data["new"], ensure_ascii=False, indent=1) if "new" in data else ""))
        else:
            data = survey(load(), args.what)
            print(json.dumps(data, ensure_ascii=False, indent=2) if args.json else shown(data))
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
