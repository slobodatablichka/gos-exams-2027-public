---
layout: liturgics-lesson
title: "Занятие №1. Введение в Литургику"
kinovar_hero: "БЗ-06"
next_lesson: "02"
---

<link rel="stylesheet" href="{{ '/assets/css/liturgics-lesson-quiz.css' | relative_url }}?v=lesson01-v6">
<script src="{{ '/assets/liturgics/lesson-quiz.js' | relative_url }}?v=lesson01-v6" defer></script>

<nav class="nav" aria-label="Материалы занятия">
  <a href="01-practice.html">Практическая работа</a>
  <a href="#lesson-01-quiz">Самопроверка</a>
  {% assign lecture_pdf = site.static_files | where: "path", "/subjects/liturgics/2027/pdf/introduction.pdf" | first %}
  {% if lecture_pdf %}<a href="../../pdf/introduction.pdf">PDF лекции</a>{% endif %}
</nav>

<div class="lesson-flow" data-introduction-version="lesson01-v6">
{% include liturgics-introduction.html %}
</div>

<h2 id="practice"><span id="практическая-работа">Практическая работа</span></h2>
<p id="lesson-01-practice"><a class="quiet-button quiet-entry" href="01-practice.html">@@EDITORIAL:text-001@@</a></p>

<section id="lesson-01-quiz" aria-labelledby="самопроверка">
  <h2 id="самопроверка">@@EDITORIAL:text-002@@</h2>
  @@EDITORIAL:text-003@@
<details class="lesson-quiz" data-lesson-quiz="{{ '/assets/liturgics/lesson-01-quiz.json' | relative_url }}?v=lesson01-v6" data-quiz-practice="01-assembly.html">
    <summary>@@EDITORIAL:text-004@@</summary>
    <div data-quiz-body>
      <noscript>@@EDITORIAL:text-005@@
</noscript>
    </div>
  </details>
  <h3 id="lesson-01-assembly">@@EDITORIAL:text-006@@</h3>
  @@EDITORIAL:text-007@@
<p><a class="quiet-button quiet-entry" href="01-assembly.html">@@EDITORIAL:text-008@@</a></p>
</section>

@@EDITORIAL:learning-goals@@

<!-- editorial-managed:liturgics-lesson-01-page:@@EDITORIAL-DIGEST@@ -->
