"""Drawings of the family book: the tree, the fan of ancestors, the map of moves, lives in time, the family in figures.

Every function takes a case that is already filtered for living people and returns a piece of the page. Nothing is
loaded from outside. A link that is not proven is dashed everywhere, and so is everything that rests on it.
"""
import html
import json
import math
import re
from functools import lru_cache
from pathlib import Path

LINES = ("#a2472f", "#2f6f7e", "#6d7a2e", "#7a4b86")  # one colour for the family line of each grandparent
CARD, TALL, GAP, ROOM = 166, 62, 18, 80  # a card of the tree, the space beside it and the space for links below it


def esc(text):
    return html.escape(str(text), quote=True)


def year_of(text):
    match = re.search(r"(?<!\d)(\d{4})(?!\d)", text)
    return int(match.group(1)) if match else None


EXACT = re.compile(r"\d{4}|\d{4}-\d\d(?:-\d\d)?|\d{1,2}[./]\d{1,2}[./]\d{4}|\d{1,2}\.?\s+[^\W\d]+\.?\s+\d{4}|"
                   r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(?:\d{1,2},?\s+)?\d{4}", re.I)


def exact(text):
    """The year of a plain date. "about 1890", "c1890", "1890?" and "1890-1895" are not exact, in any language."""
    return year_of(text) if EXACT.fullmatch(text.strip()) else None


def brief(text):
    """The year of an exact date; otherwise the words of the record, such as "before 1888"."""
    return str(exact(text)) if exact(text) else cut(text, 18)


def short(born, died, unsure=(False, False)):
    """The years for a small space: "about 1860 – ?". A year that no document supports gets a question mark."""
    def one(text, doubt):
        return "?" if not year_of(text) else esc(brief(text)) + ("?" if doubt else "")
    return f"{one(born, unsure[0])} – {one(died, unsure[1])}" if year_of(born) or year_of(died) else ""


def cut(text, room):
    return text if len(text) <= room else text[:room - 1].rstrip() + "…"


def two_lines(name, room):
    """A name in one or two lines: the surnames go below."""
    words = name.split()
    if len(words) < 2:
        return [cut(name, room)]
    middle = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
    return [cut(" ".join(words[:middle]), room), cut(" ".join(words[middle:]), room)]


def family(case):
    """({child: [(parent, link)]}, {parent: [child]}, [(a, b, link) spouses])"""
    parents, children, couples = {}, {}, []
    for (kind, a, b), link in case.links.items():
        if kind == "spouse-of":
            couples.append((a, b, link))
        else:
            parents.setdefault(b, []).append((a, link))
            children.setdefault(a, []).append(b)
    return parents, children, couples


def levels(people, parents, children, couples):
    """The generation of each person, counted from the oldest. Spouses stand side by side."""
    level = {p: 0 for p in people}
    for _ in range(len(people) + 1):
        before = dict(level)
        for child, known in parents.items():
            level[child] = max([level[child], *(level[p] + 1 for p, _ in known)])
        for a, b, _ in couples:
            level[a] = level[b] = max(level[a], level[b])
        if level == before:
            break
        if max(level.values()) > len(people):  # somebody is their own ancestor: a mistake in the record
            return {p: min(n, len(people)) for p, n in before.items()}
    group = {p: {p} for p in people}
    for a, b, _ in couples:
        joined = group[a] | group[b]
        for p in joined:
            group[p] = joined
    for _ in range(len(people)):  # people who came in by marriage stand just above their children
        moved = False
        for p in people:
            low = [level[c] - 1 for one in group[p] for c in children.get(one, ())]
            if low and min(low) > level[p]:
                for one in group[p]:
                    level[one] = min(low)
                moved = True
        if not moved:
            break
    return level


def spread(wanted, widths):
    """Centres as near as possible to the wanted ones, in the given order and without overlaps."""
    offsets, total = [], 0
    for width in widths:
        offsets.append(total + width / 2)
        total += width
    blocks = []  # [mean, weight, how many]: neighbours that would overlap move together
    for want, offset in zip(wanted, offsets):
        blocks.append([want - offset, 1])
        while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
            mean, count = blocks.pop()
            last = blocks[-1]
            last[0], last[1] = (last[0] * last[1] + mean * count) / (last[1] + count), last[1] + count
    shifts = [mean for mean, count in blocks for _ in range(count)]
    return [shift + offset for shift, offset in zip(shifts, offsets)]


def layout(case):
    """{person: (centre x, generation)}: spouses together, everybody near their parents and children."""
    people = list(case.people)
    parents, children, couples = family(case)
    level = levels(people, parents, children, couples)
    ranks = {n: i for i, n in enumerate(sorted(set(level.values())))}
    level = {p: ranks[n] for p, n in level.items()}
    beside = {p: [] for p in people}
    pairs = [(a, b) for a, b, _ in couples] + [(known[0][0], known[1][0]) for known in parents.values() if len(known) == 2]
    for a, b in pairs:
        if level[a] == level[b] and b not in beside[a]:
            beside[a].append(b)
            beside[b].append(a)

    order, seen = [], set()

    def visit(p):  # one side of the family, then the person, then the other side
        stack = [(p, False)]
        while stack:
            one, ready = stack.pop()
            if ready:
                order.append(one)
                continue
            if one in seen:
                continue
            seen.add(one)
            known = [a for a, _ in parents.get(one, ()) if a not in seen]
            near = [q for q in beside[one] + children.get(one, []) if q not in seen]
            stack += [(q, False) for q in reversed(near)] + [(a, False) for a in reversed(known[1:])] + [(one, True)] + [(a, False) for a in known[:1]]

    for p in sorted(people, key=lambda p: -level[p]):
        visit(p)
    place = {p: i for i, p in enumerate(order)}
    rows = {}
    done = set()
    for p in order:  # units: a person with the spouses, the one with several in the middle
        if p in done:
            continue
        unit, queue = [], [p]
        while queue:
            one = queue.pop()
            if one not in done:
                done.add(one)
                unit.append(one)
                queue += beside[one]
        unit.sort(key=lambda one: place[one])
        if len(unit) > 2:
            hub = max(unit, key=lambda one: len(beside[one]))
            rest = [one for one in unit if one != hub]
            unit = rest[:len(rest) // 2] + [hub] + rest[len(rest) // 2:]
        rows.setdefault(level[p], []).append(unit)

    step = CARD + GAP
    x = {p: place[p] * step for p in people}

    def settle(row, near):
        def pull(p):
            around = [x[q] for q in near(p)]
            return sum(around) / len(around) if around else None

        def want(unit):
            pulls = [w for w in map(pull, unit) if w is not None]
            return sum(pulls) / len(pulls) if pulls else sum(x[p] for p in unit) / len(unit)

        for unit in row:  # the spouse whose parents stand further left stands on the left
            if len(unit) == 2:
                sides = [sum(x[a] for a, _ in parents[p]) / len(parents[p]) if p in parents else None for p in unit]
                if None not in sides and sides[0] > sides[1]:
                    unit.reverse()
        wanted = {id(unit): want(unit) for unit in row}
        row.sort(key=lambda unit: wanted[id(unit)])
        centres = spread([wanted[id(unit)] for unit in row], [len(unit) * step + GAP for unit in row])
        for unit, centre in zip(row, centres):
            for i, p in enumerate(unit):
                x[p] = centre + (i - (len(unit) - 1) / 2) * step

    def above(p):
        return [a for a, _ in parents.get(p, ())]

    def below(p):
        return children.get(p, ())

    for turn in range(16):
        for n in sorted(rows, reverse=bool(turn % 2)):
            settle(rows[n], (lambda p: below(p)) if turn % 2 else (lambda p: above(p)))
    for turn in range(8):
        for n in sorted(rows, reverse=bool(turn % 2)):
            settle(rows[n], lambda p: [*above(p), *below(p)])
    left = min(x.values()) if x else 0
    return {p: (x[p] - left + CARD / 2, level[p]) for p in people}


def curve(x1, y1, x2, y2):
    middle = (y1 + y2) / 2
    return f"M{x1:.0f} {y1:.0f}C{x1:.0f} {middle:.0f} {x2:.0f} {middle:.0f} {x2:.0f} {y2:.0f}"


def portraits(case):
    """{person: photograph that shows only this person}"""
    found = {}
    for aid in case.pictures:
        row = case.artifacts[aid]
        about = [p.strip() for p in re.split(r"[;,]", row.get("person_ids") or "") if p.strip()]
        if len(about) == 1 and re.search(r"photo", row.get("source_type") or "", re.I):
            found.setdefault(about[0], aid)
    return found


def tree(case, words, years):
    """Everybody in the book, generation by generation. Wide families scroll sideways."""
    spots = layout(case)
    faces, (parents, _, couples) = portraits(case), family(case)
    width = max(x for x, _ in spots.values()) + CARD / 2 + 2 * GAP
    height = (max(n for _, n in spots.values()) + 1) * (TALL + ROOM) - ROOM + 2 * GAP
    at = {p: (x + GAP, n * (TALL + ROOM) + GAP) for p, (x, n) in spots.items()}
    drawn = []

    def line(path, link, a, b, kind="up"):
        state = " open" if link["open"] else " other" if link["role"] else ""
        drawn.append(f'<path class="ln{state}" data-a="{esc(a)}" data-b="{esc(b)}" data-kind="{kind}" d="{path}"/>')

    united = {frozenset((a, b)) for a, b, _ in couples}
    for a, b, link in couples:
        (x1, y1), (x2, y2) = sorted((at[a], at[b]))
        side = abs(x2 - x1) < CARD + 2 * GAP
        line(f"M{x1 + CARD / 2:.0f} {y1 + TALL / 2:.0f}H{x2 - CARD / 2:.0f}" if side and y1 == y2 else
             f"M{x1:.0f} {y1 + TALL:.0f}C{x1:.0f} {y1 + TALL + 34:.0f} {x2:.0f} {y2 + TALL + 34:.0f} {x2:.0f} {y2 + TALL:.0f}", link, a, b, "pair")
    for child, known in parents.items():
        x, y = at[child]
        pair = len(known) == 2 and frozenset(p for p, _ in known) in united and at[known[0][0]][1] == at[known[1][0]][1]
        close = pair and abs(at[known[0][0]][0] - at[known[1][0]][0]) < CARD + 2 * GAP
        if close and not any(link["open"] or link["role"] for _, link in known):
            (xa, ya), (xb, _) = at[known[0][0]], at[known[1][0]]
            for p, link in known:
                line(curve((xa + xb) / 2, ya + TALL / 2, x, y), link, p, child)
        else:
            for p, link in known:
                line(curve(at[p][0], at[p][1] + TALL, x, y), link, p, child)
    for p, (x, y) in at.items():
        name, lived = case.name(p), years(p)
        picture = p in faces
        room = 14 if picture else 20
        text = x - CARD / 2 + (58 if picture else 14)
        lines = two_lines(name, room) if len(name) > room else [name]
        top = y + (TALL - 17 * len(lines) - (15 if lived else 0)) / 2 + 13
        drawn.append(f'<a href="#p-{esc(p)}" class="card" data-card="{esc(p)}"><rect x="{x - CARD / 2:.0f}" y="{y:.0f}" width="{CARD}" height="{TALL}" rx="9"/>'
                     + (f'<image data-face="{esc(faces[p])}" x="{x - CARD / 2 + 8:.0f}" y="{y + 9:.0f}" width="44" height="44" preserveAspectRatio="xMidYMin slice"/>' if picture else "")
                     + "".join(f'<text class="nm" x="{text:.0f}" y="{top + i * 17:.0f}">{esc(part)}</text>' for i, part in enumerate(lines))
                     + (f'<text class="yr" x="{text:.0f}" y="{top + len(lines) * 17 - 1:.0f}">{lived}</text>' if lived else "") + "</a>")
    unsure = any(link["open"] for link in case.links.values())
    key = f'<p class="soft key"><svg width="38" height="8" aria-hidden="true"><path class="ln open" d="M1 4H37"/></svg> {words["dashed"]}</p>' if unsure else ""
    if any(link["role"] and not link["open"] for link in case.links.values()):
        key += f'<p class="soft key"><svg width="38" height="8" aria-hidden="true"><path class="ln other" d="M1 4H37"/></svg> {words["dotted"]}</p>'
    return (f'<div class="scroll" tabindex="0" role="group" aria-label="{words["tree"]}"><svg class="tree" viewBox="0 0 {width:.0f} {height:.0f}" '
            f'style="--w:{width:.0f}px">{"".join(drawn)}</svg></div>{key}')


def ancestors(parents, root, deep=6):
    """{number: (person, doubtful)}: 1 is the root, 2 and 3 the parents, 4 to 7 the grandparents."""
    found, queue = {1: (root, False)}, [1]
    while queue:
        n = queue.pop(0)
        person, doubt = found[n]
        blood = sorted(((p, link) for p, link in parents.get(person, ()) if not link["role"]), key=lambda one: one[1]["open"])[:2]
        # The order of the record, not the order of certainty, decides who stands on the left.
        listed = [p for p, _ in parents.get(person, ())]
        for i, (p, link) in enumerate(sorted(blood, key=lambda one: listed.index(one[0]))):
            if n < 2 ** deep:
                found[2 * n + i] = (p, doubt or link["open"])
                queue.append(2 * n + i)
    return found


def fan(case, root, years):
    """Half a circle of ancestors around one person. A pale field is an ancestor nobody has found yet."""
    known = ancestors(family(case)[0], root)
    depth = max(n.bit_length() for n in known) - 1
    if depth < 2:
        return ""
    inner, ring = 92, [118, 118, 118, 104, 84, 70][:depth]
    edge = [inner]
    for width in ring:
        edge.append(edge[-1] + width)
    size, middle = edge[-1] + 6, edge[-1] + 6
    out = []

    def point(r, turn):
        return f"{middle + r * math.cos(turn):.1f} {size - r * math.sin(turn):.1f}"

    for g in range(1, depth + 1):
        for i in range(2 ** g):
            n, a, b = 2 ** g + i, math.pi * (1 - i / 2 ** g), math.pi * (1 - (i + 1) / 2 ** g)
            r1, r2 = edge[g - 1], edge[g]
            shape = f"M{point(r1, a)}L{point(r2, a)}A{r2} {r2} 0 0 1 {point(r2, b)}L{point(r1, b)}A{r1} {r1} 0 0 0 {point(r1, a)}Z"
            if n not in known:
                if n // 2 in known:
                    out.append(f'<path class="gap" d="{shape}"/>')
                continue
            person, doubt = known[n]
            first = n
            while first > 7:
                first //= 2
            colour = LINES[first - 4] if first >= 4 else ("#8a5a3c", "#4f6b4a")[first - 2]
            turn, r, degrees = (a + b) / 2, (r1 + r2) / 2, math.degrees((a + b) / 2)
            name, lived = case.name(person), years(person)
            arc = r * (a - b)
            if arc > 96:
                room = int(min(arc, 230) / 7.4)
                lines = two_lines(name, room) if len(name) > room else [name]
                spin = 90 - degrees
            else:
                lines, spin = [cut(name, int((r2 - r1) / 6.6))] if arc < 34 else two_lines(name, int((r2 - r1) / 6.6)), -degrees if degrees <= 90 else 180 - degrees
            rows = [(part, "nm") for part in lines] + ([(lived, "yr")] if lived and (arc > 96 or arc > 44) else [])
            px, py = point(r, turn).split()
            shift = -(len(rows) - 1) * 7.5 + 4.5
            text = "".join(f'<text class="{kind}" y="{shift + k * 15:.1f}">{part if kind == "yr" else esc(part)}</text>' for k, (part, kind) in enumerate(rows))
            label = f"{esc(name)} {lived}".strip()
            out.append(f'<a href="#p-{esc(person)}" class="{"part open" if doubt else "part"}" aria-label="{label}" style="--c:{colour}"><path d="{shape}"/>'
                       f'<g transform="translate({px} {py}) rotate({spin:.1f})">{text}</g></a>')
    lines = two_lines(case.name(root), 17)
    lived = years(root)
    label = f"{esc(case.name(root))} {lived}".strip()
    out.append(f'<a href="#p-{esc(root)}" class="centre" aria-label="{label}"><path d="M{middle - inner + 5} {size}A{inner - 5} {inner - 5} 0 0 1 {middle + inner - 5} {size}Z"/>'
               + "".join(f'<text class="nm" x="{middle}" y="{size - 42 + 17 * i}">{esc(part)}</text>' for i, part in enumerate(lines))
               + f'<text class="yr" x="{middle}" y="{size - 42 + 17 * len(lines)}">{lived}</text></a>')
    return f'<svg class="fan" viewBox="0 0 {2 * middle} {size + 4}">{"".join(out)}</svg>'


def fans(case, words, years, most=8):
    """A fan for each person with grandparents in the book, the deepest one first."""
    parents = family(case)[0]
    ranked = sorted(case.people, key=lambda p: (-len(ancestors(parents, p)), list(case.people).index(p)))
    drawn = [(p, picture) for p in ranked[:most] if (picture := fan(case, p, years))]
    if not drawn:
        return ""
    pick = "".join(f'<option value="{esc(p)}">{esc(case.name(p))}</option>' for p, _ in drawn)
    chosen = f'<label class="pick screen">{words["centre"]}<select id="centre">{pick}</select></label>' if len(drawn) > 1 else ""
    return chosen + "".join(f'<div class="scroll fanbox{"" if i else " on"}" data-fan="{esc(p)}" tabindex="0" '
                            f'role="group" aria-label="{esc(words["centre"])} {esc(case.name(p))}">{picture}</div>'
                            for i, (p, picture) in enumerate(drawn))


# ---- places ----

@lru_cache(maxsize=1)
def land():
    return json.loads((Path(__file__).parent / "land.json").read_text(encoding="utf-8"))["land"]


def moves(case):
    """{person: [(year or None, place, open)]}: where the record says that somebody was, in the order of time."""
    found = {}
    for row in case.events:
        year = year_of(row["date"])
        found.setdefault(row["person_id"], []).append((year, row["place"], row["open"], row["event_type"], brief(row["date"])))
    order = {"born": 0, "lived": 1, "died": 2}
    for steps in found.values():
        steps.sort(key=lambda one: (order[one[3]] if one[0] is None or one[3] != "lived" else 1, one[0] or 0))
        steps[:] = [one for i, one in enumerate(steps) if not i or one[1] != steps[i - 1][1]]
    return found


def distance(a, b):
    """Kilometres in a straight line over the globe."""
    y1, x1, y2, x2 = map(math.radians, (*a, *b))
    h = math.sin((y2 - y1) / 2) ** 2 + math.cos(y1) * math.cos(y2) * math.sin((x2 - x1) / 2) ** 2
    return 2 * 6371 * math.asin(min(1, math.sqrt(h)))


def world_map(case, words, plain=False):
    """Places and moves on a map of the coasts. Not for finding a village: the coast is drawn roughly."""
    steps = moves(case)
    used = sorted({one[1] for walk in steps.values() for one in walk})
    if len(used) < 2:
        return ""
    where = {name: case.places[name] for name in used}
    # Cut the globe in the widest empty gap, so that a move over the Pacific does not run around the world.
    longs = sorted({x for _, x in where.values()})
    gaps = [(b - a, b) for a, b in zip(longs, longs[1:] + [longs[0] + 360])]
    west = max(gaps)[1]
    west = west - 360 if west > 180 else west

    def flat(lat, lon):
        lon = west + (lon - west) % 360 if (lon - west) % 360 < 359.9999 else west
        lat = max(-80, min(80, lat))
        return lon, math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))

    spots = {name: flat(*at) for name, at in where.items()}
    xs, ys = [x for x, _ in spots.values()], [y for _, y in spots.values()]
    wide, tall = max(xs) - min(xs), max(ys) - min(ys)
    pad = max(wide, tall, 1.2) * .13 + .3
    box_w, box_h = wide + 2 * pad, tall + 2 * pad
    if box_w / box_h < 1.6:
        box_w = box_h * 1.6
    if box_w / box_h > 2.1:
        box_h = box_w / 2.1
    left, top = (min(xs) + max(xs)) / 2 - box_w / 2, (min(ys) + max(ys)) / 2 + box_h / 2
    scale = 1000 / box_w
    height = box_h * scale

    def pixel(x, y):
        return (x - left) * scale, (top - y) * scale

    ground = []
    for polygon in land():
        for turn in (-360, 0, 360):
            if not (min(x for x, _ in polygon) + turn < left + box_w and max(x for x, _ in polygon) + turn > left):
                continue
            points = [pixel(x + turn, math.degrees(math.log(math.tan(math.pi / 4 + math.radians(max(-84, min(84, y))) / 2)))) for x, y in polygon]
            if min(y for _, y in points) < height and max(y for _, y in points) > 0:
                line = []
                for x, y in points:
                    spot = f"{max(-900, min(1900, x)):.0f} {max(-900, min(height + 900, y)):.0f}"
                    if line[-1:] != [spot]:
                        line.append(spot)
                ground.append("M" + "L".join(line) + "Z")
    paths, seen = [], {}
    for person, walk in steps.items():
        for one, two in zip(walk, walk[1:]):
            (x1, y1), (x2, y2) = pixel(*spots[one[1]]), pixel(*spots[two[1]])
            times = seen[one[1], two[1]] = seen.get((one[1], two[1]), 0) + 1
            far = math.hypot(x2 - x1, y2 - y1)
            bend = (.16 + .055 * (times - 1)) * (1 if x2 >= x1 else -1)
            cx, cy = (x1 + x2) / 2 + (y2 - y1) * bend, (y1 + y2) / 2 - (x2 - x1) * bend
            state = " open" if one[2] or two[2] else ""
            when, told = two[0] or one[0] or "", two[4] or one[4]
            tip = f"{case.name(person)}: {one[1]} → {two[1]}{f', {told}' if told else ''}"
            paths.append(f'<a href="#p-{esc(person)}" class="move{state}" data-who="{esc(person)}" data-year="{when}" style="--l:{far * (1.1 + 3 * bend * bend):.0f}">'
                         f'<title>{esc(tip)}</title><path d="M{x1:.0f} {y1:.0f}Q{cx:.0f} {cy:.0f} {x2:.0f} {y2:.0f}"/>'
                         + (f'<path class="tip" d="{arrow(cx, cy, x2, y2)}"/>' if far > 60 else "") + "</a>")
    marks, taken = [], [(px - 7, py - 7, px + 7, py + 7) for px, py in (pixel(*spot) for spot in spots.values())]
    people = {name: [] for name in used}
    for person, walk in steps.items():
        for _, name, *_ in walk:
            if person not in people[name]:
                people[name].append(person)
    for name in sorted(used, key=lambda n: -len(people[n])):
        x, y = pixel(*spots[name])
        size, long = 5 + min(len(people[name]), 9), len(name) * 8.6
        for dx, dy, anchor in ((size + 5, 5, "start"), (-size - 5, 5, "end"), (0, -size - 7, "middle"), (0, size + 18, "middle"),
                               (size + 5, 24, "start"), (size + 5, -14, "start"), (-size - 5, 24, "end"), (-size - 5, -14, "end")):
            start = x + dx - (0 if anchor == "start" else long if anchor == "end" else long / 2)
            box = (start, y + dy - 14, start + long, y + dy + 4)
            if box[0] > 2 and box[2] < 998 and box[1] > 0 and box[3] < height and not any(
                    box[0] < t[2] and box[2] > t[0] and box[1] < t[3] and box[3] > t[1] for t in taken):
                break
        else:
            dx, dy, anchor = size + 5, 5, "start"
            box = (x + dx, y + dy - 14, x + dx + long, y + dy + 4)
        taken.append(box)
        marks.append(f'<g class="place" data-who="{esc(" ".join(people[name]))}"><circle cx="{x:.0f}" cy="{y:.0f}" r="{size}"/>'
                     f'<text x="{x + dx:.0f}" y="{y + dy:.0f}" text-anchor="{anchor}">{esc(name)}</text></g>')
    dates = sorted({int(y) for y in re.findall(r'data-year="(\d+)"', "".join(paths))})
    who = "".join(f'<option value="{esc(p)}">{esc(case.name(p))}</option>' for p, walk in steps.items() if len(walk) > 1)
    tools = (f'<div class="tools screen" hidden><label>{words["whose"]}<select id="mover"><option value="">{words["everybody"]}</option>{who}</select></label>'
             + (f'<label>{words["until"]} <output id="when">{dates[-1]}</output><input type="range" id="until" min="{dates[0] - 1}" max="{dates[-1]}" value="{dates[-1]}"></label>'
                f'<button type="button" id="play">{words["play"]}</button>' if len(dates) > 1 else "") + "</div>") if who else ""
    drawing = (f'<div class="scroll"><svg class="map" viewBox="0 0 1000 {height:.0f}" role="group" aria-label="{words["map"]}">'
               f'<rect class="sea" width="1000" height="{height:.0f}"/><path class="land" d="{"".join(ground)}"/>{"".join(paths)}{"".join(marks)}</svg></div>')
    if plain:  # inside a chapter: the drawing alone
        return drawing
    rows = "".join(f'<li data-who="{esc(p)}"><a href="#p-{esc(p)}">{esc(case.name(p))}</a>: '
                   + " → ".join(esc(name) + (f' <span class="soft">{esc(told)}</span>' if told else "") + (f' <span class="word">({words["possibly"]})</span>' if doubt else "")
                                for _, name, doubt, _, told in walk) + "</li>" for p, walk in steps.items() if len(walk) > 1)
    return f'{tools}{drawing}<p class="soft">{words["map_note"]}</p><h3>{words["moves"]}</h3><ul class="moves">{rows}</ul>'


