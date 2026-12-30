"""broots: programs that keep a family history investigation in order.

usage: broots COMMAND ...

  about             say whether broots is connected, which version, and what works here
  start FOLDER      make a private folder for your family, with instructions for an AI agent
  update FOLDER     bring a family folder to this version, keeping your files
  check             check family.md and find corrected mistakes that a text still repeats
  inventory FOLDER  describe an existing archive, changing nothing
  revisit           find old notes that mention a new name, or repeat a value that proved wrong
  case FOLDER       make tables for a larger case, empty or filled from family.md
  book              build one HTML family book from family.md or from the tables
  tree              a family tree in open tables: GEDCOM in and out, two versions compared, every change can be undone
  request           ask an archive: ideas, a draft in its language, consents, what was sent and answered. Sends nothing
  office            whom one can write to, how sure that is, and whether a form has changed
  brief             where the research stands, on one page: to go on without reading everything again
  backup            copy everything written about the family into one file, check it, bring it back into a new folder
  store             ask the whole folder at once (SQLite, made from the files): people, sources, all words, SQL; earlier versions
  sources           find the guides, programs and catalogues that fit one question, in any installed module
  where PLACE       who recorded an event in this place and time, and where the record is now
  module            add, check or list modules of knowledge about countries and eras
  kin               show who is who to one person, and who is not connected to anybody
  gedcomx           read one saved GEDCOM X record into proposals, comparing names with the case
  consistency       find dates, places and links that cannot all be true, with the reason for every remark
  coverage          say what was really checked, which empty searches cannot be relied on, and what is left
  next              what to do next, and why that before anything else
  impact            show which ancestors depend on each parent link
  feedback          show and send what a person wants to say about broots, without the family and only after a yes
  privacy           look for private data in files and git history before publishing
  tasks             list open tasks of the project for those who want to help
  upstream          pin, check and update the outside projects broots can use

"broots COMMAND --help" explains one command. Most people need only "start": the agent runs the rest.
"""
import sys

from . import about, backup, book, brief, consistency, coverage, family, feedback, gedcomx, impact, inquiry, inventory, kin, knowledge, nextstep, offices, privacy, revisit, routing, start, store, tasks, textio, tree, upstream

COMMANDS = {"about": about.main, "backup": backup.main, "start": start.main, "update": start.update, "check": family.main, "case": start.case, "inventory": inventory.main, "book": book.main,
            "impact": impact.main, "consistency": consistency.main, "coverage": coverage.main, "kin": kin.main, "next": nextstep.main, "upstream": upstream.main, "privacy": privacy.main,
            "revisit": revisit.main, "gedcomx": gedcomx.main, "tasks": tasks.main, "tree": tree.main, "store": store.main, "brief": brief.main, "request": inquiry.main, "office": offices.main, "feedback": feedback.main, "sources": knowledge.main, "where": routing.main, "module": knowledge.manage}


def main():
    # An agent on Windows reads the output through a pipe, which knows only Western letters unless told otherwise.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace") if stream.isatty() else stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stdout, sys.stderr = textio.Calm(sys.stdout), textio.Calm(sys.stderr)
    if len(sys.argv) > 1 and sys.argv[1] in COMMANDS:
        return COMMANDS[sys.argv[1]](sys.argv[2:])
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help", "help"):
        print(__doc__.strip())
        return 0
    if len(sys.argv) > 1:
        print(f"unknown command: {sys.argv[1]}\n", file=sys.stderr)
    print(__doc__.strip(), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
