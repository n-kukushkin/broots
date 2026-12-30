"""Finding a name in a text, however it is written. A living person must not slip into a book."""
import html
import re
import unicodedata
from functools import lru_cache

# Family papers may be in Russian. Its letters are written as codes: the repository is in English only.
VOWELS = "\u0430\u0435\u0438\u043e\u0443\u044b\u044d\u044e\u044f\u044caeiouy"
PATRONYMIC = re.compile(r".+(\u043e\u0432\u0438\u0447|\u0435\u0432\u0438\u0447|\u0438\u0447|\u043e\u0432\u043d\u0430|\u0435\u0432\u043d\u0430|\u0438\u0447\u043d\u0430|ovich|evich|yich|ovna|evna|ichna)")


# Words that join a given name with another surname of the same person, and so allow a longer gap.
# The Russian ones: by marriage, born, maiden, former, name, surname.
RENAMED = re.compile(r"\u0437\u0430\u043c\u0443\u0436.*|\u043c\u0443\u0436\u0443|\u0443\u0440\u043e\u0436\u0434.*|\u0440\u043e\u0436\u0434\u0435\u043d.*|\u0434\u0435\u0432\u0438\u0447.*|\u0431\u044b\u0432\u0448.*|nee|born|married|maiden|formerly|known|called|name|alias|aka|\u0438\u043c\u044f|\u0438\u043c\u0435\u043d\u0438|\u0444\u0430\u043c\u0438\u043b\u0438\u044f|\u0444\u0430\u043c\u0438\u043b\u0438\u0438|\u0436\u0435")


FIELD = "\x1f"  # divides the fields of a row when they are searched for names together


def fold(text):
    """Lower case without accents, apostrophes and invisible characters, so that yo equals ye and a soft hyphen disappears."""
    text = "".join(c for c in unicodedata.normalize("NFKD", re.sub("['\u2018\u2019\u02bc`]|(?<=\\w)[*]+(?=\\w)", "", html.unescape(text))) if unicodedata.category(c) not in ("Mn", "Cf")).casefold()
    return re.sub(r"(?<=\w)[-‐‑]\s+(?=\w)", "", text)  # a word broken at the end of a line


@lru_cache(maxsize=None)
def forms(word):
    """Pattern for the grammatical forms of a folded name, English or Russian: Anna, Anne, Annoy; Lesnaya, Lesnoy; Pavel, Pavlu."""
    base = word.rstrip(VOWELS)
    if len(base) < 2:
        return re.compile(re.escape(word[0]) + f"[{VOWELS}]+")
    if len(base) > 2 and base[-2] in "\u0435\u043e\u044f":
        base = re.escape(base[:-2]) + f"(?:{base[-2:]}|[\u044c\u0438]?{base[-1]})"
    return re.compile(base + f"[{VOWELS}]*(?:\u043c|\u043c\u0438|\u0445|\u0433\u043e|\u043c\u0443|e?s)?")


class Close(tuple):
    """A pair that counts only side by side. "Anne Abramovich" may be a second name and a surname, or a name and a patronymic
    that brothers share: "Gertrude Abramovich" must be found, "Lesnoy Sergey Ivanovich" is somebody else."""

    def __eq__(self, other):
        return isinstance(other, Close) and tuple.__eq__(self, other)

    def __hash__(self):
        return hash(("close", *self))


# Family names that a register may put first without a comma: Lesnaya Anna. The Russian endings are written as codes.
FAMILY_FIRST = re.compile(r".{2,}(?:\u043e\u0432\u0430?|\u0435\u0432\u0430?|\u0438\u043d\u0430?|\u044b\u043d\u0430?|\u0430\u044f|\u043e\u0438|\u0438\u0438|\u044b\u0438|\u044b\u0445|\u043a\u043e|\u0443\u043a|\u044e\u043a|ova?|eva?|aya|skiy|sky)")
ARTICLES = {"the", "a", "an", "la", "el", "il", "lo", "le", "l", "der", "die", "das", "o", "os", "as"}
TITLES = {"mr", "mrs", "ms", "miss", "dr", "sir", "lady"}


def name_words(name):
    words = re.findall(r"[^\W\d_]+", re.sub(r"[\u00ad\u200b-\u200f'\u2018\u2019\u02bc`]", "", unicodedata.normalize("NFC", name)))
    words = [fold(w) for w in [w for w in words if not w.islower()] or words]
    return [w for w in words if w not in TITLES] or words


def unnamed(name):
    """A card for somebody whose name nobody told: "? Mother of Olga", "The person who tells (name not told)", "La persona que cuenta"."""
    return name.lstrip().startswith("?") or "(name not told)" in name.casefold() or set(name_words(name)) <= ARTICLES


