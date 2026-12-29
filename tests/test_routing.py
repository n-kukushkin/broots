"""Which archive: the right row, and an honest "not known"."""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from broots import routing, start

ROWS = routing.rows()


def ids(data, *keys):
    return [one["id"] for key in keys or ("fits",) for one in data[key]]


class RoutingTest(unittest.TestCase):
    def test_the_rows_are_whole(self):
        self.assertEqual([], routing.problems(ROWS, routing.catalogue()))
        self.assertTrue(routing.problems([{**ROWS[0], "from": "about 1886", "basis": []}]))

    def test_place_time_event_and_religion_choose_the_row(self):
        for place, date, event, religion, right in (
                ("Buenos Aires province", "1950", "birth", "", "ar-ba-prov-civil"), ("Trentino", "1900", "birth", "Catholic", "it-trentino-parish"),
                ("Strasbourg, Alsace", "1890", "marriage", "", "fr-alsace-german"), ("Strasbourg", "1860", "birth", "", "fr-alsace-french-1793"),
                ("a town in the province of Posen", "1875", "birth", "", "pl-posen-civil"), ("K\u00f6nigsberg, Prussia", "1880", "birth", "", "ru-koenigsberg-civil"),
                ("Nakhchivan", "1900", "birth", "Shia", "az-nakhchivan-muslim"), ("village in Baku governorate", "1880", "marriage", "Muslim", "az-baku-gov-muslim")):
            with self.subTest(place=place, date=date):
                self.assertEqual([right], ids(routing.route(place, date, event, religion)))

    def test_an_unknown_border_confirms_nothing(self):
        for place, date, event, religion, right in (
                ("Baku, Azerbaijan", "1650", "birth", "", "az-baku-civil-to-1939"), ("Baku, Azerbaijan", "1938", "birth", "", "az-baku-civil-to-1939"),
                ("Buenos Aires city", "1884", "birth", "Catholic", "ar-ba-city-church"), ("Vicenza, Veneto, Italy", "1650", "death", "Catholic", "it-veneto-parish"),
                ("Veneto", "1872", "birth", "", "it-veneto-civil"), ("Spaniards abroad", "2020", "birth", "", "es-consular")):
            with self.subTest(place=place, date=date):
                data = routing.route(place, date, event, religion)
                self.assertEqual([], [one for one in ids(data) if one == right])
                self.assertEqual(["open"], [one["time"] for one in data["maybe"] if one["id"] == right])
                self.assertIn("is not known", routing.shown(data, {}))

    def test_no_row_of_any_country_is_sure_beyond_what_it_knows(self):
        """Every row, asked for every quarter of a century: a sure answer lies between two known borders."""
        sure = 0
        for row in (row for row in ROWS if not row["caution"]):
            for year in range(1500, 2027, 25):
                for one in routing.route(f"{row['names'][0]}, {row['country']}", str(year), row["events"][0], "" if row["religion"] == "any" else row["religion"])["fits"]:
                    sure += 1
                    self.assertTrue(one["from"] and one["to"], one["id"])
                    self.assertTrue(int(one["from"][:4]) <= year and (one["to"] == "now" or year <= int(one["to"][:4])), one["id"])
        self.assertGreater(sure, 20)
        self.assertTrue(any("works today" in line for line in routing.problems([{**ROWS[0], "to": "now"}])))

    def test_what_is_not_known_is_not_an_answer(self):
        tabriz = routing.route("Tabriz, Iran", "1920", "birth")
        self.assertEqual(([], ["ir-tabriz"], ["ir-south-of-aras"]), (ids(tabriz), ids(tabriz, "maybe"), ids(tabriz, "cautions")))
        province = routing.route("Rosario, Santa Fe, Argentina", "1890", "birth")
        self.assertEqual(([], ["ar-other-provinces-civil"]), (ids(province), ids(province, "maybe")))
        text = routing.shown(routing.route("Nakhchivan", "1900", "birth", "Muslim"), {})
        self.assertIn("NOT KNOWN", text)
        self.assertNotIn("where it is now: State Historical Archive", text)

    def test_an_unknown_place_is_said_to_be_unknown(self):
        data = routing.route("Bergen, Norway", "1850", "birth")
        self.assertFalse(data["place_known"])
        self.assertIn("says nothing about whether records exist", routing.shown(data, {}))

    def test_a_country_does_not_answer_for_its_regions(self):
        south = routing.route("Castellaneta, Italy", "1840", "birth")
        self.assertEqual(([], ["it-most-civil"]), (ids(south), ids(south, "outside")))
        self.assertTrue(any("Naples" in place for place in south["depends_on_region"]))
        self.assertNotIn("it-most-civil", ids(routing.route("Rome, Italy", "1868", "birth"), "fits", "maybe", "outside"))

    def test_only_the_country_is_never_a_sure_answer(self):
        for place, date, strange in (("Zara, Dalmatia, Italy", "1930", ["Zara", "Dalmatia"]), ("Trento, Italy", "1890", ["Trento"]), ("Breslau, Silesia, Germany", "1880", ["Breslau", "Silesia"]),
                                     ("Haderslev, Schleswig, Germany", "1880", ["Haderslev", "Schleswig"]), ("Santa Isabel, Fernando Poo, Spain", "1950", ["Santa Isabel", "Fernando Poo"]), ("Spain", "1865", [])):
            data = routing.route(place, date, "birth", "Catholic")
            self.assertEqual(([], strange), (data["fits"], data["not_recognised"]), place)
            self.assertTrue(data["maybe"] or data["outside"])
            self.assertNotIn("LOOK HERE", routing.shown(data, {}))
        self.assertIn("not Zara or Dalmatia", routing.shown(routing.route("Zara, Dalmatia, Italy", "1930", "birth"), {}))
        self.assertEqual(["es-parish-before-1871"], ids(routing.route("Spain", "1865", "baptism", "Catholic"), "maybe"))

    def test_a_name_inside_a_longer_name(self):
        both = routing.route("Buenos Aires", "1890", "birth")
        self.assertEqual({"ar-ba-city-civil", "ar-ba-prov-civil"}, set(ids(both, "fits", "maybe")))
        self.assertTrue(any(ask.startswith("which of these") for ask in both["ask"]))
        self.assertEqual(["ar-ba-prov-civil"], ids(routing.route("Buenos Aires province", "1890", "birth")))
        self.assertFalse(routing.route("Romeo, Michigan", "1890")["place_known"])

    def test_a_year_on_the_border_gives_both(self):
        data = routing.route("Buenos Aires city", "1886", "birth", "Catholic")
        self.assertEqual({"ar-ba-city-church", "ar-ba-city-civil"}, set(ids(data, "maybe")))
        self.assertEqual(["ar-ba-city-civil"], ids(routing.route("Buenos Aires city", "3 September 1886", "birth", "Catholic"), "maybe"))

    def test_another_religion_and_missing_answers(self):
        self.assertEqual([], ids(routing.route("Baku governorate", "1880", "birth", "Lutheran"), "fits", "maybe", "outside"))
        data = routing.route("Veneto", "1850", "birth")
        self.assertEqual(([], ["it-veneto-parish"]), (ids(data), ids(data, "maybe")))
        self.assertIn("the religion of the family", data["ask"])
        self.assertEqual(["the year", "the event: birth, marriage, death"], routing.route("Trentino", religion="Catholic")["ask"])
        self.assertTrue(routing.route("Veneto", "1890", "birth")["church_too"])

    def test_command_from_a_family_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = start.write_new(Path(tmp) / "family", start.family_files())
            done = subprocess.run([sys.executable, "run.py", "where", "Trentino", "--date", "1900", "--json"], cwd=folder, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual("it-trentino-parish", (json.loads(done.stdout)["maybe"] or [{}])[0].get("id"), done.stderr)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            routing.main(["Trentino", "--date", "1900", "--event", "birth", "--religion", "catholic"])
        self.assertIn("natitrentino", out.getvalue())


if __name__ == "__main__":
    unittest.main()
