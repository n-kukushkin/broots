"""How fast is the index, compared with reading the files each time? python3 -B ci/bench.py 1000 10000 [--case FOLDER]

The people are invented by a random generator that always starts the same way. A folder of your own is only read through a temporary copy."""
import argparse
import random
import shutil
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from broots import store, together, tree  # noqa: E402
from broots.names import name_words  # noqa: E402
from broots.research import open_case  # noqa: E402

GIVEN = "Ada Leon Rosa Pietro Elvira Ramon Josefa Luis Assunta Marta Ivo Clara Otto Nina Hugo Vera Emil Lida Anton Greta".split()
PARTS = "ash bel cor dal el fen gar hol iv jan kel lor mar nor os per quin ros sal tor ul ver wes yar zel".split()


def invent(count, path):
    """A family of so many people in about eight generations, each with a birth, half of them with a death, one source for ten people."""
    dice, families = random.Random(7), []
    names = [a + b + c for a in PARTS for b in PARTS for c in ("ton", "ini", "ov", "er")]
    people = [{"name": dice.choice(GIVEN), "last": dice.choice(names).title(), "sex": "MF"[at % 2], "born": 1700 + 30 * (at * 8 // count) + dice.randrange(25)} for at in range(count)]
    step = count // 8
    for start in range(0, step * 7, 2):
        kids = [at for at in (start + step, start + step + 1) if at < count]
        families.append((start, start + 1, kids))
        people[start]["own"] = people[start + 1]["own"] = len(families)
        for kid in kids:
            people[kid]["last"], people[kid]["parents"] = people[start]["last"], len(families)
    with open(path, "w", encoding="utf-8") as out:
        out.write("0 HEAD\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n")
        for at, one in enumerate(people):
            out.write(f"0 @I{at}@ INDI\n1 NAME {one['name']} /{one['last']}/\n1 SEX {one['sex']}\n1 BIRT\n2 DATE {dice.randrange(1, 28)} MAR {one['born']}\n2 PLAC Village {at % 500}, Invented Land\n2 SOUR @S{at // 10}@\n3 PAGE sheet {at}\n")
            if at % 2:
                out.write(f"1 DEAT\n2 DATE {one['born'] + 60}\n1 OCCU cooper\n")
            if "parents" in one:
                out.write(f"1 FAMC @F{one['parents']}@\n")
            if "own" in one:
                out.write(f"1 FAMS @F{one['own']}@\n")
        for number, (a, b, kids) in enumerate(families, 1):
            out.write(f"0 @F{number}@ FAM\n1 HUSB @I{a}@\n1 WIFE @I{b}@\n" + "".join(f"1 CHIL @I{kid}@\n" for kid in kids))
        out.write("".join(f"0 @S{at}@ SOUR\n1 TITL Parish book {at} of Village {at % 500}\n" for at in range(count // 10 + 1)) + "0 TRLR\n")


def timed(todo, times=1):
    start = time.perf_counter()
    for _ in range(times):
        answer = todo()
    return (time.perf_counter() - start) / times, answer


def measure(folder, label, texts=()):
    size = sum(path.stat().st_size for paths in together.files(folder).values() for path in paths)
    print(f"\n{label}: the tables are {size / 1e6:.1f} MB", flush=True)
    load, case = timed(lambda: open_case(folder))
    print(f"  read all files, as every command does now    {load * 1000:10.1f} ms", flush=True)
    one = store.Store(folder, texts)
    build, _ = timed(one.refresh)
    one.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    print(f"  build the index, once                        {build * 1000:10.1f} ms, {one.path.stat().st_size / 1e6:.1f} MB; {one.status()['people']} people, {one.status()['texts']} texts", flush=True)
    child = max(case.people, key=lambda number: len(one.ancestors(number, 3)) if number in deep else 0) if (deep := set(list(case.people)[-40:])) else ""
    name = case.people[child].name
    word = name_words(name)[-1]

    def above():
        found, now = set(), {child}
        while now:
            now = {link[1] for link in case.links if link[0] == "parent-of" and link[2] in now} - found
            found |= now
        return len(found)
    slow = {"people by name": lambda: len([1 for person in case.people.values() if any(one.startswith(word) for name in (person.name, *person.also) for one in name_words(name))]), "everybody above one person": above}
    fast = {"has anything changed?": one.stale, "people by name": lambda: len(one.find(word, 10 ** 6)), "one card with all that hangs on it": lambda: one.person(child), "everybody above one person": lambda: len({row["person"] for row in one.ancestors(child)}),
            "all words, 20 best": lambda: one.search(word), "a count over all events in SQL": lambda: one.sql("SELECT kind, count(*) AS n FROM event GROUP BY kind")}
    for question, todo in fast.items():
        quick, answer = timed(todo, 20)
        line = f"  {question:<45}{quick * 1000:10.2f} ms"
        if question in slow:
            long, wanted = timed(slow[question])
            assert wanted == answer, (question, wanted, answer)
            line += f"   (in memory, after reading the files: {long * 1000:.1f} ms; the same answer, {answer})"
        print(line, flush=True)
    one.close()
    again, one = timed(lambda: opened(folder))
    one.close()
    print(f"  a new program: open, compare, one question   {again * 1000:10.1f} ms", flush=True)


def opened(folder):
    one = store.Store(folder)
    one.refresh()
    one.find("ada")
    return one


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("people", nargs="*", type=int)
    parser.add_argument("--case", action="append", default=[], help="a folder with family.md, a tree or registers, or a GEDCOM file")
    parser.add_argument("--texts", action="append", default=[])
    parser.add_argument("--memory", action="store_true", help="also measure memory; everything is slower then")
    args = parser.parse_args()
    if args.memory:
        tracemalloc.start()
    for one in (*args.people, *map(Path, args.case)):
        with tempfile.TemporaryDirectory() as place:
            folder = Path(place) / "family"
            if isinstance(one, int) or one.is_file():
                folder.mkdir()
                source = folder / "in.ged" if isinstance(one, int) else one
                if isinstance(one, int):
                    invent(one, source)
                spent, _ = timed(lambda: tree.main(["--tree", str(folder / "tree"), "import", str(source)]))
                print(f"import of the GEDCOM file: {spent:.1f} s", flush=True)
            else:
                shutil.copytree(one, folder)
            measure(folder, f"{one} invented people" if isinstance(one, int) else "your folder", args.texts)
        if args.memory:
            print(f"  most memory of Python objects: {tracemalloc.get_traced_memory()[1] / 1e6:.0f} MB")
            tracemalloc.reset_peak()


if __name__ == "__main__":
    main()
