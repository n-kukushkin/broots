"""Stories in Markdown, turned into the few HTML tags the book knows. Nothing in a text can become code."""
import re

from .charts import esc


def inline(text, people, papers=(), chapters=()):
    """Emphasis and links to people, documents and chapters of the book. Every other link becomes plain text."""
    text = re.sub(r"!\[([^\[\]]*)\]\([^)]{0,2000}\)", r"\1", text)
    out, end = [], 0
    for match in re.finditer(r"\[([^\[\]]+)\]\(([^)]{0,2000})\)", text):
        target = match.group(2).strip().lstrip("#")
        out.append(esc(text[end:match.start()]))
        kind = "p" if target in people else "d" if target in papers else ""
        if target.startswith("chapter:") and target[8:] in chapters:
            kind, target = "c", target[8:]
        out.append(f'<a href="#{kind}-{esc(target)}">{esc(match.group(1))}</a>' if kind else esc(match.group(1)))
        end = match.end()
    text = "".join(out) + esc(text[end:])
    text = re.sub(r"\*\*(?=\S)([^*]{1,2000}(?:\*[^*]{1,500}\*[^*]{0,500})?)(?<=\S)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"(?<![\w*])\*(?=\S)([^*]{1,2000})(?<=\S)\*(?![\w*])", r"<em>\1</em>", text)


def markdown(text, people, papers=(), chapters=()):
    """The small part of Markdown that a story needs: headings, paragraphs, lists, quotations."""
    out, items, lines, quote = [], [], [], []
    numbered = False

    def shown(part):
        return inline(part, people, papers, chapters)

    def flush():
        if lines:
            out.append(f"<p>{shown(' '.join(lines))}</p>")
        if items:
            tag = "ol" if numbered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{shown(item)}</li>" for item in items) + f"</{tag}>")
        if quote:
            out.append("<blockquote>" + "".join(f"<p>{shown(part)}</p>" for part in " ".join(quote).split("\n") if part.strip()) + "</blockquote>")
        for one in (lines, items, quote):
            one.clear()

    for line in (raw.strip() for raw in text.splitlines()):
        heading, item, count = re.match(r"#{1,6}\s+(.*)", line), re.match(r"[-*]\s+(.*)", line), re.match(r"\d{1,2}[.)]\s+(.*)", line)
        if line.startswith(">"):
            if not quote:
                flush()
            quote.append(line.lstrip("> ") or "\n")
        elif heading or not line:
            flush()
            if heading:
                out.append(f"<h3>{shown(heading.group(1))}</h3>")
        elif item or count and (not lines and not quote):
            if lines or quote or items and numbered != bool(count):
                flush()
            numbered = bool(count)
            items.append((item or count).group(1))
        elif items:
            items[-1] += " " + line
        elif quote:
            quote.append(line)
        else:
            lines.append(line)
    flush()
    return "\n".join(out)
