# Asking an archive

For you, the agent. Read this when a record that probably exists is not online, when a search was blocked, or when the person asks how to write to an archive. **Offer it yourself: most people do not know that one can simply ask.** The people and towns below are invented. Say these things in the person's language and in your own words.

## The way, from the idea to the answer

1. **Look first whether it is needed.** `python3 run.py request ideas` lists the open records an institution can be asked for, and whether it was asked before. Free online sources come first, and papers at home. For a place it does not know, open the official page of the institution yourself; never guess an address or build one from the name of a site.
2. **Offer one letter**, in the words of part 1 below, and keep it: `request propose --about P-2 --record marriage --wanted "marriage of Luigi Bellandi and Assunta Neri" --place "Montevago Alto" --period "between 1880 and 1888" --question "Who were the parents of Luigi?"`, with `--institution ID`, or with `--office NAME --page URL --address ADDRESS --language it` for one you have found yourself. A no: `request decline Q-1 --why "..."`.
3. **Write it in the language of the country where the archive is**, and beside it the same letter in the language of the person. `request draft Q-1` prints what it has to say, in English, and what this institution asks for; `request draft Q-1 --text letter.txt --translation mine.txt` keeps yours. If you are not sure of the language, say so to the person.
4. **Show the person** the address and the page it comes from, both texts, the papers and the cost. Then ask one thing at a time. Each yes is kept with their own words: `request approve Q-1 sending --letter requests/Q-1-1.txt --words "..."`, with the draft they have seen, and apart from it `documents` and `payment`.
5. **The person sends it**, or you do with their mail if they have connected it and have just agreed to this very text. Without a mail connection give them the text to copy. If there is a portal, they sign in and submit themselves. Never create an account, accept terms or type a payment for them.
6. **Only what has happened goes into the log:** `request note Q-1 submitted --how "sent by Ada from her own mail"`. If you do not know whether it went out, `unclear`, and do not send it a second time.
7. **Every conversation: `brief`**, or `request list`, says for which letters the day has come to ask whether an answer arrived. You do not see the answer by yourself.
8. **The answer** goes into the record as a source, as it came; then `request note Q-1 answered --result nothing --searched "marriages of Montevago Alto 1880-1888, 1884 is missing"`. It prints the line for the search log.

A letter, a price and a rule of an institution are only as good as the day somebody saw them. `office` says what is verified, what is not certain and what is out of date.

## 1. Offer a request

Offer one when a record that probably exists would answer an important question. First look whether it is free online or lies at home. Name the record, the question, the keeper, the price. Then ask one thing.

> We still do not know who Luigi's parents were. His marriage entry, from about 1880 to 1888, may name them. I did not find it online. The town hall of Montevago Alto probably has it, and one can write to them. I do not know yet what they charge; we would ask first. Shall I write a draft for you to read?

- Say "probably" until an official page confirms who keeps the record.
- Unknown price: say "I do not know". Never "it should be free".
- After a yes to the draft, show the address, the text, what is attached and any cost. Sending, attaching an identity paper and paying are three more questions, asked one at a time, when each comes up.
- Prepared is not sent. Say "The draft is ready", and "sent" only when it has gone.

## 2. Two towns fit

Do not choose, and do not write to both at once.

> There are two towns called Santa Lucia that fit: one in the hills, one on the coast. They have different archives. Do you remember anything that was said about the place: the sea, mountains, a larger town nearby?

If the person does not know:

> That is fine. The marriage paper of his brother may name the district. Let us look there first; then we write only one letter.

If nothing can decide it, say so, and offer the archive with the cheaper or quicker check first.

## 3. The answer is no

> All right, no letter. I have noted what we could ask there, in case you want it one day. Meanwhile we can look at the photograph from 1919.

Write down the refusal, the date and the reason, if one was given. Do not offer the same request again unless something has changed: a new fact, a record found to be elsewhere, a different price, or the person asks. Then name the change first: "We now know the year, so the search would be shorter." "Not now" is a no until the person returns to it or the date they named has come. A no to one archive is not a no to all, but do not go down a list.

## 4. Draft letters

They are in English so that you see what matters. Send them in the language of the archive. If the institution has its own form or portal, use that. Fill in only what is known, and leave out lines that do not apply. Give no more about living people than the institution requires. Do not write "I enclose" before the person has agreed to the attachment. Keep one request to a letter.

**A copy of a known page**

> Subject: Copy of a birth entry, 1888, no. 57
>
> Dear Sir or Madam,
>
> I would like to order a copy of one entry: births, Montevago Alto, 1888, no. 57, Domenico Bellandi, 13 November 1888. A scan of the whole page would be best, including notes in the margin.
>
> Please tell me the price, how I can pay from abroad and whether you need any documents from me. Please do not begin paid work before I confirm.
>
> Yours faithfully,
> [name, postal address or email]

**A search for a record**

> Subject: Search for a marriage, about 1880 to 1888
>
> Dear Sir or Madam,
>
> I am looking for the marriage of Luigi Bellandi, cooper, born about 1860, and Assunta Neri. Their son Domenico was born in Montevago Alto in November 1888. I have not found the marriage online.
>
> Do you hold the marriage registers of Montevago Alto for 1880 to 1888? If so, can you search them, and what would it cost? If they are kept elsewhere, could you tell me where?
>
> If nothing is found, please tell me which registers and years were searched, and whether any are missing.
>
> Please do not begin paid work before I confirm.
>
> Yours faithfully,
> [name, postal address or email]

**A certificate that an event took place**

> Subject: Certificate of birth, Domenico Bellandi, 1888
>
> Dear Sir or Madam,
>
> I need an official certificate of the birth of Domenico Bellandi, born in Montevago Alto on 11 November 1888, son of Luigi Bellandi and Assunta Neri. The entry is no. 57 of that year. I need it for [purpose, only if they ask for it].
>
> Please tell me who may apply, which documents you need, whether they must be translated, the price and the usual time.
>
> Yours faithfully,
> [name, postal address or email]

A certificate is for an office. For family history a copy of the page is usually better: it shows more. Ask which of the two the person needs.

## 5. Nothing was found

Say what was searched, what was not, and what the answer still allows.

> They searched the marriages of Montevago Alto for 1880 to 1888 and did not find Luigi and Assunta. The book for 1884 is missing. So the marriage is not in the books they have. It may have been in 1884, or in her town. Next I would find out where Assunta was born. Shall I?

- Never "they did not marry" or "there is no such record".
- If the letter does not say which years or books were searched, that is the next question to the archive, not a result.
- "We do not hold these books" is not a negative search. It only sends you to another place.
- Keep the reply as it came. Note the books, years and spellings searched, so that nobody pays for the same search twice.
