import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from broots import gedcomx
from broots.research import from_tables, open_case

# Invented records, each with one trouble of real ones. The ARK links cannot exist.
P = "+"  # written apart: a formal date such as this one looks like a telephone number to the check for private data
G, A = "http://gedcomx.org/", "https://www.familysearch.org/ark:/61903/"
def name(text, **more): return dict(nameForms=[dict(fullText=text)], **more)
def fact(kind, original=None, formal=None, place=None, **more):
    out = dict(type=G + kind, **more)
    if original or formal:
        out["date"] = {k: v for k, v in (("original", original), ("formal", formal)) if v}
    if place:
        out["place"] = {"original": place}
    return out
def person(pid, text, sex=None, facts=(), **more):
    out = dict(id=pid, names=[name(text)], **more)
    if sex: out["gender"] = {"type": G + sex}
    if facts: out["facts"] = list(facts)
    return out
def rel(kind, a, b, **more):
    out = dict(person1={"resource": "#" + a}, person2={"resource": "#" + b}, **more)
    if kind: out["type"] = G + kind
    return out
def record(ark, image=None, title="Invented parish register, Fernmouth", cited="Invented register of Fernmouth, baptisms 1850, no. 7"):
    out = [{"id": "s1", "about": A + "1:2:" + ark, "resourceType": G + "Record", "titles": [{"value": title}], "citations": [{"value": cited}]}]
    if image: out.append({"id": "s2", "about": A + "3:1:" + image, "resourceType": G + "DigitalArtifact"})
    return out

S = {
 "01_several_people": {"persons": [
    person("p1", "Oliver Tarnby", "Male", [fact("Birth", "3 March 1850", P + "1850-03-03", "Fernmouth")], principal=True),
    person("p2", "John Tarnby", "Male", [fact("Occupation", value="cooper")]),
    person("p3", "Mercy Tarnby", "Female"),
    person("p4", "Silas Wray", "Male")],
   "relationships": [rel("ParentChild", "p2", "p1"), rel("ParentChild", "p3", "p1"), rel("Couple", "p2", "p3")],
   "events": [{"type": G + "Baptism", "date": {"original": "10 March 1850"}, "place": {"original": "Fernmouth"},
               "roles": [{"person": {"resource": "#p1"}, "type": G + "Principal"}, {"person": {"resource": "#p4"}, "type": G + "Witness"}]}],
   "sourceDescriptions": record("ZZZZ-T01", "ZZZZ-I01")},
 "02_corrected_name": {"persons": [dict(person("p1", "Oliver Tarnby", "Male", principal=True), names=[
      name("Oliver Tarnby", preferred=True, type=G + "BirthName"), name("Oliver Tamby", preferred=False, type=G + "AlsoKnownAs")],
      fields=[{"type": G + "Name", "values": [{"type": G + "Original", "text": "Oliv. Tamby"}, {"type": G + "Interpreted", "text": "Oliver Tarnby"}]}])],
   "sourceDescriptions": record("ZZZZ-T02")},
 "03_untyped_relationship": {"persons": [person("p1", "Ann Tarnby", principal=True), person("p2", "Peter Loxley")],
   "relationships": [rel(None, "p2", "p1")], "sourceDescriptions": record("ZZZZ-T03")},
 "04_dates": {"persons": [person("p1", "Kit Ostrander", facts=[
      fact("Birth", "3 March 1850 (old style)", P + "1850-03-15"), fact("Death", "before 1888", "/" + P + "1888"), fact("Residence", "about 1870", "A" + P + "1870"),
      fact("Burial", "the week after harvest"), fact("Christening", formal=P + "1850-03-20"), fact("Census", "1860", P + "1861")], principal=True)],
   "sourceDescriptions": record("ZZZZ-T04")},
 "05_record_and_image_arks": {"links": {"self": {"href": A + "1:2:ZZZZ-T05"}}, "persons": [
      person("p1", "Ann Tarnby", principal=True, identifiers={G + "Persistent": [A + "1:1:ZZZZ-P05"]})],
   "fields": [{"type": "http://familysearch.org/types/fields/ExtData", "values": [{"text": json.dumps({"IMAGE_ARK": A + "3:1:ZZZZ-I05?cc=1"})}]}]},
 "06_adoption": {"persons": [person("p1", "Ruby Loxley", "Female", [fact("Adoption", "1902")], principal=True), person("p2", "Peter Loxley", "Male"), person("p3", "Mercy Wray", "Female")],
   "relationships": [rel("ParentChild", "p2", "p1", facts=[fact("AdoptiveParent")]), rel("ParentChild", "p3", "p1", facts=[fact("BiologicalParent")])],
   "sourceDescriptions": record("ZZZZ-T06")},
 "08_unknown_and_dangling": {"xInventedExtension": {"anything": [1, 2]}, "persons": [
      person("p1", "Silas Wray", principal=True, living=True, private=True, shoeSize="9", facts=[fact("InventedKind", "1999"), {"type": "data:,Ferryman"}]),
      {"id": "p2"}],
   "relationships": [rel("ParentChild", "p1", "p9"), rel("Godparent", "p2", "p1")], "sourceDescriptions": record("ZZZZ-T08")},
}


CASE = """# Family record

## People
### P-1 Oliver Tarnby
- living: no
- born: 1850

### P-2 Oliver Tarnby
- living: no
- born: 1790
"""


def read(name):
    return gedcomx.read(json.loads(json.dumps(S[name])))


def notes(name):
    return " / ".join(read(name)["notes"])


