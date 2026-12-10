"use strict";

(() => {
  const root = document.getElementById("vm-digital");
  if (!root) return;

  const by = id => document.getElementById(id);
  const table = by("vm-table");
  const series = by("vm-series");
  const scroller = by("vm-full-scroller");
  const service = by("vm-service");
  const rowOption = by("vm-row");
  const scale = by("vm-scale");
  const fullViews = {full: "vm-full", service: "vm-one", selected: "vm-selected", compare: "vm-compare"};
  const selectedStorageKey = "gos-exams-2027-liturgics-selected-v1";
  const fitWidth = 580;
  const arrows = /^(?:←|→|← →)$/;
  const compactGroups = {
    5: "Шесте\u00adричная",
    6: "Славо\u00adсловная",
    7: "Полие\u00adлейная",
    8: "Бденная\nср. свят.",
    9: "Бденная\nвел. свят.",
    15: "Господ\u00adский\nпраздн."
  };
  const compactConditions = {
    c04: "В предпр.\nили попр.",
    c14: "Св. без знака\n+ предпр.\nили попр."
  };
  let data, physicalRows, sourceGrid, columnGroups;
  let mode = "full", zoomed = false, renderedSeriesSize = 0, seriesStarts = [];
  let selectedIds = ["c01", "c06", "c07"], selectedPart = "all";

  function el(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function labelFor(col) {
    return columnGroups.get(col.id).title + " — " + col.context;
  }

  function icons(parent, names) {
    for (const name of names) {
      const image = el("img", undefined, "vm-icon");
      image.src = root.dataset.icons + encodeURIComponent(name);
      image.alt = "";
      parent.append(image);
    }
  }

  function header(col) {
    const node = el("div");
    icons(node, col.icons || (col.icon ? [col.icon] : []));
    node.append(el("strong", col.short), el("div", col.context, "vm-sub"), el("div", col.typikon, "vm-sub"));
    return node;
  }

  function printedLabel(node, full, compact) {
    if (!compact || compact === full) {
      node.append(el("span", full));
      return;
    }
    const short = el("span", compact, "vm-compact-label");
    short.setAttribute("aria-hidden", "true");
    node.append(el("span", full, "vm-full-label"), short);
  }

  function addOption(select, value, text) {
    const option = el("option", text);
    option.value = value;
    select.add(option);
  }

  function buildSourceGrid() {
    const byId = new Map(data.rows.map(row => [row.id, row]));
    physicalRows = data.source_layout.body_bands.map((band, index) => {
      const row = byId.get(band.row_id);
      const source = row.source_bands?.find(part => part.source_band === index);
      const label = source ? source.label : (row.source_label ?? row.section + " — " + row.label);
      return {
        row,
        values: [label, ...(source ? source.texts : row.cells.map(cell => cell.text))],
        parts: source?.cell_parts || {}
      };
    });

    sourceGrid = physicalRows.map((band, row) =>
      band.values.map((_, col) => ({row, col, rowspan: 1, colspan: 1})));

    for (const {row_start, col_start, rowspan, colspan} of data.source_layout.merged_regions) {
      const merged = {row: row_start, col: col_start, rowspan, colspan};
      for (let r = row_start; r < row_start + rowspan; r++) {
        for (let c = col_start; c < col_start + colspan; c++) sourceGrid[r][c] = merged;
      }
    }
  }

  function arrowTargets(text, column) {
    return text.split(" ").map(symbol => ({symbol, column: column + (symbol === "←" ? -1 : 1)}));
  }

  function sourceId(presentation, band, column) {
    const cell = sourceGrid[band][column];
    const first = presentation === "series" ? Math.max(cell.col, seriesStarts[column]) : cell.col;
    return "vm-cell-" + presentation + "-" + cell.row + "-" + first;
  }

  function appendSourceText(node, text, band, column, presentation) {
    if (!arrows.test(text)) {
      node.textContent = text;
      return;
    }
    for (const [index, target] of arrowTargets(text, column).entries()) {
      if (index) node.append(document.createTextNode(" "));
      const link = el("a", target.symbol, "vm-arrow");
      const title = "В исходнике: " + labelFor(data.columns[target.column - 1]);
      link.href = "#" + sourceId(presentation, band, target.column);
      link.setAttribute("aria-label", title);
      link.title = title;
      node.append(link);
    }
  }

  function sourceContents(node, cell, presentation) {
    const values = new Set();
    const parts = [];
    for (let r = cell.row; r < cell.row + cell.rowspan; r++) {
      const band = physicalRows[r];
      for (let c = cell.col; c < cell.col + cell.colspan; c++) {
        const inner = c ? band.parts[data.columns[c - 1].id] : undefined;
        if (inner?.length) parts.push(...inner);
        else if (band.values[c]) values.add(band.values[c]);
      }
    }
    appendSourceText(node, [...values].join("\n"), cell.row, cell.col, presentation);
    if (parts.length) {
      const container = el("div", undefined, "vm-parts");
      parts.forEach(part => container.append(el("div", part, "vm-inner-line")));
      node.append(container);
    }
  }

  function drawSourceTable(target, start, end, presentation) {
    const h = el("thead"), groups = el("tr"), titles = el("tr");
    const rowNames = el("colgroup");
    rowNames.append(el("col", undefined, "vm-names"));
    const colgroups = [rowNames];
    const first = el("th", "Элемент последования", "vm-sticky");
    first.scope = "col";
    first.rowSpan = 2;
    groups.append(first);

    const body = el("tbody");
    const groupStarts = new Set();
    const visible = data.columns.slice(start - 1, end - 1);
    for (const group of data.source_layout.column_groups) {
      const from = Math.max(start, group.from_col);
      const to = Math.min(end, group.from_col + group.colspan);
      if (from >= to) continue;

      const colgroup = el("colgroup");
      for (let c = from; c < to; c++) colgroup.append(el("col"));
      colgroups.push(colgroup);

      const th = el("th", undefined, "vm-group");
      th.scope = "colgroup";
      th.setAttribute("aria-label", group.title);
      if (to - from > 1) th.colSpan = to - from;
      const icon = data.columns[from - 1].icon;
      if (icon) icons(th, [icon]);
      const title = el("span", undefined, "vm-group-label");
      printedLabel(title, group.title, compactGroups[group.from_col]);
      th.append(title);
      groups.append(th);
      groupStarts.add(from);
    }

    for (const [index, col] of visible.entries()) {
      const th = el("th");
      th.scope = "col";
      th.dataset.column = col.id;
      th.setAttribute("aria-label", labelFor(col) + ". " + col.typikon);
      const context = col.icons ? "Святой имеет" : col.context;
      const short = compactConditions[col.id] || (context === "В седмичный день" ? "В седмич\u00adный день" : null);
      printedLabel(th, context, short);
      if (col.icons) {
        const signs = el("div");
        icons(signs, col.icons);
        th.append(signs);
      }
      th.append(el("div", col.typikon, "vm-sub"));
      if (groupStarts.has(index + start) && index) th.dataset.groupStart = "true";
      titles.append(th);
    }

    h.append(groups, titles);
    const columns = [0, ...visible.map((_, index) => start + index)];
    for (const [r, band] of physicalRows.entries()) {
      const tr = el("tr");
      tr.dataset.sourceRow = band.row.id;
      if (r === 0 || physicalRows[r - 1].row.section !== band.row.section) tr.className = "vm-group-start";
      for (const c of columns) {
        const cell = sourceGrid[r][c];
        const firstVisible = c ? Math.max(cell.col, start) : 0;
        if (r !== cell.row || c !== firstVisible) continue;

        const node = c ? el("td") : el("th", undefined, "vm-sticky");
        if (c) {
          node.id = sourceId(presentation, r, c);
          node.dataset.sourceCell = data.columns[c - 1].id;
          if (groupStarts.has(c) && c !== start) node.dataset.groupStart = "true";
        } else {
          node.scope = "row";
        }
        const width = c ? Math.min(end, cell.col + cell.colspan) - c : 1;
        if (width > 1) node.colSpan = width;
        if (cell.rowspan > 1) node.rowSpan = cell.rowspan;
        sourceContents(node, cell, presentation);
        tr.append(node);
      }
      body.append(tr);
    }
    target.replaceChildren(...colgroups, h, body);
  }

  function drawSeries(size) {
    const ranges = [];
    seriesStarts = [];
    for (const group of data.source_layout.column_groups) {
      const limit = group.from_col + group.colspan;
      for (let start = group.from_col; start < limit; start += size) {
        const end = Math.min(start + size, limit);
        ranges.push({group, start, end});
        for (let c = start; c < end; c++) seriesStarts[c] = start;
      }
    }
    const tables = ranges.map(({group, start, end}) => {
      const subtable = el("table", undefined, "vm-source-table vm-series-table");
      subtable.dataset.serviceCount = end - start;
      subtable.dataset.firstColumn = data.columns[start - 1].id;
      subtable.setAttribute("aria-label", group.title + " — " +
        data.columns.slice(start - 1, end - 1).map(col => col.context).join(", "));
      drawSourceTable(subtable, start, end, "series");
      return subtable;
    });
    series.replaceChildren(...tables);
    renderedSeriesSize = size;
  }

  function syncPresentation() {
    const width = root.clientWidth;
    const presentation = zoomed ? "zoom" : width >= fitWidth ? "fit" : "series";
    const font = Math.max(7, Math.min(11, 7 + (width - fitWidth) / 108));
    root.style.setProperty("--vm-fit-size", font.toFixed(2) + "px");
    root.style.setProperty("--vm-zoom-size", scale.value + "px");
    root.dataset.fullDisplay = presentation;
    series.hidden = presentation !== "series";
    scroller.hidden = presentation === "series";
    by("vm-fit").setAttribute("aria-pressed", String(!zoomed));
    by("vm-zoom").setAttribute("aria-pressed", String(zoomed));
    by("vm-scale-control").hidden = !(mode === "selected" || (mode === "full" && zoomed));
    if (zoomed) scroller.tabIndex = 0;
    else scroller.removeAttribute("tabindex");

    if (data && presentation === "series") {
      const size = width >= 440 ? 3 : width >= 330 ? 2 : 1;
      if (size !== renderedSeriesSize) drawSeries(size);
    }
  }

  function logicalEntry(row, col) {
    const cell = row.cells.find(item => item.column_id === col.id);
    const text = cell.kind === "span" ? row.cells.find(item => item.column_id === cell.span_anchor).text : cell.text;
    const note = el("span", text);
    if (arrows.test(text)) {
      const targets = arrowTargets(text, data.columns.indexOf(col) + 1);
      note.append(el("small",
        targets.map(target => target.symbol + " " + labelFor(data.columns[target.column - 1])).join("\n"),
        "vm-arrow-note"));
    }
    return note;
  }

  function drawOne() {
    const panel = by("vm-one");
    const col = data.columns.find(item => item.id === service.value) || data.columns[0];
    const title = el("h3");
    title.append(header(col));
    const top = el("div", undefined, "vm-card");
    top.append(title, el("div", col.group, "vm-sub"));
    panel.replaceChildren(top);
    let section = "";
    for (const row of data.rows) {
      if (section !== row.section) {
        section = row.section;
        panel.append(el("h3", section));
      }
      const card = el("div", undefined, "vm-card"), entry = el("div", undefined, "vm-entry");
      entry.append(logicalEntry(row, col));
      card.append(el("h4", row.label), entry);
      panel.append(card);
    }
  }

  function drawCompare() {
    const panel = by("vm-compare");
    const row = data.rows.find(item => item.id === rowOption.value) || data.rows[0];
    const grid = el("div", undefined, "vm-grid");
    for (const col of data.columns) {
      const card = el("div", undefined, "vm-card"), heading = el("h4"), entry = el("div", undefined, "vm-entry");
      heading.append(header(col));
      entry.append(logicalEntry(row, col));
      card.append(heading, entry);
      grid.append(card);
    }
    panel.replaceChildren(el("h3", row.section + " — " + row.label), grid);
  }

  function saveSelected() {
    try { localStorage.setItem(selectedStorageKey, JSON.stringify({ids: selectedIds, part: selectedPart})); }
    catch (_) {}
  }

  function restoreSelected() {
    try {
      const saved = JSON.parse(localStorage.getItem(selectedStorageKey) || "null");
      if (Array.isArray(saved?.ids)) selectedIds = [...new Set(saved.ids.filter(id => columnGroups.has(id)))];
      if (["all", "Вечерня", "Утреня", "Часы"].includes(saved?.part)) selectedPart = saved.part;
    } catch (_) {}
    by("vm-selected-part").value = selectedPart;
  }

  function selectIds(ids) {
    selectedIds = ids;
    saveSelected();
    drawSelected();
  }

  function shiftSelected(index, direction) {
    const other = index + direction;
    if (other < 0 || other >= selectedIds.length) return;
    const next = [...selectedIds];
    [next[index], next[other]] = [next[other], next[index]];
    selectIds(next);
  }

  function removeButton(col) {
    const button = el("button", "×", "vm-remove-col");
    button.type = "button";
    button.setAttribute("aria-label", "Убрать службу: " + labelFor(col));
    button.addEventListener("click", () => selectIds(selectedIds.filter(id => id !== col.id)));
    return button;
  }

  function drawSelectedControls() {
    const options = by("vm-selected-options"), order = by("vm-selected-order");
    options.replaceChildren();
    order.replaceChildren();
    by("vm-selected-count").textContent = selectedIds.length;
    for (const col of data.columns) {
      const label = el("label", undefined, "vm-checkitem"), checkbox = el("input");
      checkbox.type = "checkbox";
      checkbox.value = col.id;
      checkbox.checked = selectedIds.includes(col.id);
      checkbox.addEventListener("change", () =>
        selectIds(checkbox.checked ? [...selectedIds, col.id] : selectedIds.filter(id => id !== col.id)));
      label.append(checkbox, el("span", labelFor(col)));
      options.append(label);
    }
    for (const [index, id] of selectedIds.entries()) {
      const col = data.columns.find(item => item.id === id);
      const item = el("div", undefined, "vm-orderitem");
      item.append(el("span", labelFor(col), "vm-ordername"));
      for (const [symbol, title, direction] of [["←", "Переместить влево", -1], ["→", "Переместить вправо", 1]]) {
        const button = el("button", symbol);
        button.type = "button";
        button.disabled = direction < 0 ? index === 0 : index === selectedIds.length - 1;
        button.setAttribute("aria-label", title + ": " + labelFor(col));
        button.addEventListener("click", () => shiftSelected(index, direction));
        item.append(button);
      }
      item.append(removeButton(col));
      order.append(item);
    }
  }

  function drawSelectedTable() {
    const selected = by("vm-selected-table");
    const columns = selectedIds.map(id => data.columns.find(col => col.id === id));
    by("vm-selected-empty").hidden = columns.length > 0;
    by("vm-selected-scroller").hidden = !columns.length;
    selected.replaceChildren();
    if (!columns.length) return;

    const thead = el("thead"), headerRow = el("tr");
    const title = el("th", "Элемент последования", "vm-sticky");
    title.scope = "col";
    headerRow.append(title);
    for (const col of columns) {
      const th = el("th");
      th.scope = "col";
      th.append(header(col), removeButton(col));
      headerRow.append(th);
    }
    thead.append(headerRow);
    const tbody = el("tbody");
    let section = "";
    for (const row of data.rows) {
      if (selectedPart !== "all" && row.section !== selectedPart) continue;
      if (section !== row.section) {
        section = row.section;
        const sectionRow = el("tr"), name = el("th", section, "vm-section-heading");
        name.scope = "rowgroup";
        name.colSpan = columns.length + 1;
        sectionRow.append(name);
        tbody.append(sectionRow);
      }
      const tr = el("tr"), name = el("th", row.label, "vm-sticky");
      name.scope = "row";
      tr.append(name);
      for (const col of columns) {
        const td = el("td");
        td.append(logicalEntry(row, col));
        tr.append(td);
      }
      tbody.append(tr);
    }
    selected.append(thead, tbody);
  }

  function drawSelected() {
    drawSelectedControls();
    drawSelectedTable();
  }

  function view(next) {
    mode = next;
    for (const button of root.querySelectorAll("[data-vm-view]")) {
      button.setAttribute("aria-pressed", String(button.dataset.vmView === mode));
    }
    for (const [name, id] of Object.entries(fullViews)) by(id).hidden = name !== mode;
    by("vm-service-control").hidden = mode !== "service";
    by("vm-row-control").hidden = mode !== "compare";
    if (data) {
      if (mode === "service") drawOne();
      if (mode === "compare") drawCompare();
      if (mode === "selected") drawSelected();
    }
    syncPresentation();
  }

  for (const button of root.querySelectorAll("[data-vm-view]")) {
    button.addEventListener("click", () => view(button.dataset.vmView));
  }
  by("vm-fit").addEventListener("click", () => {
    zoomed = false;
    scroller.scrollTo(0, 0);
    syncPresentation();
  });
  by("vm-zoom").addEventListener("click", () => {
    zoomed = true;
    syncPresentation();
  });
  scale.addEventListener("change", syncPresentation);
  service.addEventListener("change", () => { if (data && mode === "service") drawOne(); });
  rowOption.addEventListener("change", () => { if (data && mode === "compare") drawCompare(); });
  by("vm-select-all").addEventListener("click", () => { if (data) selectIds(data.columns.map(col => col.id)); });
  by("vm-select-none").addEventListener("click", () => { if (data) selectIds([]); });
  by("vm-selected-part").addEventListener("change", event => {
    selectedPart = event.target.value;
    if (!data) return;
    saveSelected();
    drawSelectedTable();
  });
  new ResizeObserver(syncPresentation).observe(root);

  async function load() {
    const response = await fetch(root.dataset.source);
    if (!response.ok) throw Error("HTTP " + response.status);
    const loaded = await response.json();
    if (loaded.columns?.length !== 17 || loaded.rows?.length !== 23 ||
        loaded.rows.some(row => row.cells.length !== 17)) throw Error("Неверная структура таблицы");
    data = loaded;

    columnGroups = new Map();
    for (const group of data.source_layout.column_groups) {
      const first = group.from_col - 1;
      for (const col of data.columns.slice(first, first + group.colspan)) columnGroups.set(col.id, group);
    }
    buildSourceGrid();
    drawSourceTable(table, 1, data.columns.length + 1, "full");
    for (const col of data.columns) addOption(service, col.id, labelFor(col));
    for (const row of data.rows) addOption(rowOption, row.id, row.section + " — " + row.label);
    restoreSelected();
    const requestedRow = new URLSearchParams(location.search).get("row");
    if (data.rows.some(row => row.id === requestedRow)) {
      rowOption.value = requestedRow;
      view("compare");
    } else {
      view(mode);
    }
    const anchor = document.getElementById(location.hash.slice(1));
    if (anchor?.dataset.sourceCell) anchor.scrollIntoView();
    by("vm-status").textContent = "";
  }

  load().catch(error => {
    by("vm-status").textContent = "Не удалось загрузить таблицу. Откройте исходную таблицу по ссылке.";
    console.error(error);
  });
})();
