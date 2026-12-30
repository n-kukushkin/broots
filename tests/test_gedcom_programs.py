"""Synthetic GEDCOM 5.5.1 exchange cases. No exports or people from outside."""
import unittest

from broots import gedcom


def example(program, detail, media, note):
    return f"""0 HEAD
1 SOUR {program}
1 GEDC
2 VERS 5.5.1
2 FORM LINEAGE-LINKED
1 CHAR UTF-8
0 @I1@ INDI
1 NAME Rose /Briar/
2 TYPE birth
1 NAME Rose /Lark/
2 TYPE aka
{detail}
1 BIRT
2 DATE ABT 1880
2 PLAC South Field, Invented Land
3 MAP
4 LATI S10.125
4 LONG W44.250
2 SOUR @S1@
3 PAGE sheet 9
1 ADOP
2 DATE (during the winter fair)
2 FAMC @F1@
3 ADOP BOTH
1 FAMC @F1@
2 PEDI adopted
1 NOTE @N1@
{media}
0 @I2@ INDI
1 NAME Ash /Lark/
1 FAMS @F1@
0 @F1@ FAM
1 HUSB @I2@
1 CHIL @I1@
0 @N1@ NOTE {note}
1 CONT
1 CONT The last line.
0 @S1@ SOUR
1 TITL Parish book
1 REPO @R1@
2 CALN Shelf 17
0 @R1@ REPO
1 NAME Hill Archive
0 TRLR
"""


def content(nodes):
    return [(node.xref, node.tag, node.value, content(node.kids)) for node in nodes]


class ProgramsTest(unittest.TestCase):
    def round_trip(self, original, encoding):
        records, repairs = gedcom.read(original.replace("\n", "\r\n").encode(encoding))
        self.assertFalse(repairs)
        # Compare independent input as well: a field missed on both reads must fail.
        expected = original.replace("\n1 CONC ", "").replace("1 CHAR UNICODE", "1 CHAR UTF-8")
        written = gedcom.write(records)
        self.assertEqual(written.decode().replace("\n1 CONC ", ""), expected)
        again, repairs = gedcom.read(written)
        self.assertFalse(repairs)
        self.assertEqual(again[0].get("CHAR"), "UTF-8")
        self.assertEqual(content(again[1:]), content(records[1:]))
        self.assertEqual(len([n for n in again[1].kids if n.tag == "NAME"]), 2)
        self.assertEqual(again[1].first("ADOP").first("FAMC").get("ADOP"), "BOTH")
        self.assertEqual(again[1].first("BIRT").first("PLAC").first("MAP").get("LONG"), "W44.250")
        self.assertEqual(again[4].value.splitlines()[-2:], ["", "The last line."])

    def test_gramps_note_pointer_and_identity_attributes(self):
        text = example("Gramps", "2 _RUFNAME Rosie\n1 _UID X001\n1 _FSFTID A11-222",
                       "1 OBJE @M1@", "A long account of the fair. " * 14)
        text = text.replace("0 TRLR", "0 @M1@ OBJE\n1 FILE C:\\Photos\\Rose.jpg\n2 FORM jpg\n0 TRLR")
        self.round_trip(text, "utf-8")

    def test_rootsmagic_formatted_note_and_extra_details(self):
        text = example("RootsMagic", "1 _UID X002\n1 _EXAMPLE extra detail",
                       "1 OBJE\n2 FILE D:\\Family photos\\gate.png\n3 FORM png",
                       "A <b>formatted</b> note\n1 CONC  with a continuation.")
        self.round_trip(text, "utf-8-sig")

    def test_family_tree_maker_linked_media_and_unicode(self):
        text = example("FTM", "1 _EXAMPLE custom fact\n2 DATE BET 1890 AND 1895",
                       "1 OBJE\n2 FILE C:\\Tree Media\\caf\u00e9.tif\n3 FORM tif\n3 TITL The house",
                       "An old address: rose@@example.org")
        self.round_trip(text.replace("1 CHAR UTF-8", "1 CHAR UNICODE"), "utf-16")
