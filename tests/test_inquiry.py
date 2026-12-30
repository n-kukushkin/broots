"""Asking an archive: nothing is sent, nothing is guessed, and the log knows only what has happened."""
import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from broots import inquiry, offices, routing, start, store

FAMILY = """# Family record

## Question
Who were the parents of Stepan?

## People
### P-1 Vera Orlova
- living: yes
- parent: P-2 [S-1]

### P-2 Stepan Orlov
- living: no
- born: 1890, Vologda governorate [S-1]
- died: 1950 [S-1]

## Sources
### S-1 Birth certificate of Vera
- kind: document
- kept: at home
- says: "Vera, daughter of Stepan Orlov"

## Searches
## Corrections
"""
RUSSIAN = "\u041f\u0440\u043e\u0448\u0443 \u043d\u0430\u0439\u0442\u0438 \u0437\u0430\u043f\u0438\u0441\u044c \u043e \u0440\u043e\u0436\u0434\u0435\u043d\u0438\u0438 1890 \u0433\u043e\u0434\u0430."
ITALIAN = "Gentile ufficio, cerco il matrimonio di Luigi Bellandi e Assunta Neri, dal 1880 al 1888."
THREE = [{"id": "x-hall", "country": "Nowhere", "language": "it", "kind": "town hall", "name": "Town Hall of Montevago Alto", "name_source": "https://montevago.example/", "url": "https://montevago.example/", "not_known": "prices"}]


def channel(number, kind, address, **more):
    return {"id": number, "institution": "x-hall", "purpose": ["record search"], "type": kind, "address": address, "languages": [], "basis": "https://montevago.example/", "says": "write here", "checked": "2026-12-01", "review_by": "2099-01-01", "status": "verified", **more}


def procedure(*channels, **more):
    return {"id": "x-search", "institution": "x-hall", "channel": list(channels), "type": "record search", "requires": {name: {"value": "unknown", "basis": ""} for name in offices.REQUIRES}, "form": "", "checked": "2026-12-01", "review_by": "2099-01-01", "status": "verified", **more}


