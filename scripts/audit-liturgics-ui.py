#!/usr/bin/env python3
"""Read-only audit of Liturgics public UI: wording, 61 exercises, local links."""
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "subjects/liturgics/2027"
DATA = ROOT / "_data/liturgics_trainers_2027.json"
WORD = re.compile(r"(?<![А-Яа-яЁё])[Ии]гр(?:а|ы|е|у|ой|ою|ам|ами|ах|ать|айте|ай|аем|аю|)(?![А-Яа-яЁё])")
MD_LINK = re.compile(r"\]\(([^)]+)\)")
HTML_LINK = re.compile(r'href=["\']([^"\']+)["\']')
problems = []
scanned = 0

def fail(message):
    problems.append(message)

def check_href(file, href):
    if not href or href.startswith("#") or "{{" in href or "{%" in href:
        return
    u = urlsplit(href)
    if u.scheme or u.netloc or href.startswith("//"):
        return
    p = unquote(u.path)
    if not p:
        return
    dest = ((ROOT / p.lstrip("/")) if p.startswith("/") else file.parent / p).resolve()
    if not dest.is_relative_to(ROOT.resolve()):
        fail("Link outside repository: " + str(file) + " -> " + href)
        return
    candidates = [dest]
    if dest.suffix == ".html":
        candidates.append(dest.with_suffix(".md"))
    if not dest.suffix:
        candidates.extend([dest / "index.html", dest / "index.md"])
    if not any(v.is_file() for v in candidates):
        fail("Broken local link: " + str(file.relative_to(ROOT)) + " -> " + href)

def check_page(file):
    global scanned
    scanned += 1
    text = file.read_text(encoding="utf-8")
    for number, line in enumerate(text.splitlines(), 1):
        plain = re.sub(r"{[%{].*?[%}]}", "", line)
        plain = re.sub(r"https?://[^\s)]+", "", plain)
        plain = re.sub(r"\x60[^\x60]*\x60", "", plain)
        match = WORD.search(plain)
        if match:
            fail(f"Visible word {match.group(0)}: {file.relative_to(ROOT)}:{number}: {line[:150]}")
    if file.suffix == ".md":
        links = MD_LINK.findall(text)
    elif file.suffix == ".html":
        links = HTML_LINK.findall(text)
    else:
        links = []
    for link in links:
        check_href(file, link.split(" ", 1)[0])

def check_json_strings(file, obj):
    if isinstance(obj, dict):
        for k,v in obj.items():
            if k not in {"case_id","id","path","source","l3","mode","status","schema"}:
                check_json_strings(file,v)
    elif isinstance(obj,list):
        for v in obj:
            check_json_strings(file,v)
    elif isinstance(obj,str):
        match=WORD.search(obj)
        if match:
            fail(f"Visible JSON word {match.group(0)}: {file.relative_to(ROOT)}: {obj[:130]}")

