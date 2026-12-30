# A family tree in a file

A tree of an online site or a program comes as a GEDCOM file, `.ged`. `python3 run.py tree` takes it in whole, keeps the file untouched and writes open tables into the folder `tree`. Nobody needs a tree to use broots: for a question about one ancestor `family.md` is enough.

1. **Take it in**: `python3 run.py tree import FILE.ged`. The outside tree on the site stays as it is; broots never signs in anywhere. Tell the person in a sentence how many people came in, and what the program had to heal. Pictures are only addresses in such a file: offer to save those that matter while the site still has them.
    Before this and every other step that takes more than a moment say in one plain sentence what you are doing. Answer with the line itself as soon as you see it, then go into the depth.
2. **Everything in it is "imported"**: somebody says so. It is a lead, not a proof, also when the site shows a source or many other trees say the same. Trees copy each other. The words "imported", "link" and "lead" are for you: to the person say "copied from your file, not checked yet" and "who is whose parent".
   Then run `python3 run.py tree survey PERSON` (`--references` for the whole list). It shows what each person rests on, finds call numbers, web addresses and copied trees in the notes, and puts the next steps in order. Tell the person in three sentences what is strong, what is only copied, and offer the first step. A reference in a note is a lead until the record was read.
3. **Find the person's line** (`tree line P-1 --side father` prints all ancestors with what each link rests on, `tree show NAME` one person), then the lowest parent link without a document, and begin there. Run `python3 run.py consistency --person P-...` for the people on it: it finds dates that cannot all be true. Show the line as a small drawing, one person in a row with the years, and mark which step is proven. `tree case FOLDER` and `impact --case-dir FOLDER --root P-1` rank the links by what depends on them.
4. **Two places, one numbering.** The tree keeps the people and links. `family.md` keeps the question, the sources, the searches, the corrections and only those people you are working on, under the **same numbers**: `tree show P-12 --record` prints their lines. What you settle goes back into the tree.
   - A link or fact is proven or refuted: `tree set "P-12 P-3" --status corroborated --source "S-4;S-7" --why "..."`. The first number is the parent. Each parent has a proof of their own.
   - A value is wrong: `tree set T-88 --date "12 MAY 1901" --source S-4 --why "..."`. A statement about another person: `--remove`.
   - Somebody new: `tree add "Ada /Oak/" --why "..."`, then `tree say` and `tree link P-40 parent-of P-12`.
5. **The person goes on working on the site, too.** When they export again: `tree compare NEW.ged` lists every difference with a number. Go through them with the person in groups, not one by one, then `tree take NEW.ged --change 3,7,12-20`. What you both changed is never taken by itself.
6. **Give it back.** Ask what the file is for; each answer has its own export, and all leave the outside tree as it is.
   - For a site or another program: `tree export FOR-UPLOAD.ged --plain`. The tree as it stands now. What you rejected is not in the families, so nobody gets the wrong ancestor back; your reasons stay at home.
   - For another computer with broots: `tree export WORK.ged`. The same, and one record more, `_BROOTS`, with every status, source, reason and rejected row. `tree import` there restores the same tables and the same `P-` numbers; if a tree is there already, `tree compare` and `tree take` show and take the decisions. Copy `family.md` too: it holds the sources that the decisions name. This file is private.
   - Only what is proven: `tree export PROVEN.ged --as verified`. What the outside file said, without us: `--as source`; there a rejected ancestor stands again.

   Say before it is uploaded anywhere that living people are in it, and that an import into MyHeritage or Ancestry usually makes a second tree and leaves pictures and DNA links behind. For a few corrections it is better that the person types them there.
7. Every change has a number and a reason: `tree log`, `tree undo`.

Not possible yet: joining two records of one person, or dividing one. Write such a case into the open questions of `family.md`.
