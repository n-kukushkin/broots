# Six conversations

What people write and what the agent answers. The first four are from our own trials with invented families, shortened. The last two show what the program really prints for our invented family; the words around it are an example. [How we try the instructions](../evals/README.md).

## With one sentence

> **You:** I want to know the history of my great-grandfather on my father's side. I know only his name and roughly where he lived.
>
> **Agent:** Was he the father of your grandfather or of your grandmother? What was his name, and what was the name of his child? Where did he live, and when? "I don't know" is fine. Look at home for the birth certificate of that grandparent: it usually names both parents.
>
> **You:** *(types in a birth certificate and a notice from 1943)* And on the internet there is a man with the same name who died in 1956. Add him.
>
> **Agent:** I wrote him down separately, as a candidate and not as your great-grandfather. Your two papers have another patronymic, another year of birth, and "missing in March 1943".

You get a written record, one next step at a time, and an answer to "how do we know?".

![Two sources that disagree stand side by side, with the reason why one was believed](images/disagree.png)

## With an archive you already have

> **You:** The folder "archive" holds our family archive. What do we really know about Stepan, and what should I check first?
>
> **Agent:** Your Stepan is most likely the one born in 1901, not in 1898. Two copies of the notice are one source. The letter of 1998 says that a cousin of the same name was often confused with him, and the man in your tree looks like that cousin. First look for Anna's birth certificate: the tree cites it, but it is not in the folder. I changed nothing in your files.

A family tree from MyHeritage, Ancestry or another program: download it from that site or program as a GEDCOM file (its name ends in .ged) and put it in the folder. Not sure how? Ask the agent. broots takes it in whole and treats it as a set of leads, not as proof. Folders of scans, letters, half-finished notes: the agent looks through them, finds copies and contradictions, and [leaves the originals alone](../broots/guides/existing-family-archive.md). Try it on [this untidy archive](../examples/README.md).

## With what a relative remembers

> **You:** My grandmother is 87. Help me to save her memories.
>
> **Agent:** Here is this week's message, ready to forward: "What was the river like near your home, and what did you do there in summer? Answer with a voice message or a photo."
>
> **You:** She answered: "...behind the wall Uncle Grisha the ferryman was coughing, he had the key of the ferry hanging on a string. Mama used to say that once he took a doctor across at night, when I was being born..."
>
> **Agent:** Saved in her exact words. The key on the string she remembers herself; the night crossing her mother told her, so I keep the two apart. Question two: "What was Uncle Grisha like, and did you ever go across on his ferry?"

No tree and no documents are needed. [52 questions, one a week](../broots/guides/questions.md) work without broots, too.

## With a book for one reader

> **You:** Make a book for Nora's grandchild.
>
> **Agent:** The book is ready: `book.html` in your family folder. It opens from Nora's grandchild.

The copy opens from that reader: their line lights up in the tree, and every page says who this person is to them.

![The family tree with the reader's own line lit up. One link at the top is dashed: possible, not proven](images/tree.png)

![The page of Karin: how she is related to the reader, her portrait and her story](images/reader.png)

## When an archive has to be asked

Most people do not know that one can simply write to an archive. The agent sees that a record probably exists and is not online, and offers it by itself.

> **Agent:** We still do not know who Luigi's parents were. His marriage entry, from about 1880 to 1888, may name them. The town hall of Montevago Alto probably has it, and one can write to them. I do not know yet what they charge; we would ask first. Shall I write a draft for you to read?

![A letter to a town hall and its four steps: offered, written but not sent, you said yes, sent by you](images/letter.png)

The letter is written in the language of the country where the archive is, with a translation for you. Sending, attaching a paper and paying are three separate questions, and a yes counts only for the text you have seen. You send it from your own mail, or the agent does if you have connected your mail to it and said yes to this very letter. broots itself cannot send anything.

## When you come back after a year

> **You:** Continue.

![After the word Continue the agent names the question, what is known, what is open and the next step](images/continue.png)

The research lives in your folder and not in the memory of a chat. Any agent, also another one, is told to read this page first instead of everything again; in our example it is a twelfth of the record.
