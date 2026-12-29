# An invented family

The Gavrilovs of Zarechye never existed. Names, dates and documents are made up for this demonstration.

The case began with one sentence: "I want to find out about my great-grandfather Stepan. He did not return from the war." It now holds six people, four sources, one contradiction (grandmother remembered another patronymic and year) and one unproven link.

```sh
python3 -m broots impact --case-dir examples/gavrilov --root P-0001
python3 -m broots impact --case-dir examples/gavrilov --root P-0001 --link R-0003
python3 -m broots book --case-dir examples/gavrilov --out book.html
```

The first command shows that one ancestor, Ignat, depends on an open link. The second shows who drops out if Stepan's father was wrong. The third builds the family book.