def main():
    manifest=json.loads(DATA.read_text(encoding="utf-8"))
    questions=manifest["questions"]
    if len(questions)!=15 or [q["number"] for q in questions]!=list(range(1,16)):
        fail("Wrong number/order of FOS questions")
    if len(manifest["variant_slots"])!=45:
        fail("Expected 45 A/B/V slots")
    cases=[c for q in questions for c in q["cases"]]
    if len(cases)!=61:
        fail(f"Expected 61 exercises, got {len(cases)}")
    paths=set()
    for q in questions:
        variants={c.get("variant") for c in q["cases"]}
        if not {"А","Б","В"}.issubset(variants):
            fail(f"Missing A/B/V variant for FOS {q['number']}")
        for c in q["cases"]:
            rel=c["path"]
            page=BASE / rel
            if rel in paths:
                fail("Repeated path " + rel)
            paths.add(rel)
            if not page.is_file():
                fail("Missing trainer page " + rel)
                continue
            content=page.read_text(encoding="utf-8")
            token='{% include liturgics-trainer-nav.html case_path="'+rel+'" %}'
            if content.count(token)!=1:
                fail("Missing or repeated contextual navigation in " + rel)
            if 'style="font-size:12px;margin:9px 0"' in content:
                fail("Legacy ad-hoc links in " + rel)
            m=re.search(r'data-case="data/([^"]+\.json)"',content)
            if not m:
                fail("Missing data-case in " + rel)
            else:
                file=BASE / "sandbox-pyramid/data" / m.group(1)
                if not file.is_file():
                    fail("Missing case JSON " + rel)
                else:
                    payload=json.loads(file.read_text(encoding="utf-8"))
                    if payload.get("case_id")!=c["case_id"] or payload.get("mode")!=c["mode"]:
                        fail("Registry / case JSON mismatch in " + rel)
            check_page(page)
    actual={p.relative_to(BASE).as_posix() for p in (BASE/"sandbox-pyramid").glob("*.html")}
    if paths!=actual:
        fail(f"HTML set mismatch: missing {sorted(paths-actual)}, extra {sorted(actual-paths)}")
    for page in BASE.rglob("*.md"):
        check_page(page)
    for relative in [
       "subjects/liturgics/2027/trainers/sequence.html",
       "_includes/liturgics-game-links.html",
       "_includes/liturgics-trainer-nav.html",
       "_includes/global-navigation.html",
       "assets/js/liturgics-pyramid.js",
       "assets/js/liturgics-sequence.js",
    ]:
        check_page(ROOT/relative)
    for file in (BASE/"sandbox-pyramid/data").glob("*.json"):
        check_json_strings(file,json.loads(file.read_text(encoding="utf-8")))
    check_json_strings(DATA,manifest)
    catalog=(BASE/"trainers/index.md").read_text(encoding="utf-8")
    home=(BASE/"index.md").read_text(encoding="utf-8")
    if 'data-question="{{ question.id }}"' not in catalog:
        fail("Missing 15-question HTML audit attribute")
    home_nav = re.search(r'<nav[^>]*aria-label="Литургика"[^>]*>(.*?)</nav>', home, re.S)
    if not home_nav or HTML_LINK.findall(home_nav[1]) != ["#liturgics-course", "#liturgics-fos"]:
        fail("The subject must offer the course and the examination answers")
    if re.findall(r'href="q(\d{2})-l3\.html"', home) != [f"{n:02d}" for n in range(1,26)]:
        fail("The subject must link directly to all 25 answers in order")
    for path in ("practicum/index.html", "introduction.html", "trainers/index.html"):
        if path in home:
            fail("Extra entry on the subject landing page: " + path)
    course=(BASE/"practicum/index.md").read_text(encoding="utf-8")
    intro=(BASE/"introduction.md").read_text(encoding="utf-8")
    course_list=(ROOT/"_includes/liturgics-course-list.html").read_text(encoding="utf-8")
    expected_lessons=[f"{n:02d}" for n in range(1,11)]
    if re.findall(r"practicum/lessons/(\d{2})\.html",course_list)!=expected_lessons:
        fail("Ten-lesson course list is incomplete or out of order")
    if "{% include liturgics-course-list.html %}" not in home or 'destination_fragment: "#liturgics-course"' not in course:
        fail("Course list is missing from the subject or the old URL does not forward to it")
    if 'destination: "/subjects/liturgics/2027/practicum/lessons/01.html"' not in intro or "preserve_fragment: true" not in intro:
        fail("The former introduction URL must forward to lesson 1 with its fragment")
    lesson_layout=(ROOT/"_layouts/liturgics-lesson.html").read_text(encoding="utf-8")
    expected_questions=[["01"],["01","02"],["01","02"],["05","06","02","10","15"],["01","11","12","13","14"],["15"],["08","10"],["16","17","18"],["19","20","21","22"],["23","24","25"]]
    for n,ids in zip(expected_lessons,expected_questions):
        lesson=BASE/"practicum/lessons"/f"{n}.md"
        if not lesson.is_file():
            fail("Missing lesson "+n)
            continue
        content=lesson.read_text(encoding="utf-8")
        if re.findall(r"\.\./\.\./q(\d{2})-l3\.html",content)!=ids:
            fail("Question mapping mismatch in lesson "+n)
        shared_layout=re.search(r"^layout: liturgics-lesson\s*$",content,re.M)
        navigation=lesson_layout if shared_layout else content
        route_prefix="/subjects/liturgics/2027/" if shared_layout else "../../"
        if route_prefix+"index.html#liturgics-course" not in navigation:
            fail("Missing direct return to the course in lesson "+n)
        if n == "01":
            required = ('{% include liturgics-introduction.html %}', 'href="01-practice.html"', 'id="lesson-01-quiz"', 'href="01-assembly.html"')
            worksheet = lesson.with_name("01-practice.md").read_text(encoding="utf-8")
            if '<textarea' in content or '<section id="lesson-01-practice"' not in worksheet:
                fail("First lesson worksheet must be on its own page")
        elif n == "02":
            required = ("#lesson-02-boundary", "#lesson-02-thomas", "#lesson-02-practice", "liturgics-lesson-02-services.html")
            cases = ["parts-vespers", "parts-matins", "parts-lent-hour", "weekday", "sunday", "wednesday", "tuesday", "orthodoxy"]
            if list(dict.fromkeys(re.findall(r"02-assembly\.html\?case=([a-z-]+)", content))) != cases:
                fail("Second lesson must link practice for parts and all five day cases")
        elif n == "03":
            required = ("#lesson-03-vespers", "#lesson-03-matins", "#lesson-03-hours", "#lesson-03-practice", "liturgics-lesson-03-comparison.html")
            if re.findall(r"03-assembly\.html\?case=([a-z-]+)",content) != ["vespers", "matins", "first-hour"]:
                fail("Third lesson must link all three parts of its practice in order")
        elif n == "04":
            required = ("#matins", "#hours", "#vespers", "#weekend", "#holy", "#practice", 'preset="lesson-04"')
            if re.findall(r"04-assembly\.html\?case=([a-z-]+)",content) != ["matins", "hour", "vespers"]:
                fail("Fourth lesson must link all three practice cases in order")
        elif n == "05":
            required = ("#whole", "#conditions", "#proskomedia", "#diskos", "#catechumens", "#practice", 'preset="lesson-05"', 'lesson-05-quiz.json', '#faithful', '#anaphora', '#compare', '#communion', '#basil', '#oktoechos', 'preset="lesson-06"', 'lesson-05-faithful-quiz.json')
            if re.findall(r"05-assembly\.html\?case=([a-z-]+)",content) != ["proskomedia", "catechumens", "anaphora", "whole", "basil", "thursday"]:
                fail("Fifth lesson must link six exercises in order")
        elif n == "06":
            required = ("#faithful", "#anaphora", "#books", "#communion", "#whole", "#practice", "05.html#compare", "04.html#hours")
            if re.findall(r"05-assembly\.html\?case=([a-z-]+)",content) != ["anaphora", "whole"]:
                fail("Sixth lesson must link both exercises in order")
        else:
            required = ("## Подготовка","## Содержание занятия","## Практическая работа","## Что необходимо освоить")
        for heading in required:
            if heading not in content:
                fail("Missing "+heading+" in lesson "+n)
        if re.search(r"4\+4\+2|[Пп]ервый круг|[Вв]торой круг|[Тт]ретий круг|[Пп]родолжительность|150 минут|2 часа 30 минут",content):
            fail("Obsolete course wording in lesson "+n)
    for n in ("01","02","03","04"):
        if not (BASE/"practicum/materials"/f"lesson-{n}.md").exists():
            fail("Missing existing thematic material: "+n)
    lesson_groups={"02":["01","02"],"liturgy":["11","12","13","14"],"04":["03","04","07"],"05":["05","15"],"06":["06","09"],"07":["08","10"]}
    actual_groups={lesson:ids.split(",") for lesson,ids in re.findall(r"when '(\d{2}|liturgy)' %}{% assign selected_ids = '([\d,]+)'",catalog)}
    if actual_groups!=lesson_groups:
        fail("Trainer catalog does not follow the approved course")
    nav=(ROOT/"_includes/liturgics-trainer-nav.html").read_text(encoding="utf-8")
    nav_groups=dict(re.findall(r"when '(\d{2})' %}{% assign nav_lesson = '(\d{2})'",nav))
    contextual_groups = {"03":["01","02"],"04":["05","06","15"],"05":["11","12","13","14"],"07":["08","10"]}
    if nav_groups != {q: lesson for lesson, ids in contextual_groups.items() for q in ids}:
        fail("Trainer contextual lesson routing mismatch")
    for content in (home,course,catalog,nav):
        if re.search(r"4\+4\+2|[Пп]ервый круг|[Вв]торой круг|[Тт]ретий круг",content):
            fail("Obsolete active course wording")
    if problems:
        print(f"FAILED: {len(problems)} issues; {scanned} text pages scanned.")
        for item in problems[:150]:
            print("FAIL",item)
        sys.exit(1)
    print(f"PASS: {scanned} text pages, 61 trainer pages, 61 JSON datasets, 15 FOS, 45 variants; wording and links checked.")

if __name__=="__main__":
    main()
