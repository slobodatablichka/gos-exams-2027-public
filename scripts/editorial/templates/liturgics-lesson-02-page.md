---
layout: liturgics-lesson
title: "Занятие №2. Собираем богослужебные сутки"
kinovar_hero: "МЗ-05"
heading_id: "занятие-2-собираем-богослужебные-сутки"
previous_lesson: "01"
next_lesson: "03"
social_title: "Лунный круг, солнечный круг и даты Пасхи"
social_description: "Литургика. Занятие 2: Великий миротворный круг, расчёт Пасхи 2027 года и богослужебные сутки."
social_image: "https://exams.logoscosmos.org/assets/images/liturgics/paschalia/paschalia-announcement.jpg"
social_image_alt: "Фрагмент Великого миротворного круга с отмеченными календарными числами"
social_url: "https://exams.logoscosmos.org/subjects/liturgics/2027/practicum/lessons/02.html"
---

<link rel="stylesheet" href="{{ '/assets/css/liturgics-lesson-02.css' | relative_url }}?v=layout-1">
<link rel="stylesheet" href="{{ '/assets/css/liturgics-paschalia.css' | relative_url }}?v=announcement-1">
<link rel="stylesheet" href="{{ '/assets/css/liturgics-lent-calendar.css' | relative_url }}?v=layout-1">
{% include liturgics-book-desk-assets.html %}

@@EDITORIAL:text-001@@

<nav class="lesson-section-links" aria-label="Разделы занятия">
  <a href="#lesson-02-boundary">Суточный круг</a> ·
  <a href="#lesson-02-vespers">От вечерни до утрени</a> ·
  <a href="#lesson-02-rank">Знаки служб</a> ·
  <a href="#lesson-02-hours">Часы и Литургии</a> ·
  <a href="#pascha-2027">Пасхалия</a> ·
  <a href="#lent-calendar-2027">Календарь поста</a> ·
  <a href="#lesson-02-lenten-services">Сутки в пост</a> ·
  <a href="#lesson-02-books">Рабочий стол литургиста</a> ·
  <a href="#lesson-02-practice">Практика</a>
</nav>