def name_pairs(name):
    """Pairs of words that together give a person away; a single word when the register has no more. Nothing for a card without a name."""
    if unnamed(name):
        return set()
    words = name_words(name)
    if len(words) < 2:
        return {(w, "") for w in words}
    before, _, after = name.partition(",")
    family, given = name_words(before), name_words(after)
    if len(family) == 1 and given:  # "Vance, Gertrude Anne": people write "Gertrude Anne Vance"
        return {(one, family[0]) for one in given} | (name_pairs(after) if len(given) > 1 else set())
    fathers = [i for i, w in enumerate(words) if i and PATRONYMIC.fullmatch(w)]
    if len(words) > 2 and fathers:  # the given name stands before the patronymic
        given = words[fathers[0] - 1]
        pairs = {(given, w) for i, w in enumerate(words) if i != fathers[0] - 1}
        if fathers[0] == len(words) - 1 and not words[-1].endswith(("\u043d\u0430", "na")):
            pairs |= {Close((w, words[-1])) for w in words[:-2]}
        return pairs
    pairs = {(a, b) for i, a in enumerate(words) for b in words[i + 1:]}
    if len(words) == 2 and FAMILY_FIRST.fullmatch(words[0]):
        pairs.add((words[1], words[0]))
    return pairs


@lru_cache(maxsize=None)
def pieces(word):
    """Every run of at least six letters in a word, and the word itself."""
    word = word[:80]
    return {word[a:b] for a in range(len(word)) for b in range(a + 6, len(word) + 1)} | {word}


def run_together(text, joined):
    """True if both names stand in an address or a handle without a gap: gertrudevance@example.com, @GertrudeVance."""
    for chunk in text.split():
        chunk = chunk.strip(".,:;!?()[]\"")
        if re.search(r"[@/:._\d-]|[^\W\d_][A-Z]", chunk) and any(not joined.isdisjoint(pieces(word)) for word in re.findall(r"[^\W\d_]+", fold(chunk))):
            return True
    return False


def mentions_anywhere(text, pairs):
    """True if both names of a pair stand anywhere in a short document, such as a form with one name in each line."""
    words = set(re.findall(r"[^\W\d_]+", fold(text)))
    return any(all(any(forms(name).fullmatch(word) for word in words) for name in pair if name) for pair in pairs)


def spelled_out(drawing, pairs):
    """True if the letters of both names of a pair stand in a drawing in order, whatever tags, spaces or lines divide them.
    Neighbouring words may form a short name by chance: then a harmless drawing is left out, and the program says so."""
    text = re.sub(r"<!--.*?-->|<!\[CDATA\[|\]\]>", "", drawing, flags=re.S)
    letters = "".join(re.findall(r"[^\W\d_]+", fold(re.sub(r"<[^>]*>", "", text))))
    return any(all(forms(name).search(letters) for name in pair if name) for pair in pairs)


def mentions(text, pairs):
    """The first pair found in the text, in any order and grammatical form."""
    aside = re.sub(r"\([^()]*\)", " ", text)  # "Lesnaya (Dubova) Anna"
    if aside != text:
        found = mentions(aside, pairs)
        if found:
            return found
    index = {}
    for pair in pairs:
        index.setdefault(pair[0][0], []).append(pair)
        if pair[1]:
            index.setdefault(pair[1][0], []).append((pair[1], pair[0], pair))
    for part in re.sub(r"(?<=\w)\.(?=[^\W\d_])", " ", fold(text)).split(FIELD):
        words, stops, commas = [], set(), set()
        for token in re.findall(r"[^\W\d_]+|[.,;!?|]", part):
            if token in TITLES:
                continue
            words.append(token) if token.isalpha() else (stops if token == "." else commas).add(len(words))
        for i, word in enumerate(words):
            candidates = index.get(word[0], ())
            if not any(forms(pair[0]).fullmatch(word) for pair in candidates):
                continue
            # "Anna Petrovna Lesnaya", "Anna, born Lesnaya", "Anna and Pyotr Lesnoy", "Lily Mary Jane Living"
            plain = not commas & {i + 1, i + 2, i + 3} or words[i + 1:i + 2] in (["and"], ["\u0438"])
            reach = next((5 for w in words[i + 1:i + 5] if RENAMED.fullmatch(w)), 3 if plain else 2)
            for pair in candidates:
                if not forms(pair[0]).fullmatch(word):
                    continue
                if not pair[1]:
                    return pair
                if isinstance(pair[-1], Close) and (i + 1 in stops or i + 1 not in commas):
                    near = []  # "Sergey Ivanovich Lesnoy" is a brother; "Abramovich, Gertrude" is she
                elif isinstance(pair, Close) or len(pair) == 3 and reach < 5:  # surname first: only side by side
                    near = words[i + 1:i + 2] if i + 1 not in stops else []
                else:
                    near = words[i + 1:i + 1 + reach]
                if any(forms(pair[1]).fullmatch(other) for other in near):
                    return pair[-1] if len(pair) == 3 else pair
    return None