class InquiryTest(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.folder = Path(place.name)
        (self.folder / "family.md").write_text(FAMILY, encoding="utf-8")

    def do(self, *words, code=0):
        if words[0] == "approve" and "--letter" not in words:
            words += ("--letter", inquiry.requests(self.folder)[words[1]].get("letter", "none"))
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            done = inquiry.main(["--case", str(self.folder), *words])
        self.assertEqual(code, done, out.getvalue() + err.getvalue())
        return out.getvalue() + err.getvalue()

    def letter(self, text, translation="Please look for the entry."):
        (self.folder / "a.txt").write_text(text, encoding="utf-8")
        (self.folder / "b.txt").write_text(translation, encoding="utf-8")
        return "--text", str(self.folder / "a.txt"), "--translation", str(self.folder / "b.txt")

    def directory(self, *channels, procedures=(), forms=()):
        found = {"institutions": THREE, "channels": list(channels), "procedures": list(procedures), "forms": list(forms)}
        change = mock.patch.object(offices, "load", lambda folder=None: found)
        change.start()
        self.addCleanup(change.stop)
        return found

    def propose(self, *more, institution="x-hall", code=0):
        return self.do("propose", "--about", "P-2", "--wanted", "birth of Stepan Orlov", "--record", "birth", "--question", "Who were his parents?", "--place", "Montevago Alto", "--period", "1890", "--institution", institution, *more, code=code)

    def state(self, number="Q-1"):
        return inquiry.requests(self.folder)[number]["status"]

    def test_a_beginner_in_russia_from_the_idea_to_an_empty_answer(self):
        """First conversation. The person never asked for a letter: the program sees that one is possible."""
        idea = self.do("ideas")
        for words in ("birth or baptism of P-2 Stepan Orlov", "State Archive of Vologda Oblast", "email", "costs:"):
            self.assertIn(words, idea)
        self.do("propose", "--about", "P-2", "--wanted", "birth of Stepan Orlov", "--record", "birth", "--question", "Who were his parents?", "--place", "Vologda governorate", "--period", "1890", "--institution", "ru-vologda-state-archive", "--type", "paid research")
        told = self.do("draft", "Q-1")
        for words in ("language of the archive (ru)", "identification: The request form marks passport", "it has its own form", "do not begin paid work"):
            self.assertIn(words, told)
        self.assertIn("this is the English skeleton", self.do("draft", "Q-1", *self.letter(inquiry.skeleton(inquiry.requests(self.folder)["Q-1"])), code=2))
        self.assertIn("NOT sent", self.do("draft", "Q-1", *self.letter(RUSSIAN)))
        self.assertIn("has not agreed", self.do("note", "Q-1", "submitted", "--how", "by mail", code=2))
        self.do("approve", "Q-1", "sending", "--words", "yes, please send it")
        self.assertIn("NOT sent", self.do("list"))
        self.do("note", "Q-1", "submitted", "--how", "Vera sent it from her own mail", "--follow-up", "2027-03-01")
        # The window was closed. Another conversation reads the folder only.
        self.assertIn("look again on 2027-03-01", inquiry.advice(inquiry.requests(self.folder)["Q-1"], date(2027, 1, 10)))
        self.assertIn("has come", inquiry.advice(inquiry.requests(self.folder)["Q-1"], date(2027, 3, 1)))
        self.assertIn("asked before: Q-1, submitted", self.do("ideas"))
        self.assertIn("proves nothing yet", self.do("note", "Q-1", "answered", "--result", "nothing"))
        end = self.do("note", "Q-1", "answered", "--result", "nothing", "--searched", "births of Zarechye 1889-1891, not read 1890")
        self.assertIn("never say that the event did not take place", end)
        self.assertIn("| births of Zarechye 1889-1891, not read 1890 | nothing |", end)
        with store.Store(self.folder) as one:
            one.refresh()
            self.assertEqual([("answered", 6)], [(row["status"], one.rows("SELECT count(*) AS n FROM request_event")[0]["n"]) for row in one.rows("SELECT * FROM request")])

    def test_a_town_the_directory_does_not_know_price_no_and_a_second_town(self):
        """Second conversation: Italy to Argentina. The agent opened the page itself."""
        office = ("--office", "Town Hall of Montevago Alto", "--address", "anagrafe@example.org", "--language", "it")
        ask = ("propose", "--wanted", "marriage of Luigi Bellandi and Assunta Neri", "--record", "marriage", "--question", "Who were the parents of Luigi?", "--place", "Montevago Alto", "--period", "between 1880 and 1888")
        self.assertIn("is a guess", self.do(*ask, *office, code=2))
        self.do(*ask, *office, "--page", "https://montevago.example/anagrafe")
        self.assertIn("written in other letters", self.do("draft", "Q-1", *self.letter(RUSSIAN), code=2))
        self.assertIn("translation", self.do("draft", "Q-1", *self.letter(ITALIAN, " "), code=2))
        self.do("draft", "Q-1", *self.letter(ITALIAN), "--paper", "documents/passport.jpg")
        self.do("approve", "Q-1", "sending", "--words", "send it")
        self.assertIn("papers are sent: documents/passport.jpg", self.do("note", "Q-1", "submitted", "--how", "mail", code=2))
        self.do("draft", "Q-1", *self.letter(ITALIAN))  # without the passport: a new draft, so a new yes
        self.assertIn("has not agreed", self.do("note", "Q-1", "submitted", "--how", "mail", code=2))
        self.do("approve", "Q-1", "sending", "--words", "yes, without the passport")
        self.do("note", "Q-1", "submitted", "--how", "mail")
        self.do("note", "Q-1", "quoted", "--amount", "20 EUR")
        self.assertIn("has not agreed to this payment", self.do("note", "Q-1", "paid", "--how", "card", code=2))
        self.assertIn("asked for: 20 EUR", self.do("approve", "Q-1", "payment", "--words", "ok", "--amount", "15 EUR", code=2))
        self.do("approve", "Q-1", "payment", "--words", "20 is fine", "--amount", "20 EUR")
        self.do("note", "Q-1", "quoted", "--amount", "35 EUR")
        self.assertIn("has not agreed to this payment", self.do("note", "Q-1", "paid", "--how", "card", code=2))
        self.do("note", "Q-1", "redirected", "--to", "State Archive of the province")
        second = [word if word != "marriage of Luigi Bellandi and Assunta Neri" else "their marriage, the court copy" for word in ask]
        self.do(*second, "--office", "State Archive of the province", "--address", "archive@example.org", "--language", "it", "--page", "https://province.example/")
        self.do("decline", "Q-2", "--why", "not now")
        self.assertIn("declined this before (Q-2: not now)", self.do(*second, "--office", "State Archive of the province", "--address", "archive@example.org", "--language", "it", "--page", "https://province.example/", code=2))
        self.do(*second, "--office", "State Archive of the province", "--address", "archive@example.org", "--language", "it", "--page", "https://province.example/", "--changed", "the year is known now")
        self.assertIn("Q-3: their marriage", self.do("list"))

    def test_the_same_question_is_not_asked_twice(self):
        self.directory(channel("x-mail", "email", "hall@example.org"))
        self.propose()
        self.assertIn("asked before: Q-1", self.propose(code=2).replace("this was ", ""))
        self.propose("--period", "between 1885 and 1889", code=0)  # other years
        self.propose("--period", "about 1888", code=2)
        self.propose("--record", "death")

    def test_a_portal_gets_no_letter_by_mail(self):
        self.directory(channel("x-mail", "email", "hall@example.org"), channel("x-portal", "portal", "https://montevago.example/ask"), procedures=[procedure("x-portal")])
        self.propose()
        self.assertIn("The person signs in and submits", self.do("draft", "Q-1"))
        self.assertIn("names only x-portal", self.do("draft", "Q-1", *self.letter(ITALIAN), "--channel", "x-mail", code=2))

    def test_an_old_address_is_opened_again_before_anybody_agrees(self):
        self.directory(channel("x-mail", "email", "hall@example.org", review_by="2026-01-01"))
        self.propose()
        self.assertIn("out of date", self.do("draft", "Q-1", *self.letter(ITALIAN)))
        self.assertIn("not certain", self.do("approve", "Q-1", "sending", "--words", "yes", code=2))
        self.do("note", "Q-1", "checked", "--page", "https://montevago.example/")
        self.do("approve", "Q-1", "sending", "--words", "yes")

    def test_a_changed_letter_needs_another_yes_and_brackets_stop_it(self):
        self.directory(channel("x-mail", "email", "hall@example.org"))
        self.propose()
        self.assertIn("to be filled in", self.do("draft", "Q-1", *self.letter(ITALIAN + "\n[nome]")))
        self.do("approve", "Q-1", "sending", "--words", "yes", code=2)
        self.assertIn("P-1 may be living", self.do("draft", "Q-1", *self.letter(ITALIAN + " Vera Orlova")))
        self.do("draft", "Q-1", *self.letter(ITALIAN))
        self.do("approve", "Q-1", "sending", "--words", "yes")
        path = self.folder / inquiry.requests(self.folder)["Q-1"]["letter"]
        path.write_text("another text", encoding="utf-8")
        self.assertIn("changed after the consent", self.do("note", "Q-1", "submitted", "--how", "mail", code=2))

    def test_not_knowing_whether_it_arrived_is_not_a_reason_to_send_again(self):
        self.directory(channel("x-mail", "email", "hall@example.org"))
        self.propose()
        self.do("draft", "Q-1", *self.letter(ITALIAN))
        self.do("approve", "Q-1", "sending", "--words", "yes")
        self.do("note", "Q-1", "unclear", "--why", "the window closed while it was being sent")
        self.assertIn("Do not send it again", self.do("list"))
        self.do("draft", "Q-1", *self.letter(ITALIAN), code=2)
        self.do("note", "Q-1", "not sent")
        self.do("note", "Q-1", "submitted", "--how", "second try, it is in the sent mail")
        self.assertEqual("submitted", self.state())

    def test_two_agents_and_a_broken_line(self):
        self.directory(channel("x-mail", "email", "hall@example.org"))
        self.propose()
        inquiry.add(self.folder, "Q-1", "declined", 1, why="no")
        with self.assertRaisesRegex(ValueError, "somebody else"):
            inquiry.add(self.folder, "Q-1", "drafted", 1)
        with open(self.folder / "requests.jsonl", "a", encoding="utf-8") as log:
            log.write('{"request": "Q-1", "ev')
        self.assertIn("line 3 cannot be read", self.do("list", code=2))

    def ready(self, *more, **channels):
        """A request that the person has agreed to send."""
        found = self.directory(channel("x-mail", "email", "hall@example.org"), procedures=[procedure("x-mail")], **channels)
        self.propose(*more)
        self.do("draft", "Q-1", *self.letter(ITALIAN))
        self.do("approve", "Q-1", "sending", "--words", "yes")
        return found

    def test_paying_another_sum_than_agreed(self):
        self.ready()
        self.do("note", "Q-1", "submitted", "--how", "mail")
        self.do("note", "Q-1", "quoted", "--amount", "10 EUR")
        self.do("approve", "Q-1", "payment", "--words", "yes", "--amount", "10 EUR")
        self.assertIn("agreed to 10 EUR, not to 900 EUR", self.do("note", "Q-1", "paid", "--how", "cash", "--amount", "900 EUR", code=2))
        self.assertEqual("10 EUR", inquiry.requests(self.folder)["Q-1"]["amount"])
        self.do("note", "Q-1", "paid", "--how", "cash")

    def test_an_address_that_grew_old_after_the_draft(self):
        found = self.ready()
        found["channels"][0]["review_by"] = "2026-12-02"
        self.assertIn("not certain", self.do("approve", "Q-1", "sending", "--words", "yes", code=2))
        self.assertIn("not certain", self.do("note", "Q-1", "submitted", "--how", "mail", code=2))
        self.assertIn("out of date", self.do("list"))
        self.do("note", "Q-1", "checked", "--page", "https://montevago.example/")
        self.do("note", "Q-1", "submitted", "--how", "mail")  # the same text to the same address: the consent still holds

    def test_when_the_named_channel_closes_no_other_takes_its_place(self):
        self.directory(channel("x-mail", "email", "hall@example.org"), channel("x-portal", "portal", "https://montevago.example/ask", status="closed"), procedures=[procedure("x-portal")])
        self.propose()
        self.assertIn("no substitute", self.do("draft", "Q-1", *self.letter(ITALIAN), code=2))

    def test_a_letter_changed_while_nobody_knew_whether_it_arrived(self):
        self.ready()
        self.do("note", "Q-1", "unclear", "--why", "timeout")
        (self.folder / "requests" / "Q-1-1.txt").write_text("Different letter", encoding="utf-8")
        self.assertIn("changed after the consent", self.do("note", "Q-1", "submitted", "--how", "mail", code=2))

    def test_the_same_letter_does_not_go_out_under_another_number(self):
        self.ready()
        self.do("note", "Q-1", "unclear", "--why", "timeout")
        self.assertIn("nobody knows whether Q-1", self.propose("--changed", "retry", code=2))
        self.propose("--record", "death")
        self.do("draft", "Q-2", *self.letter(ITALIAN))
        self.assertIn("went to this address before, as Q-1", self.do("approve", "Q-2", "sending", "--words", "yes", code=2))
        self.do("note", "Q-1", "not sent")
        self.do("approve", "Q-2", "sending", "--words", "yes")

    def test_what_changed_between_the_yes_and_the_sending(self):
        def closed(found):
            found["channels"][0]["status"] = "closed"

        def portal(found):
            found["channels"].append(channel("x-portal", "portal", "https://montevago.example/ask"))
            found["procedures"][:] = [procedure("x-portal")]

        def moved(found):
            found["channels"][0]["address"] = "new@example.org"
        for change, said in ((closed, "no substitute"), (portal, "no substitute|names only|no such"), (moved, "another address")):
            with self.subTest(change.__name__):
                (self.folder / "requests.jsonl").unlink(missing_ok=True)
                found = self.ready()
                self.do("note", "Q-1", "checked", "--page", "https://montevago.example/")
                change(found)
                self.do("list")
                self.assertRegex(self.do("note", "Q-1", "submitted", "--how", "mail", code=2), said + "|has no such open channel")

    def test_a_blank_page_confirms_nothing(self):
        self.ready()
        self.assertIn("give --page", self.do("note", "Q-1", "checked", "--page", " ", code=2))

    def test_a_consent_without_what_it_was_given_to(self):
        self.ready()
        path = self.folder / "requests.jsonl"
        lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        del lines[-1]["digest"]
        path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
        self.assertIn("has not agreed", self.do("note", "Q-1", "submitted", "--how", "mail", code=2))

    def test_the_same_question_in_other_words_waits_too(self):
        self.ready()
        self.propose("--changed", "retry")
        self.do("draft", "Q-2", *self.letter(ITALIAN + " B"))
        self.do("note", "Q-1", "unclear", "--why", "timeout")
        self.assertIn("nobody knows whether Q-1", self.do("approve", "Q-2", "sending", "--words", "yes", code=2))

    def test_an_answer_does_not_borrow_the_search_of_an_earlier_one(self):
        self.ready()
        self.do("note", "Q-1", "submitted", "--how", "mail")
        self.do("note", "Q-1", "answered", "--result", "partly", "--searched", "book A")
        self.assertIn("proves nothing yet", self.do("note", "Q-1", "answered", "--result", "nothing"))

    def test_the_index_and_the_log_name_one_state(self):
        self.ready()
        self.do("note", "Q-1", "submitted", "--how", "mail")
        self.do("note", "Q-1", "quoted", "--amount", "10 EUR")
        self.do("approve", "Q-1", "payment", "--words", "yes", "--amount", "10 EUR")
        with store.Store(self.folder) as one:
            self.assertEqual([{"status": self.state()}], one.sql("SELECT status FROM request"))

    def test_a_blank_is_no_reason(self):
        self.directory(channel("x-mail", "email", "hall@example.org"))
        self.propose()
        self.do("decline", "Q-1", "--why", "no")
        self.assertIn("declined this before", self.propose("--changed", " ", code=2))

    def test_the_slower_of_two_agents_leaves_the_draft_of_the_other_alone(self):
        self.directory(channel("x-mail", "email", "hall@example.org"))
        self.propose()
        real = inquiry.add

        def late(*args, **more):
            with mock.patch.object(inquiry, "add", real):
                inquiry.draft(self.folder, "Q-1", ITALIAN + " A", "A")
            return real(*args, **more)
        with mock.patch.object(inquiry, "add", late), self.assertRaisesRegex(ValueError, "somebody else"):
            inquiry.draft(self.folder, "Q-1", ITALIAN + " B", "B")
        self.assertEqual(ITALIAN + " A", inquiry.letter_of(self.folder, inquiry.requests(self.folder)["Q-1"]))

    def test_a_yes_is_for_the_letter_that_was_shown(self):
        self.directory(channel("x-mail", "email", "hall@example.org"))
        self.propose()
        self.do("draft", "Q-1", *self.letter(ITALIAN))
        seen = inquiry.requests(self.folder)["Q-1"]["letter"]
        self.do("draft", "Q-1", *self.letter(ITALIAN.replace("1888", "1899")))  # another agent, while the person thinks
        self.assertIn("ask again", self.do("approve", "Q-1", "sending", "--letter", seen, "--words", "yes", code=2))
        self.assertIn("ask again", self.do("approve", "Q-1", "sending", "--letter", "/another/family/" + inquiry.requests(self.folder)["Q-1"]["letter"], "--words", "yes", code=2))
        self.assertIn("which letter", self.do("approve", "Q-1", "sending", "--letter", "", "--words", "yes", code=2))
        self.do("approve", "Q-1", "sending", "--words", "yes")

    def test_the_directory_is_whole(self):
        self.assertEqual([], offices.problems(offices.load(), routing.rows()))
        broken = {"institutions": THREE, "channels": [channel("a", "email", "no address", basis="")], "procedures": [procedure("b")], "forms": []}
        said = " ".join(offices.problems(broken))
        for words in ("no address of electronic mail", "basis is missing", "there is no channel b"):
            self.assertIn(words, said)

    def test_a_new_edition_of_a_form_is_noticed_and_the_old_one_stays(self):
        """A simulation: both files are invented."""
        first = {"id": "x-form", "revision": "observed-2026-01-01", "institution": "x-hall", "purpose": "request", "language": "it", "page": "https://montevago.example/", "file": "https://montevago.example/form.pdf", "observed": "2026-01-01",
                 "sha256": hashlib.sha256(b"name, year").hexdigest(), "supersedes": "", "status": "verified"}
        found = self.directory(channel("x-mail", "email", "hall@example.org"), forms=[first])
        self.assertTrue(offices.compare_form("x-form", b"name, year")["same"])
        new = offices.compare_form("x-form", b"name, year, passport", today=date(2026, 12, 29))
        self.assertEqual((False, "observed-2026-01-01", "provisional"), (new["same"], new["new"]["supersedes"], new["new"]["status"]))
        found["forms"].append(new["new"])
        self.assertEqual("observed-2026-12-29", offices.newest(found["forms"], "x-form")["revision"])
        third = offices.compare_form("x-form", b"another one on the same day", today=date(2026, 12, 29))["new"]
        found["forms"].append(third)
        self.assertEqual([], offices.problems(found))
        self.assertEqual(third, offices.newest(found["forms"], "x-form"))
        for data in (b"A", b"B", b"A"):
            found["forms"].append(offices.compare_form("x-form", data, today=date(2026, 12, 29))["new"])
        self.assertEqual([], offices.problems(found))
        loop = {**first, "revision": "loop", "supersedes": "loop"}
        self.assertIn("in a circle: loop", " ".join(offices.problems(dict(found, forms=[*found["forms"], loop]))))
        other = dict(found, institutions=[*THREE, {**THREE[0], "id": "y-hall"}], procedures=[procedure("x-mail", institution="y-hall")])
        self.assertIn("x-mail belongs to another institution", " ".join(offices.problems(other)))
        circle = dict(found, forms=[{**first, "supersedes": first["revision"]}])
        self.assertIn("0 editions are not replaced", " ".join(offices.problems(circle)))
        found["channels"][0]["review_by"] = "2099-99-99"
        self.assertIn("review_by must be a day", " ".join(offices.problems(found)))
        found["channels"][0]["review_by"] = "2099-01-01"
        self.assertEqual([], offices.problems(found))

    def test_it_never_reaches_the_internet(self):
        for name in ("inquiry.py", "offices.py", "store.py"):
            text = (Path(inquiry.__file__).parent / name).read_text(encoding="utf-8")
            for word in ("urllib", "http.client", "smtplib", "socket", "requests.get"):
                self.assertNotIn(word, text, name)


if __name__ == "__main__":
    unittest.main()