@@EDITORIAL:text-002@@
{: #lesson-02-boundary }

{% assign lesson02_daily_image = '/assets/images/liturgics/introduction/sutochny-krug-kinovar.svg' | relative_url %}
<figure class="lesson02-circle lesson-figure lesson-wide">
  <a href="{{ lesson02_daily_image }}" target="_blank" rel="noopener" aria-label="Суточный богослужебный круг в полном размере">
    <img src="{{ lesson02_daily_image }}" width="1384" height="1252" alt="Вечерня открывает богослужебные сутки. Далее повечерие, полунощница, утреня, первый, третий, шестой и девятый часы.">
  </a>
  <figcaption>@@EDITORIAL:text-003@@</figcaption>
</figure>

@@EDITORIAL:text-004@@

@@EDITORIAL:text-005@@

@@EDITORIAL:text-006@@

@@EDITORIAL:text-007@@

@@EDITORIAL:text-008@@
{: #lesson-02-vespers }

@@EDITORIAL:text-009@@

@@EDITORIAL:text-010@@

@@EDITORIAL:text-011@@

{% include liturgics-lesson-02-services.html ids="ferial-vespers" label="Части вседневной вечерни" %}

@@EDITORIAL:text-012@@

@@EDITORIAL:text-013@@
{: .lesson-table }

<details class="lesson-disclosure lesson-wide" markdown="0"><summary>@@EDITORIAL:text-014@@</summary>
{% include liturgics-lesson-02-services.html ids="small-vespers great-vespers vigil-vespers" label="Варианты вечерни" %}
</details>

@@EDITORIAL:text-015@@
{: #lesson-02-compline }

@@EDITORIAL:text-016@@

@@EDITORIAL:text-017@@

{% include liturgics-lesson-02-services.html ids="small-compline great-compline" label="Малое и великое повечерия" %}

@@EDITORIAL:text-018@@

@@EDITORIAL:text-019@@
{: #lesson-02-midnight }

@@EDITORIAL:text-020@@

{% include liturgics-lesson-02-services.html ids="midnight" label="Части будничной полунощницы" %}

@@EDITORIAL:text-021@@

<details class="lesson-disclosure lesson-wide" markdown="0"><summary>@@EDITORIAL:text-022@@</summary>
{% include liturgics-lesson-02-services.html ids="saturday-midnight sunday-midnight" label="Другие чины полунощницы" %}
</details>

@@EDITORIAL:text-023@@
{: #lesson-02-matins }

@@EDITORIAL:text-024@@

@@EDITORIAL:text-025@@

{% include liturgics-lesson-02-services.html ids="ferial-matins" label="Части вседневной утрени" %}

@@EDITORIAL:text-026@@
{: .lesson-table }

<details class="lesson-disclosure lesson-wide" markdown="0"><summary>@@EDITORIAL:text-027@@</summary>
{% include liturgics-lesson-02-services.html ids="praise-matins poly-matins sunday-matins" label="Варианты утрени" %}
</details>

@@EDITORIAL:text-028@@

@@EDITORIAL:text-029@@
{: #lesson-02-rank }

@@EDITORIAL:text-030@@

@@EDITORIAL:text-031@@
{: .lesson-table }

@@EDITORIAL:text-032@@

@@EDITORIAL:text-033@@
{: #lesson-02-hours }

@@EDITORIAL:text-034@@

{% include liturgics-lesson-02-services.html ids="weekday-h1" label="Общий строй обычных часов на примере первого часа" %}

@@EDITORIAL:text-035@@

{% include liturgics-lesson-02-services.html ids="royal-hour" label="Части одного царского часа" %}

@@EDITORIAL:text-036@@

@@EDITORIAL:text-037@@

@@EDITORIAL:text-038@@

@@EDITORIAL:text-039@@

{% include liturgics-lesson-02-services.html ids="chrysostom" label="Части полной Литургии" %}

@@EDITORIAL:text-040@@

@@EDITORIAL:text-041@@

@@EDITORIAL:text-042@@

@@EDITORIAL:text-043@@
{: #lesson-02-weekday }

{% include liturgics-lesson-02-day.html slug="weekday" title="Обычный будень с Литургией" %}

@@EDITORIAL:text-044@@
{: #lesson-02-sunday }

{% include liturgics-lesson-02-day.html slug="sunday" title="Воскресный день по полному уставу" %}

@@EDITORIAL:text-045@@

@@EDITORIAL:text-046@@

@@EDITORIAL:text-047@@

{% include liturgics-lesson-02-paschalia.html %}

{% include liturgics-lesson-02-lent-calendar.html %}

@@EDITORIAL:text-048@@
{: #lesson-02-lenten-services }

@@EDITORIAL:text-049@@

@@EDITORIAL:text-050@@

@@EDITORIAL:text-051@@

{% include liturgics-lesson-02-services.html ids="lent-matins" label="Части утрени в Великий пост" %}

@@EDITORIAL:text-052@@

@@EDITORIAL:text-053@@

{% include liturgics-lesson-02-services.html ids="lent-h1 lent-h6" label="Общий строй часов в пост и чтение на шестом часе" %}

<details class="lesson-disclosure lesson-wide" markdown="0"><summary>@@EDITORIAL:text-054@@</summary>
{% include liturgics-lesson-02-services.html ids="lent-h3 lent-h9" label="Третий и девятый часы" %}
</details>

@@EDITORIAL:text-055@@

{% include liturgics-lesson-02-services.html ids="typica" label="Части изобразительных в Великий пост" %}

@@EDITORIAL:text-056@@

@@EDITORIAL:text-057@@

{% include liturgics-lesson-02-services.html ids="lenten-vespers presanctified" label="Вечерня в пост без Литургии и в соединении с ЛПД" %}

@@EDITORIAL:text-058@@

@@EDITORIAL:text-059@@
{: #lesson-02-wednesday }

@@EDITORIAL:text-060@@

<div class="lesson-grid lesson-wide lesson02-cards lesson02-comparison" aria-label="Порядок служб вторника и среды" markdown="0">
  {% include liturgics-lesson-02-day.html slug="tuesday" title="Вторник, 23 марта" %}
  {% include liturgics-lesson-02-day.html slug="wednesday" title="Среда, 24 марта" %}
</div>

@@EDITORIAL:text-061@@
{: #lesson-02-orthodoxy }

@@EDITORIAL:text-062@@

@@EDITORIAL:text-063@@
{: #lesson-02-thomas }

@@EDITORIAL:text-064@@

{% include liturgics-lesson-02-services.html ids="paschal-hour" label="Части Пасхального часа" %}

@@EDITORIAL:text-065@@
{: #lesson-02-books }

@@EDITORIAL:text-066@@

<details class="lesson-disclosure lesson-wide lesson02-desk" markdown="0"><summary>@@EDITORIAL:text-067@@</summary>
{% include liturgics-book-desk.html preset="lesson-02" %}
</details>

@@EDITORIAL:text-068@@
{: .lesson-table }

@@EDITORIAL:text-069@@
{: #lesson-02-practice }

@@EDITORIAL:text-070@@

@@EDITORIAL:text-071@@

<details class="lesson-disclosure" markdown="0"><summary>@@EDITORIAL:text-072@@</summary>
<p>@@EDITORIAL:text-073@@</p>
</details>

@@EDITORIAL:text-074@@

@@EDITORIAL:text-075@@

@@EDITORIAL:text-076@@

<details class="lesson-disclosure" markdown="0"><summary>@@EDITORIAL:text-077@@</summary>
<p>@@EDITORIAL:text-078@@</p>
</details>

@@EDITORIAL:text-079@@

<!-- editorial-managed:liturgics-lesson-02-page:@@EDITORIAL-DIGEST@@ -->
