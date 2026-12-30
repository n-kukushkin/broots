# Quick start

You need a computer and an AI app: Claude Code, inside [the Claude app](https://claude.com/download) with a paid plan, or Codex, inside [the ChatGPT app](https://chatgpt.com/download/). broots itself is free.

1. **Make an empty folder** for your family, for example "Family", and open it in the agent. In the desktop apps you choose the folder when you start a conversation.
2. **Send one sentence:**

   ```text
   Install broots from https://github.com/n-kukushkin/broots and help me discover my family history.
   ```

   If you like, add what you know: "My great-grandfather was called Stepan, and I have one photograph and a few stories from my grandmother."
3. **Allow what the agent asks for:** to download broots, to put it into its skills folder and to write into your folder. If you say no, it goes on without broots.

The agent asks up to three questions and tells you what to look for at home. Answer in any language, with whatever you have. "I don't know" is fine.

## What a first session looks like

We ran this once with an early version, 0.2.0, an invented family, Claude Sonnet and no internet access. It cost $0.48 at API prices; the first reply took 14 seconds. With internet access it takes minutes and costs more.

| You write | The agent |
|---|---|
| One sentence | asks three questions and says what to look for at home |
| Grandmother's story, words on a photograph, a certificate | keeps memory apart from documents, writes the record `family.md`, a short story and the page `book.html` |
| In a new window: "continue" | reads the record and goes on from the same place |
| "I found the baptism, the earlier village is a mistake, correct it everywhere" | corrects the record, the story and the book, keeps grandmother's words, marks the new parents "possibly" and says why |

With internet access the agent also searches by itself. Most archives need more than that: it tells you where it looked and what to do next.

Your files are in the folder you made. Double-click `book.html` to read the book. If you cannot find it, ask: "Where is my book?"

## Continue, correct, update

- **Continue:** open the same folder and write "continue".
- **After a long pause:** the same word. The agent reads one page with the question, what is proven, what is open and which answer from an archive is due.
- **Another family**, a friend's for example: say so. It gets its own folder.
- **Your own rules for the agent:** tell them to it, or put them into `my-rules.md` in the family folder.
- **A new version of broots:** write "update broots". Your record, stories, documents and the instructions you changed stay.

[Other ways to install](INSTALL.md).

## If you have a tree on another site

Download it there as a GEDCOM file (`.ged`), put it into the folder and write: "Here is my tree. What in it is really proven?" It is taken in whole, as leads and not as proof. Your tree on the site stays as it is.

## If a record is not online

The agent offers to write to the archive. It drafts the letter in the archive's language with a translation for you. Nothing goes out without your yes to this very text.

## If you already have an archive

Put it beside the family folder or inside it and write: "This is our family archive. What do we know for certain, and what should be checked first?" The [invented untidy archive](../examples/README.md) shows such an answer. `python3 run.py inventory FOLDER` describes the files without an agent and changes nothing.

## Your data

The files stay in your folder. The AI service receives what the agent reads. [More](../PRIVACY.md).

## If something goes wrong

- The agent does not follow the instructions: write "use the broots skill".
- The agent cannot open a site: open it yourself and paste the text into the conversation.
- You are not sure that broots is there: ask "Which version of broots are you using, and where is my family folder?"
- Installation: see [here](INSTALL.md#if-something-goes-wrong).