def arrow(cx, cy, x, y):
    turn = math.atan2(y - cy, x - cx)
    x, y = x - 9 * math.cos(turn), y - 9 * math.sin(turn)
    points = [(x - 11 * math.cos(turn + side), y - 11 * math.sin(turn + side)) for side in (.42, -.42)]
    return f"M{points[0][0]:.1f} {points[0][1]:.1f}L{x:.1f} {y:.1f}L{points[1][0]:.1f} {points[1][1]:.1f}"


# ---- time ----

def lifelines(case, words):
    """One bar for each life. The end fades where the record gives no year."""
    lives = []
    for p, row in case.people.items():
        born, died = (row.get("birth_estimate") or "").strip(), (row.get("death_estimate") or "").strip()
        if year_of(born):
            lives.append((year_of(born), year_of(died), exact(born) is None or (p, "birth") in case.unsure,
                          bool(died) and (exact(died) is None or (p, "death") in case.unsure), p))
    if len(lives) < 2:
        return ""
    lives.sort(key=lambda one: one[:1])
    marks = {}
    for aid, row in case.artifacts.items():
        years = set(re.findall(r"(?<!\d)\d{4}(?!\d)", row.get("record_date") or ""))
        year = int(years.pop()) if len(years) == 1 else None  # a register of many years has no place on the line
        for p in re.split(r"[;,]\s*", row.get("person_ids") or ""):
            if year:
                marks.setdefault(p.strip(), []).append((year, aid))
    first = min(one[0] for one in lives) // 10 * 10
    last = -(-max([one[1] or one[0] + 30 for one in lives]) // 10) * 10
    last = max(last, first + 10)
    side, high = 190, 30
    scale = (1000 - side - 20) / (last - first)

    def at(year):
        return side + (min(max(year, first), last) - first) * scale

    step = 10 if last - first <= 130 else 20 if last - first <= 260 else 50
    height = len(lives) * high + 34
    out = [f'<path class="grid" d="M{at(y):.0f} 22V{height}"/><text class="yr" x="{at(y):.0f}" y="14" text-anchor="middle">{y}</text>' for y in range(first, last + 1, step)]
    for i, (born, died, about, unsure, p) in enumerate(lives):
        y, end = 30 + i * high, at(died) if died else at(min(born + 30, last))
        out.append(f'<a href="#p-{esc(p)}" class="life" data-who="{esc(p)}"><text class="nm" x="{side - 10}" y="{y + 15}" text-anchor="end">{esc(cut(case.name(p), 24))}</text>'
                   f'<rect class="{"bar" if died else "bar fade"}" x="{at(born):.0f}" y="{y + 3}" width="{max(end - at(born), 3):.0f}" height="16" rx="8"/>'
                   + (f'<path class="blur" d="M{at(born):.0f} {y + 1}v20"/>' if about else "") + (f'<path class="blur" d="M{end:.0f} {y + 1}v20"/>' if unsure else "") + "</a>")
        out += [f'<a href="#d-{esc(aid)}" class="mark" data-who="{esc(p)}"><title>{esc((case.artifacts[aid].get("source_title") or aid) + ", " + str(year))}</title>'
                f'<circle cx="{at(year):.0f}" cy="{y + 11}" r="4.5"/></a>' for year, aid in marks.get(p, ()) if first <= year <= last]
    return (f'<div class="scroll"><svg class="lives" viewBox="0 0 1000 {height}" role="group" aria-label="{words["lives"]}">{"".join(out)}</svg></div>'
            f'<p class="soft">{words["lives_note"]}</p>')


# ---- figures ----

def figures(case, words, is_memory):
    """[(number, what it counts, address or "")]: only what the record itself supports."""
    parents, children, couples = family(case)
    level = levels(list(case.people), parents, children, couples)
    linked = {p for key in case.links for p in key[1:]}
    papers = [aid for aid, row in case.artifacts.items() if not is_memory(row)]
    steps = moves(case)
    found = [(len(case.people), words["n_people"], "#people"),
             (len({level[p] for p in linked}) if linked else 0, words["n_generations"], "#tree"),
             (len({one[1] for walk in steps.values() for one in walk}), words["n_places"], "#map"),
             (sum(not (row.get("source_type") or "").casefold().startswith("background") for row in case.artifacts.values()), words["n_sources"], "#documents"),
             (len(case.artifacts) - len(papers), words["n_memories"], "#memories")]
    return [(f"{n:,}", text, address) for n, text, address in found if n > 1]


def facts(case, words):
    """Longer findings for the page of figures: [(number, sentence with links)]"""
    def link(p):
        return f'<a href="#p-{esc(p)}">{esc(case.name(p))}</a>'

    parents, children, _ = family(case)
    out = []
    ages = [(died - born, p) for p, row in case.people.items()
            if (born := exact((row.get("birth_estimate") or "").strip())) and (died := exact((row.get("death_estimate") or "").strip())) and died >= born
            and not {(p, "birth"), (p, "death")} & case.unsure]
    if len(ages) > 2:
        # Without the days of the year an age may be one year less.
        age, p = max(ages)
        out.append((words["about_n"].format(age), words["f_oldest"].format(link(p))))
    walks = [(sum(distance(case.places[a[1]], case.places[b[1]]) for a, b in zip(walk, walk[1:])), p) for p, walk in moves(case).items()
             if not any(one[2] for one in walk)]
    if walks and max(walks)[0] >= 10:
        far, p = max(walks)
        out.append((words["km"].format(f"{round(far, -2 if far >= 1000 else 0):,.0f}"), words["f_far"].format(link(p))))
        total = sum(far for far, _ in walks)
        if len([1 for far, _ in walks if far >= 10]) > 1:
            out.append((words["km"].format(f"{round(total, -2 if total >= 1000 else 0):,.0f}"), words["f_total"]))
    most = max(((len(set(kids)), p) for p, kids in children.items()), default=(0, ""))
    if most[0] > 2:
        out.append((most[0], words["f_children"].format(link(most[1]))))
    given = {}
    for p in case.people:
        given.setdefault(case.name(p).split()[0], []).append(p)
    name, bearers = max(given.items(), key=lambda one: len(one[1]))
    if len(bearers) > 1:
        out.append((f"{len(bearers)} ×", words["f_name"].format(esc(name), ", ".join(map(link, bearers)))))
    links = [link_ for (kind, _, _), link_ in case.links.items() if kind == "parent-of"]
    if links:
        out.append((f"{sum(not one['open'] for one in links)} / {len(links)}", words["f_links"]))
    return out