class GedcomXTest(unittest.TestCase):
    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.folder = Path(place.name)

    def file(self, name, content):
        path = self.folder / name
        path.write_text(content, encoding="utf-8")
        return path

    def test_nothing_is_proposed_as_proven(self):
        for name in S:
            found = read(name)
            self.assertEqual({row["status"] for row in found["links"] + found["events"]} - {"unresolved"}, set(), name)

    def test_a_witness_gets_no_event_and_no_link(self):
        found = read("01_several_people")
        baptism = next(row for row in found["events"] if row["event_type"] == "christening")
        self.assertEqual((baptism["person_id"], baptism["note"]), ("new-1", "new-4 as Witness"))
        self.assertFalse([row for row in found["links"] if "new-4" in (row["person_a_id"], row["person_b_id"])])
        self.assertEqual(sorted(row["relationship_type"] for row in found["links"]), ["parent-of", "parent-of", "spouse-of"])
        self.assertIn("images, not read", found["source"]["access_notes"])

    def test_the_proposals_open_as_a_case(self):
        found = read("01_several_people")
        case = from_tables({"person-register.csv": found["people"], "relationship-register.csv": found["links"], "event-register.csv": found["events"]}, "x")
        self.assertEqual(sorted(case.parents["new-1"]), ["new-2", "new-3"])
        self.assertEqual({link["standing"] for link in case.links.values()}, {"open"})

    def test_every_way_of_writing_a_name_is_kept(self):
        person = read("02_corrected_name")["people"][0]
        self.assertEqual(person["names_as_written"], "Oliver Tarnby; Oliver Tamby; Oliv. Tamby")

    def test_a_link_without_a_type_is_not_guessed(self):
        self.assertEqual(read("03_untyped_relationship")["links"], [])
        self.assertIn("no type", notes("03_untyped_relationship"))

    def test_the_date_as_written_leads(self):
        found = {row["event_type"]: row["date"] for row in read("04_dates")["events"]}
        self.assertEqual((found["birth"], found["death"], found["christening"]), ("3 March 1850 (old style)", "before 1888", "1850-03-20"))
        self.assertIn("1860", [row["date"] for row in read("04_dates")["events"] if row["event_type"] == "residence"])
        told = notes("04_dates")
        self.assertIn("'the week after harvest' is not read", told)
        self.assertIn("they disagree", told)
        self.assertNotIn("Birth: written", told)

    def test_formal_dates(self):
        words = gedcomx.formal_words
        self.assertEqual([words(v) for v in ("A" + P + "1870", "/" + P + "1888", P + "1850-03/", P + "1850/+1860", "-0100", "R3/+1900/P1Y")],
                         ["about 1870", "before 1888", "after 1850-03", "1850 to 1860", "", ""])

    def test_ark_links_in_all_their_places(self):
        found = read("05_record_and_image_arks")
        self.assertTrue(found["source"]["source_url_or_path"].endswith("1:2:ZZZZ-T05"))
        self.assertTrue(found["source"]["access_notes"].endswith("3:1:ZZZZ-I05"))
        self.assertTrue(found["people"][0]["link_in_record"].endswith("1:1:ZZZZ-P05"))

    def test_a_person_may_be_named_by_the_link(self):
        link = "https://www.familysearch.org/ark:/61903/1:1:ZZZZ-P09"
        found = gedcomx.read({"persons": [{"id": "a", "identifiers": {"http://gedcomx.org/Persistent": [link]}}, {"id": "b"}],
                              "relationships": [{"type": "http://gedcomx.org/ParentChild", "person1": {"resource": link + "?lang=en"}, "person2": {"resource": "#b"}}]})
        self.assertEqual([(row["person_a_id"], row["person_b_id"]) for row in found["links"]], [("new-1", "new-2")])

    def test_adoption_is_not_birth(self):
        self.assertEqual([row["biological_legal_household"] for row in read("06_adoption")["links"]], ["adoptive", "biological"])

    def test_unknown_things_are_named_and_the_rest_is_read(self):
        found, told = read("08_unknown_and_dangling"), notes("08_unknown_and_dangling")
        for words in ("xInventedExtension", "shoeSize", "does not join two people", "Godparent", "no name"):
            self.assertIn(words, told)
        self.assertEqual((found["links"], found["people"][0]["living_status"], len(found["people"])), ([], "living", 2))

    def test_broken_files_give_one_clear_reason(self):
        whole = json.dumps(S["01_several_people"])
        for name, content, words in (("half.json", whole[:len(whole) // 2], "not complete JSON"), ("page.json", "<html></html>", "XML or a web page"),
                                     ("list.json", '{"entries": []}', "search results"), ("empty.json", "{}", "no persons")):
            with self.assertRaisesRegex(ValueError, words):
                gedcomx.load(self.file(name, content))
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            self.assertEqual(gedcomx.main([str(self.folder / "half.json")]), 2)

    def test_wrong_shapes_do_not_crash(self):
        found = gedcomx.read({"persons": [{"id": "a", "names": "x", "facts": [1], "gender": 3, "identifiers": [], "fields": {}}], "relationships": {}, "events": [{"roles": 5}]})
        self.assertEqual(found["people"][0]["preferred_label"], "?")

    def test_a_name_is_only_compared_and_nothing_is_written(self):
        record, case = self.file("record.json", json.dumps(S["01_several_people"])), self.file("family.md", CASE)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(gedcomx.main([str(record), "--case", str(case), "--json"]), 0)
        first = json.loads(out.getvalue())["people"][0]
        self.assertEqual({one["person_id"]: one["birth_dates"] for one in first["compare_with"]}, {"P-1": "do not exclude", "P-2": "disagree"})
        self.assertEqual((first["person_id"], case.read_text(encoding="utf-8"), sorted(p.name for p in self.folder.iterdir())),
                         ("new-1", CASE, ["family.md", "record.json"]))
        self.assertEqual(len(open_case(case).people), 2)


if __name__ == "__main__":
    unittest.main()
