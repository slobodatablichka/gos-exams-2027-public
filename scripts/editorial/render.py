"""Render registered Markdown into protected templates; validate before writing."""
import argparse
import json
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


def render_section(body, kind):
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
    if kind == "inline":
        if [t.type for t in tokens] != ["paragraph_open", "inline", "paragraph_close"]:
            raise ValueError("Inline section must be one paragraph")
        if any(t.type in {"softbreak", "hardbreak"} for t in tokens[1].children or []):
            raise ValueError("Inline section cannot contain line breaks")
        return MD.renderInline(body)
    if kind == "block":
        return MD.render(body).rstrip()
    raise ValueError("Unknown section kind: " + str(kind))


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
        target = safe_path(root, entry["target"], ("_includes/" if entry["target"].startswith("_includes/") else "subjects/"))
        if source.suffix != ".md" or target.suffix not in {".md", ".html"} or not target.is_file():
            raise ValueError("Invalid source or missing existing target")
        if source in sources or template in templates or target in outputs:
            raise ValueError("Duplicate source/template/target")
        sources.add(source)
        templates.add(template)
        body = sections(source.read_text(encoding="utf-8"))
        frame = template.read_text(encoding="utf-8")
        slots = SLOT.findall(frame)
        kinds = entry["sections"]
        if set(slots) != set(body) or set(slots) != set(kinds):
            raise ValueError("Section/slot mismatch: " + ident)
        rendered = {name: render_section(body[name], kinds[name]) for name in kinds}
        result = SLOT.sub(lambda m: rendered[m[1]], frame)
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
