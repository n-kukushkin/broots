"""Rehearse a case conversion in a new private directory. Never switch a working case."""
import argparse
import csv
import json
from pathlib import Path

from . import csv_adapter, notebook, textio
from .start import check_place


def convert(source, destination, restore=False):
    source, destination = Path(source).resolve(), Path(destination).absolute()
    if source == destination.resolve() or source in destination.resolve().parents:
        raise ValueError("Choose a separate destination outside the case")
    check_place(destination.resolve(), [], allow_git=False)
    if restore:
        book = notebook.loads(textio.bounded(source, 256 << 20).decode("utf-8"))
        files = csv_adapter.encode(book)
    else:
        tables = {}
        for path in source.iterdir():
            if path.suffix.lower() != ".csv":
                continue
            if path.name not in csv_adapter.LAYOUT or path.is_symlink() or not path.is_file():
                raise ValueError("Unexpected CSV or link. Choose a case containing only known tables")
            tables[path.name] = textio.bounded(path, 64 << 20).decode("utf-8-sig")
        book = csv_adapter.decode(tables)
        csv_adapter.encode(book)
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
    args = parser.parse_args()
    try:
        count = convert(args.source, args.destination, args.restore)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    print(f"{count} records. Tables only. Keep the original case, documents and stories.")


if __name__ == "__main__":
    main()
