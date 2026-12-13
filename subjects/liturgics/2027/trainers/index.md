---
layout: default
title: "Литургика — 61 электронный практикум"
---

# Электронные практикумы по Литургике — 61 задание

15 практических вопросов: основные задания, варианты А, Б, В и дополнительное диагностическое задание №12. Это учебная самопроверка, не официальная экзаменационная оценка; для ряда вариантов полный автоматический ключ ещё не аттестован.

[Курс из десяти занятий](../index.html#liturgics-course) · [Все экзаменационные вопросы](../index.html#liturgics-fos) · [Последовательная самопроверка](sequence.html) · [Богослужебный год](year.html)

## Составление богослужебного последования и проверка его порядка

<h3 id="lesson-01">Занятие №1 — Введение в Литургику</h3>
<p>Первое знакомство с устройством богослужения и книгами: <a href="../practicum/lessons/01.html">первое занятие</a>. На занятии №2 знакомимся с частями служб, на занятии №3 разбираем их состав.</p>

{% assign trainer_prefix = '/subjects/liturgics/2027/' %}
{% assign lesson_codes = '02,liturgy,04,05,06,07' | split: ',' %}
{% for lesson_code in lesson_codes %}
{% case lesson_code %}
{% when '02' %}{% assign selected_ids = '01,02' | split: ',' %}{% assign lesson_caption = 'Седмичное и воскресное богослужение' %}
{% when 'liturgy' %}{% assign selected_ids = '11,12,13,14' | split: ',' %}{% assign lesson_caption = 'Божественная литургия' %}
{% when '04' %}{% assign selected_ids = '03,04,07' | split: ',' %}{% assign lesson_caption = 'Праздничное богослужение' %}
{% when '05' %}{% assign selected_ids = '05,15' | split: ',' %}{% assign lesson_caption = 'Великопостное богослужение' %}
{% when '06' %}{% assign selected_ids = '06,09' | split: ',' %}{% assign lesson_caption = 'Страстное и пасхальное богослужение' %}
{% when '07' %}{% assign selected_ids = '08,10' | split: ',' %}{% assign lesson_caption = 'Сложные случаи составления служб' %}
{% endcase %}

{% if lesson_code == '04' %}
<h3 id="feasts">{{ lesson_caption }}</h3>
{% elsif lesson_code == 'liturgy' %}
<h3 id="liturgy">{{ lesson_caption }}</h3>
<p id="lesson-05"><a href="../practicum/lessons/05.html">Занятие №5. Проскомидия и Литургия оглашенных</a> · <a href="../practicum/lessons/05-assembly.html">Сборка двух частей</a></p>
<p id="lesson-06"><a href="../practicum/lessons/06.html">Занятие №6. Литургия верных и анафора</a> · <a href="../practicum/lessons/06-assembly.html">Сборка анафоры и полной Литургии</a></p>
{% elsif lesson_code == '06' %}
<h3 id="paschal">{{ lesson_caption }}</h3>
{% elsif lesson_code == '05' %}
<h3 id="lent">{{ lesson_caption }}</h3>
<p id="lesson-04"><a href="../practicum/lessons/04.html">Занятие №4. Службы Постной Триоди</a> · <a href="../practicum/lessons/04-assembly.html">Три задания по книгам</a></p>
{% else %}
<h3 id="lesson-{{ lesson_code }}">Занятие №{{ lesson_code }} — {{ lesson_caption }}</h3>
<p><a href="../practicum/lessons/{{ lesson_code }}.html">Программа и материалы занятия</a></p>
{% if lesson_code == '02' %}
<p id="lesson-03"><a href="../practicum/lessons/03.html">Занятие №3. Службы периода Октоиха</a> · <a href="../practicum/lessons/03-assembly.html">Сборка составов отдельных частей</a></p>
{% endif %}
{% endif %}

<table>
<thead><tr><th>Вопрос и тема</th><th>Основное задание</th><th>Вариант А</th><th>Разбор и теория</th></tr></thead>
<tbody>
{% for question in site.data.liturgics_trainers_2027.questions %}
{% if selected_ids contains question.id %}
 {% assign main_case = question.cases | first %}
 {% assign variant_a = question.cases | where: 'variant', 'А' | first %}
 <tr id="fos-{{ question.id }}" data-question="{{ question.id }}">
 <td><strong>№{{ question.number }}. {{ question.title }}</strong></td>
 <td><a href="{{ trainer_prefix | append: main_case.path | relative_url }}">{{ main_case.label }}</a></td>
 <td>{% if variant_a %}<a href="{{ trainer_prefix | append: variant_a.path | relative_url }}">{{ variant_a.label }}</a>{% else %}—{% endif %}
 {% for slot in site.data.liturgics_trainers_2027.variant_slots %}{% if slot.question == question.number and slot.variant == 'А' %}<small>{{ slot.condition }}</small>{% endif %}{% endfor %}
 </td>
 <td><a href="{{ trainer_prefix | append: 'examples/q' | append: question.id | append: '.html' | relative_url }}">Задание преподавателя</a> · <a href="{{ trainer_prefix | append: 'q' | append: question.id | append: '-l3.html' | relative_url }}">L3</a></td>
 </tr>
{% endif %}
{% endfor %}
</tbody></table>
{% endfor %}


## Дополнительные варианты и диагностика

Выбирайте дополнительные варианты по изученной теме и постепенно переходите к самостоятельному решению. Все задания доступны независимо от порядка занятий.

<details>
<summary>Показать варианты Б и В всех 15 практических вопросов</summary>
<table><thead><tr><th>Экзаменационный вопрос</th><th>Вариант Б</th><th>Вариант В</th></tr></thead><tbody>
{% for question in site.data.liturgics_trainers_2027.questions %}
{% assign variant_b = question.cases | where: 'variant', 'Б' | first %}
{% assign variant_v = question.cases | where: 'variant', 'В' | first %}
<tr><td>№{{ question.number }}. {{ question.title }}</td><td><a href="{{ trainer_prefix | append: variant_b.path | relative_url }}">Вариант Б</a>{% for slot in site.data.liturgics_trainers_2027.variant_slots %}{% if slot.question == question.number and slot.variant == 'Б' %}<small>{{ slot.condition }}</small>{% endif %}{% endfor %}</td><td><a href="{{ trainer_prefix | append: variant_v.path | relative_url }}">Вариант В</a>{% for slot in site.data.liturgics_trainers_2027.variant_slots %}{% if slot.question == question.number and slot.variant == 'В' %}<small>{{ slot.condition }}</small>{% endif %}{% endfor %}</td></tr>
{% endfor %}
</tbody></table>
<p><a href="{{ '/subjects/liturgics/2027/sandbox-pyramid/q12-errors.html' | relative_url }}">Дополнительное диагностическое задание №12</a> — отдельная проверка последовательности Литургии оглашенных.</p>
</details>


## Методика работы

[Методика составления служб](../practice/methodology-a.html) · [Методика литургических чинов](../practice/methodology-b.html).

Не домысливайте условия, которых нет в задании; при проверке исправляйте конкретную ошибку, а не подменяйте последование другим чином. Проверенные источниковые границы L3 остаются в силе.
