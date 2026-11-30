"""Keep the accepted catalog presentation when rebuilding 2027 materials."""
import re
from html import escape, unescape

def update_kinovar_catalog(path, generated):
    if not path.exists():
        return generated
    previous = path.read_text(encoding="utf-8")
    if "layout: kinovar-catalog" not in previous:
        return generated
    labels = {}
    for match in re.finditer(r'\*\*\[№\s*(\d{1,2})\.\s*(.*?)\]\(q(\d{2})-l3\.html\)\*\*', generated):
        n = int(match.group(1))
        if n != int(match.group(3)) or n in labels:
            raise ValueError(f"Ambiguous catalog label: {n}")
        labels[n] = match.group(2)
    if set(labels) != set(range(1, 26)):
        raise ValueError(f"Expected 25 generated catalog labels in {path}, got {len(labels)}")
    seen = set()
    def replace(match):
        n = int(match.group(2))
        if n in seen:
            raise ValueError(f"Duplicate Kinovar label: {n}")
        seen.add(n)
        if unescape(match.group(3)) == labels[n]:
            return match.group(0)
        return match.group(1) + escape(labels[n], quote=False) + match.group(4)
    output = re.sub(r'(<p class="quiet-question-text"><a href="q(\d{2})-l3\.html">)(.*?)(</a></p>)', replace, previous, flags=re.S)
    if seen != set(labels):
        raise ValueError(f"Incomplete Kinovar catalog structure: {path}")
    return output
