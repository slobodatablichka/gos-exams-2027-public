"""Render registered Markdown into protected templates; validate before writing."""
import argparse
import json
import hashlib
from html.parser import HTMLParser
from urllib.parse import unquote
import re
from pathlib import Path
from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[2]
MARK = re.compile(r"^<!-- editorial:([a-z0-9][a-z0-9-]*) -->[ \t]*$", re.M)
SLOT = re.compile(r"@@EDITORIAL:([a-z0-9][a-z0-9-]*)@@")
MD = MarkdownIt("commonmark", {"html": False}).enable("table")


def safe_path(root, value, prefix):
    p = Path(value)
    if "\\" in value or p.is_absolute() or ".." in p.parts or not value.startswith(prefix):
        raise ValueError("Disallowed path: " + value)
    result = root / p
    if not result.resolve().is_relative_to(root.resolve()):
        raise ValueError("Path escapes repository")
    return result


def sections(text):
    matches = list(MARK.finditer(text))
    if not matches or text[:matches[0].start()].strip():
        raise ValueError("Missing or unexpected text before first editorial marker")
    result = {}
    for i, match in enumerate(matches):
        name = match[1]
        if name in result:
            raise ValueError("Duplicate section: " + name)
        end = matches[i+1].start() if i+1 < len(matches) else len(text)
        body = text[match.end():end].strip()
        if not body or any(x in body for x in ("{%", "{{", "@@EDITORIAL:", "<!--")):
            raise ValueError("Empty or unsafe editorial section: " + name)
        result[name] = body
    return result


def checked_tokens(body):
    tokens = MD.parse(body)
    def walk(items):
        for token in items:
            if token.type in {"image", "html_inline", "html_block", "fence", "code_block"}:
                raise ValueError("Protected content in editorial source")
            if token.type == "link_open":
                href = token.attrGet("href") or ""
                if href.startswith("//") or re.match(r"(?i)^(?!https?:|mailto:)[a-z][a-z0-9+.-]*:", href):
                    raise ValueError("Unsupported link")
            if token.children:
                walk(token.children)
    walk(tokens)
    return tokens


def render_section(body, kind):
    if kind == "json-text":
        if "\n" in body or not body.strip():
            raise ValueError("Card text must be one line")
        return json.dumps(body, ensure_ascii=False)[1:-1]
    if kind == "markdown-prose":
        tokens = checked_tokens(body)
        if any(t.type not in {"paragraph_open", "inline", "paragraph_close"} for t in tokens):
            raise ValueError("Expected ordinary Markdown paragraphs")
        if re.search(r"(?m)^\s*(?:<|\{:|---|~~~)", body):
            raise ValueError("Protected Markdown structure")
        return body
    if isinstance(kind, dict) and kind.get("kind") == "markdown-heading":
        tokens = checked_tokens(body)
        if len(tokens) != 3 or tokens[0].type != "heading_open" or tokens[0].tag != "h" + str(kind["level"]):
            raise ValueError("Heading level changed")
        return body
    if isinstance(kind, dict) and kind.get("kind") == "markdown-table":
        tokens = checked_tokens(body)
        lines = body.splitlines()
        if len(lines) != kind["rows"] or any(not l.startswith("|") or not l.endswith("|") or len(re.split(r"(?<!\\)\|", l)) != kind["width"] + 2 for l in lines):
            raise ValueError("Table shape changed")
        if not tokens or tokens[0].type != "table_open" or tokens[-1].type != "table_close":
            raise ValueError("Expected Markdown table")
        return body
    tokens = checked_tokens(body)
    if kind in {"h2", "h3", "h4"}:
        if [t.type for t in tokens] != ["heading_open", "inline", "heading_close"] or tokens[0].tag != kind:
            raise ValueError("Heading must retain its Markdown level")
        return MD.renderer.renderInline(tokens[1].children, MD.options, {})
    if kind == "inline":
        if [t.type for t in tokens] != ["paragraph_open", "inline", "paragraph_close"]:
            raise ValueError("Inline section must be one paragraph")
        if any(t.type in {"softbreak", "hardbreak"} for t in tokens[1].children or []):
            raise ValueError("Inline section cannot contain line breaks")
        return MD.renderInline(body)
    if kind == "block":
        return MD.render(body).rstrip()
    raise ValueError("Unknown section kind: " + str(kind))


def render_table(body, spec):
    tokens = checked_tokens(body)
    if not tokens or tokens[0].type != "table_open" or tokens[-1].type != "table_close" or sum(t.type == "table_open" for t in tokens) != 1:
        raise ValueError("Expected a single Markdown table")
    rows = []
    for token in tokens:
        if token.type == "tr_open":
            rows.append([])
        elif token.type == "inline":
            if not rows or not token.content.strip():
                raise ValueError("Empty table cell")
            rows[-1].append(MD.renderer.renderInline(token.children, MD.options, {}))
    slots = spec["slots"]
    if len(rows) != len(slots) or any(len(row) != len(names) for row, names in zip(rows, slots)):
        raise ValueError("Table shape changed; preserve rows and columns")
    # markdown-it normalizes overlong rows; reject source rows that would silently lose cells.
    lines = [line.strip() for line in body.splitlines() if line.strip()]
    if len(lines) != len(slots) + 1 or any(not line.startswith("|") or not line.endswith("|") or len(re.split(r"(?<!\\)\|", line)) != len(slots[0]) + 2 for line in lines):
        raise ValueError("Table rows must have the original number of cells")
    result = {}
    for names, row in zip(slots, rows):
        for name, value in zip(names, row):
            if name in result:
                raise ValueError("Duplicate table cell slot")
            result[name] = value
    return result


