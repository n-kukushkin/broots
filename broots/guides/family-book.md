# From research to a family book

1. Write for a reader who knows nothing about archives. Open with a person, a place or a photograph, not with a method.
2. Tell only what sources support. Mark memory as memory ("grandmother said"). Never invent feelings, talk or weather.
3. Put gaps in one place at the end, "What we are still looking for", and not in every sentence.
4. Keep the document beside the story: a picture or quotation, where it is kept, and what it proves.
5. Explain a parent link in one plain sentence. If it is not proven, say "possibly" there and in the tree.
6. Leave out living people unless they agreed. Offer a private and a public version.
7. Let each reader start from themselves: the path from them to the ancestor.
8. Put each story into `stories/PERSON-ID.md`, for example `stories/P-2.md`. Link a phrase to a person or a document by number: `[his wife](P-4)`, `[the notice](S-1)`. Then `python3 run.py book` builds `book.html` from `family.md` and the stories, for a browser and for printing. For a larger case kept in tables add `--case-dir CASE`; there the stories are in `CASE/stories/`. Read the result for living people before sharing: the program cannot recognise a first name or a description.
9. Show the draft to the family. They correct facts, and their corrections are sources.
