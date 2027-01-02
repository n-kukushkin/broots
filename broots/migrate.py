"""Rehearse a case conversion in a new private directory. Never switch a working case."""
import argparse
import csv
import json
from pathlib import Path

from . import csv_adapter, notebook, textio
from .start import check_place


def read_notebook(path):
    return notebook.loads(textio.bounded(Path(path), 256 << 20).decode("utf-8"))


def carry_forward(book, previous):
    """Keep native research intact. Only append new table records with unambiguous IDs."""
    old = read_notebook(previous)
    if old["adapters"] != book["adapters"]:
        raise ValueError("Table layout or unresolved citations changed. Review both versions separately")
    table_kinds = {kind for kind, _ in csv_adapter.LAYOUT.values()}
    current = {(r["kind"], r["id"]): r for r in book["records"]}
    for record in old["records"]:
        if record["kind"] in table_kinds:
            if current.pop((record["kind"], record["id"]), None) != record:
                raise ValueError("An earlier table record changed or disappeared. Review both versions separately")
    old["records"].extend(current.values())
    # Preserve the order of prior decisions, including cycles and repeated edges.
    known = {tuple(map(tuple, edge)) for edge in old["dependencies"]}
    for edge in book["dependencies"]:
        source, target = map(tuple, edge)
        if (source, target) in known:
            continue
        if target not in current:
            raise ValueError("An earlier citation has a missing dependency. Review both versions separately")
        old["dependencies"].append(edge)
    return notebook.validate(old)


def convert(source, destination, restore=False, previous=None):
    source, destination = Path(source).resolve(), Path(destination).absolute()
    if source == destination.resolve() or source in destination.resolve().parents:
        raise ValueError("Choose a separate destination outside the case")
    check_place(destination.resolve(), [], allow_git=False)
    if restore:
        if previous is not None:
            raise ValueError("Choose either a repeat import or a restore")
        book = read_notebook(source)
        files = csv_adapter.encode(book)
    else:
        if (source / "notebook.json").exists():
            raise ValueError("Keep the notebook outside the table directory and pass it with --previous")
        tables = {}
        for path in source.iterdir():
            if path.suffix.lower() != ".csv":
                continue
            if path.name not in csv_adapter.LAYOUT or path.is_symlink() or not path.is_file():
                raise ValueError("Unexpected CSV or link. Choose a case containing only known tables")
            tables[path.name] = textio.bounded(path, 64 << 20).decode("utf-8-sig")
        book = csv_adapter.decode(tables)
        csv_adapter.encode(book)
        if previous is not None:
            book = carry_forward(book, previous)
        data = json.dumps(book, ensure_ascii=False, indent=2) + "\n"
        if len(data.encode("utf-8")) > 256 << 20 or notebook.loads(data) != book:
            raise ValueError("Cannot verify notebook within the size limit")
        files = {"notebook.json": data}
    destination.mkdir(mode=0o700)
    for name, text in files.items():
        with (destination / name).open("x", encoding="utf-8", newline="") as out:
            out.write(text)
    return len(book["records"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("destination")
    parser.add_argument("--restore", action="store_true", help="export notebook.json back to tables")
    parser.add_argument("--previous", type=Path, help="retain research from an earlier notebook when importing additional rows")
    args = parser.parse_args()
    try:
        count = convert(args.source, args.destination, args.restore, args.previous)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    print(f"{count} records. Keep the original case, documents and stories.")


if __name__ == "__main__":
    main()