class CanonicalHTML(HTMLParser):
    """Compare rendered structure, attributes and text, ignoring formatting whitespace."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.events = []

    def handle_starttag(self, tag, attrs):
        self.events.append(("start", tag, tuple(sorted((k, unquote(v) if k == "href" and v else v) for k, v in attrs))))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        self.events.append(("end", tag))

    def handle_data(self, data):
        data = " ".join(data.split())
        if data:
            self.events.append(("text", data))


def canonical_html(value):
    parser = CanonicalHTML()
    parser.feed(value)
    parser.close()
    return parser.events


def check_initial(entry, old, new):
    raw = old.encode("utf-8")
    sha = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    if sha != entry.get("baseline_blob_sha"):
        return
    mode = entry.get("baseline_mode")
    if mode == "json":
        if json.loads(old) != json.loads(new):
            raise ValueError("Initial JSON data differs: " + entry["id"])
        print("Initial JSON data identical:", entry["id"])
        return
    if mode == "markdown-exact":
        def normalized(s):
            s = re.sub(r"(?m)^<!-- editorial-managed:.* -->\s*$", "", s)
            return s.strip()
        if normalized(old) != normalized(new):
            raise ValueError("Initial Markdown differs: " + entry["id"])
        print("Initial Markdown identical:", entry["id"])
        return
    marker = entry.get("baseline_markdown_tail")
    if marker:
        before, sep, after = old.partition(marker)
        if not sep:
            raise ValueError("Missing migration baseline tail")
        old = before + MD.render(sep + after)
    original, converted = canonical_html(old), canonical_html(new)
    if original != converted:
        for i, (a, b) in enumerate(zip(original, converted)):
            if a != b:
                raise ValueError(f"Initial migration differs at event {i}: {a!r} != {b!r}")
        raise ValueError(f"Initial migration event count differs: {len(original)} != {len(converted)}")
    print("Initial migration preserved all HTML elements, attributes and text:", entry["id"])


def candidates(root):
    manifest = json.loads((root / "scripts/editorial/manifest.json").read_text())
    if manifest["version"] != 1 or not isinstance(manifest["materials"], list):
        raise ValueError("Invalid manifest")
    outputs, ids, sources, templates = {}, set(), set(), set()
    for entry in manifest["materials"]:
        ident = entry["id"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", ident) or ident in ids:
            raise ValueError("Invalid or duplicate material ID")
        ids.add(ident)
        source = safe_path(root, entry["source"], "editorial/")
        template = safe_path(root, entry["template"], "scripts/editorial/templates/")
        target = safe_path(root, entry["target"], ("_includes/" if entry["target"].startswith("_includes/") else "_data/" if entry["target"].startswith("_data/") else "subjects/"))
        if source.suffix != ".md" or target.suffix not in {".md", ".html", ".json"} or not target.is_file():
            raise ValueError("Invalid source or missing existing target")
        if source in sources or template in templates or target in outputs:
            raise ValueError("Duplicate source/template/target")
        sources.add(source)
        templates.add(template)
        source_text = source.read_text(encoding="utf-8")
        body = sections(source_text)
        frame = template.read_text(encoding="utf-8")
        slots = SLOT.findall(frame)
        kinds = entry["sections"]
        if set(body) != set(kinds):
            raise ValueError("Section mismatch: " + ident)
        rendered = {}
        for name, kind in kinds.items():
            values = render_table(body[name], kind) if isinstance(kind, dict) and kind.get("kind") == "table" else {name: render_section(body[name], kind)}
            if set(values) & set(rendered):
                raise ValueError("Duplicate rendered slot")
            rendered.update(values)
        if set(slots) != set(rendered) or len(slots) != len(set(slots)):
            raise ValueError("Template slot mismatch: " + ident)
        result = SLOT.sub(lambda m: rendered[m[1]], frame)
        result = result.replace("@@EDITORIAL-DIGEST@@", hashlib.sha256(source_text.encode("utf-8")).hexdigest())
        check_initial(entry, target.read_text(encoding="utf-8"), result)
        if "@@EDITORIAL:" in result:
            raise ValueError("Unresolved placeholder")
        outputs[target] = result
    return outputs


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    outputs = candidates(args.root.resolve())
    changed = [p for p, c in outputs.items() if p.read_text(encoding="utf-8") != c]
    if args.check and changed:
        raise SystemExit("Generated files differ: " + ", ".join(map(str, changed)))
    for path in changed:
        path.write_text(outputs[path], encoding="utf-8")
    print(f"Editorial: {len(outputs)} registered, {len(changed)} changed")


if __name__ == "__main__":
    main()
