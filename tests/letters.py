"""Cyrillic test data written in Latin letters, because this repository is in English only.

cyr("P-1,~Anna Lesnaya~,living") turns the part between the tildes into Cyrillic. An underscore separates two
letters that would otherwise be read as one: "t_s".
"""
import re

PAIRS = {"a": 0x430, "b": 0x431, "v": 0x432, "g": 0x433, "d": 0x434, "e": 0x435, "zh": 0x436, "z": 0x437, "i": 0x438,
         "j": 0x439, "k": 0x43a, "l": 0x43b, "m": 0x43c, "n": 0x43d, "o": 0x43e, "p": 0x43f, "r": 0x440, "s": 0x441,
         "t": 0x442, "u": 0x443, "f": 0x444, "kh": 0x445, "ts": 0x446, "ch": 0x447, "sh": 0x448, "shh": 0x449,
         "#": 0x44a, "y": 0x44b, "^": 0x44c, "e^": 0x44d, "yu": 0x44e, "ya": 0x44f, "yo": 0x451,
         "ie": 0x463}  # the last one is yat, a letter dropped in 1918
LETTER = re.compile("|".join(map(re.escape, sorted(PAIRS, key=len, reverse=True))) + "|_", re.I)


def one(match):
    text = match[0]
    if text == "_":
        return ""
    letter = chr(PAIRS[text.lower()])
    return letter.upper() if text[0].isupper() else letter


def cyr(text):
    return re.sub("~([^~]*)~", lambda run: LETTER.sub(one, run[1]), text)
