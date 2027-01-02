"""Read saved mail as untrusted data. No account, network, commands or automatic extraction."""
import hashlib
from email import policy
from email.parser import BytesParser
from html.parser import HTMLParser
from pathlib import Path
import re

from .textio import bounded, calm

LIMIT = 64 * 1024 * 1024
HIDE = re.compile(r"(?:display:none|visibility:hidden|opacity:0(?:;|$)|font-size:0(?:px)?(?:;|$)|color:transparent)")
VOID = set("area base br col embed hr img input link meta param source track wbr".split())


class _Text(HTMLParser):
    """Show even hidden words. Never interpret stylesheets or load resources."""

    def __init__(self):
        super().__init__()
        self.stack, self.lines, self.hidden = [], [], []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        style = re.sub(r"\s+", "", (attributes.get("style") or "").lower())
        hidden = ("hidden" in attributes or (attributes.get("aria-hidden") or "").strip().lower() == "true"
                  or tag in ("head", "script", "style", "template") or HIDE.search(style))
        if tag in ("br", "p", "div", "li", "tr", "blockquote"):
            self.lines.append("\n")
        # Adjacent cells may hold separate numbers, such as a volume and a page.
        if tag in ("td", "th") and self.lines and not self.lines[-1].endswith("\n"):
            self.lines.append("\t")
        if tag not in VOID:
            self.stack.append((tag, hidden))
        if attributes.get("alt"):
            # Void elements such as img never enter the ancestor stack.
            if hidden:
                self.handle_comment(attributes["alt"])
            else:
                self.handle_data(attributes["alt"])

    def handle_endtag(self, tag):
        for i in reversed(range(len(self.stack))):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break
        if tag in ("p", "div", "blockquote", "li", "tr"):
            self.lines.append("\n")

    def handle_data(self, data):
        if any(hidden for _, hidden in self.stack):
            self.handle_comment(data)
        elif any(tag == "blockquote" for tag, _ in self.stack):
            # Inline markup can split a single reference into several callbacks.
            if not self.lines or self.lines[-1].endswith("\n"):
                self.lines.append("> ")
            self.lines.append(data.replace("\n", "\n> "))
        else:
            self.lines.append(data)

    def handle_comment(self, data):
        if data.strip():
            self.hidden.append(calm(data.strip()))


def _save(folder, name, data):
    # Keep the original name in the report. Use a flat, portable name on disk.
    leaf = re.split(r"[/\\]", name)[-1]
    safe = re.sub(r'[^\w. -]', "_", leaf).strip(". ")[:60] or "file"
    path = folder / ("attachment-" + safe)
    with path.open("xb") as out:
        out.write(data)
    return path.name


def _parts(message):
    if message.get_content_disposition() == "attachment" or message.get_filename() or message.get_content_maintype() == "message":
        yield message, True
    elif message.is_multipart():
        for part in message.iter_parts():
            yield from _parts(part)
    else:
        yield message, message.get_content_type() not in ("text/plain", "text/html")


def _split_reply(text):
    current, quoted = [], []
    previous = False
    for line in text.splitlines():
        if re.match(r"^\s*(?:On .+ wrote:|-+\s*Original Message\s*-+)\s*$", line, re.I):
            previous = True
        (quoted if previous or line.lstrip().startswith(">") else current).append(line)
    return current, quoted


def _letter(raw, folder):
    message = BytesParser(policy=policy.default).parsebytes(raw)
    issues, attachments, bodies, hidden = [], [], [], []
    result = {"warnings": issues, "attachments": attachments, "hidden": hidden}
    for field in ("From", "Date", "Subject", "Message-ID", "In-Reply-To", "References"):
        key = "sender" if field == "From" else field.lower().replace("-", "_")
        try:
            values = message.get_all(field, [])
            if len(values) > 1 or any(value.defects for value in values):
                issues.append("Check header: " + field)
            result[key] = calm(str(values[0])) if values else None
        except (ValueError, LookupError, TypeError) as exc:
            # Python 3.9 can raise TypeError while parsing a malformed Date.
            result[key] = None
            issues.append(f"{field}: {type(exc).__name__}")
    for part, attachment in _parts(message):
        kind = part.get_content_type()
        data = part.get_payload(decode=True)
        if data is None:
            issues.append(f"{kind}: nested message or container, digest of normalized MIME part")
            data = part.as_bytes()
            attachment = True
        if attachment:
            name = calm(part.get_filename() or f"part-{len(attachments) + 1}")
            item = dict(name=name, type=kind, size=len(data), sha256=hashlib.sha256(data).hexdigest())
            attachments.append(item)
            if folder is not None:
                try:
                    item["saved"] = _save(folder, name, data)
                except OSError as exc:
                    issues.append(f"{name}: not saved ({type(exc).__name__})")
            continue
        try:
            text = data.decode(part.get_content_charset() or "utf-8")
        except (LookupError, UnicodeError):
            issues.append("Check encoding: " + str(part.get_content_charset()))
            text = data.decode("utf-8", "replace")
        if kind == "text/html":
            html = _Text()
            html.feed(text)
            html.close()
            hidden.extend(html.hidden)
            text = "".join(html.lines)
        bodies.append((kind, calm(text)))
    for part in message.walk():
        issues.extend(type(error).__name__ for error in part.defects)
    if hidden:
        issues.append("HTML contains hidden text; inspect hidden separately")
    if not any(body.strip() for _, body in bodies):
        issues.append("No readable body")
    # Keep alternative readings available when the plain and HTML versions disagree.
    def priority(pair):
        kind, body = pair
        current, _ = _split_reply(body)
        return (not any(line.strip() for line in current), not body.strip(), kind != "text/plain")

    bodies.sort(key=priority)
    result["other_bodies"] = [body for _, body in bodies[1:]]
    current, quoted = _split_reply(bodies[0][1] if bodies else "")
    result.update(text="\n".join(current).strip(), quoted="\n".join(quoted).strip())
    return result


def read(path, attachments_to=None):
    """Return a list of letters. Dates keep their zone, quotes use markers, not guesses.

    Prefer a current reply over quotes alone, then plain text over HTML. Keep all alternatives.
    A named extraction folder must exist. Never overwrite. Mbox uses From
    envelope lines. CSS visibility detection covers common inline hints only.
    """
    path = Path(path)
    folder = Path(attachments_to).resolve(strict=True) if attachments_to is not None else None
    if folder is not None and not folder.is_dir():
        raise NotADirectoryError(folder)
    raw = bounded(path, LIMIT)
    if path.suffix.lower() == ".eml":
        return [_letter(raw, folder)]
    if path.suffix.lower() != ".mbox":
        raise ValueError("Expected .eml or .mbox")
    prefix, *letters = re.split(br"(?m)^From [^\n]*\n(?=[!-9;-~]+:)", raw)
    if prefix.strip() or not letters:
        raise ValueError("Missing or malformed mbox envelope")
    return [_letter(re.sub(br"(?m)^>From ", b"From ", letter), folder) for letter in letters]
