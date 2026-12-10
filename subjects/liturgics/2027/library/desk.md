---
layout: kinovar-catalog
title: "Рабочий стол литургиста"
kinovar_type: P03
kinovar_hero: "БЗ-06"
---

<link rel="stylesheet" href="{{ '/assets/css/library-book-reader.css' | relative_url }}?v=zrp05-v1">
<link rel="stylesheet" href="{{ '/assets/css/liturgics-book-desk.css' | relative_url }}?v=zrp05-v1">
<script defer src="{{ '/assets/js/library-book-reader.js' | relative_url }}?v=zrp05-v1"></script>
<script defer src="{{ '/assets/js/liturgics-book-hints.js' | relative_url }}?v=zrp05-v1"></script>
<script defer src="{{ '/assets/js/liturgics-book-desk.js' | relative_url }}?v=lesson01-v5"></script>
<div data-liturgics-desk data-desk-version="zrp04-v1" data-hint-version="zrp05-v1" data-hints="{{ '/assets/library/liturgics-search-hints.json' | relative_url }}" data-manifest="{{ '/assets/library/liturgics-books.json' | relative_url }}">
<p><a data-desk-return href="../index.html#liturgics-fos">Все экзаменационные вопросы</a></p>
<p data-desk-status role="status">Открывается рабочий стол.</p>
<div data-desk-controls hidden>
<section class="desk-hints" data-desk-hints hidden aria-label="Поиск по книгам"></section>
<div class="desk-toolbar">
<label class="desk-book-choice">Книга <select data-desk-book aria-label="Выберите книгу"><option value="">Выберите книгу</option></select></label>
<button type="button" class="quiet-button quiet-entry" data-desk-add disabled>Добавить книгу</button>
<fieldset class="desk-columns"><legend>Колонки</legend><div class="desk-column-buttons"><button type="button" class="quiet-button" data-cols="1" aria-pressed="false" aria-label="Одна колонка">1</button><button type="button" class="quiet-button" data-cols="2" aria-pressed="true" aria-label="Две колонки">2</button><button type="button" class="quiet-button" data-cols="3" aria-pressed="false" aria-label="Три колонки">3</button></div></fieldset>
</div>
<p data-desk-empty>Выберите богослужебную книгу и нажмите «Добавить книгу».</p>
<div class="desk-tabs" data-desk-tabs aria-label="Открытые книги" role="tablist"></div>
<div class="desk-windows" data-desk-windows data-columns="2"></div>
</div>
<noscript><p>Для чтения без JavaScript используйте <a href="index.html">библиотеку Литургики</a>.</p></noscript>
</div>
