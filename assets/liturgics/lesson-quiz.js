"use strict";

(() => {
  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function button(text, type = "button") {
    const node = element("button", text);
    node.type = type;
    return node;
  }

  function sourceLink(source) {
    const link = element("a", source.label);
    link.href = source.href;
    const url = new URL(link.href);
    if (url.origin !== location.origin || url.pathname !== location.pathname || url.search !== location.search) {
      link.target = "_blank";
      link.rel = "noopener";
    }
    return link;
  }

  function readQuiz(data) {
    const sources = new Map();
    for (const [key, source] of Object.entries(data.sources)) {
      const url = new URL(source.href, location.href);
      if (!source.label || !["http:", "https:"].includes(url.protocol)) {
        throw new Error("Invalid quiz source");
      }
      sources.set(key, { label: source.label, href: url.href });
    }

    const valid = Array.isArray(data.blocks) && data.blocks.length && data.blocks.every(block =>
      block.title && Array.isArray(block.questions) && block.questions.length && block.questions.every(question =>
        question.prompt && question.hint && question.explanation && sources.has(question.source) &&
        Array.isArray(question.options) && question.options.length >= 2 &&
        Number.isInteger(question.correct) && question.correct >= 0 && question.correct < question.options.length &&
        question.options.every((option, index) => option.text && (index === question.correct || option.feedback))
      )
    );
    if (!valid) throw new Error("Invalid quiz questions");
    return { blocks: data.blocks, sources };
  }

  function startQuiz(body, quiz) {
    let blockIndex = 0;
    let questionIndex = 0;

    function renderCompletion() {
      const heading = element("h3", "Самопроверка завершена");
      heading.tabIndex = -1;
      const restart = button("Пройти ещё раз");
      restart.addEventListener("click", () => {
        blockIndex = 0;
        questionIndex = 0;
        renderQuestion(true);
      });
      body.replaceChildren(heading, restart);
      heading.focus();
    }

    function renderQuestion(focusPrompt = false) {
      const block = quiz.blocks[blockIndex];
      const question = block.questions[questionIndex];
      const source = quiz.sources.get(question.source);
      const heading = element("h3", block.title);
      const progress = element(
        "p",
        "Вопрос " + (questionIndex + 1) + " из " + block.questions.length,
        "lesson-quiz__progress"
      );
      const form = element("form");
      const group = element("fieldset");
      const prompt = element("legend", question.prompt);
      prompt.tabIndex = -1;
      group.append(prompt);

      question.options.forEach((option, index) => {
        const label = element("label", "", "lesson-quiz__option");
        const input = element("input");
        input.type = "radio";
        input.name = "answer";
        input.value = String(index);
        label.append(input, element("span", option.text));
        group.append(label);
      });

      const hint = element("details", "", "lesson-quiz__hint");
      hint.append(element("summary", "Подсказка"), element("p", question.hint), sourceLink(source));

      const feedback = element("div", "", "lesson-quiz__feedback");
      feedback.tabIndex = -1;
      feedback.setAttribute("role", "status");
      feedback.hidden = true;

      const actions = element("div", "", "lesson-quiz__actions");
      const check = button("Проверить ответ", "submit");
      check.disabled = true;
      const retry = button("Попробовать ещё раз");
      retry.hidden = true;
      const lastInBlock = questionIndex === block.questions.length - 1;
      const lastInQuiz = lastInBlock && blockIndex === quiz.blocks.length - 1;
      const next = button(lastInQuiz ? "Завершить" : lastInBlock ? "Следующий блок" : "Следующий вопрос");
      next.hidden = true;
      actions.append(check, retry, next);
      form.append(group, hint, feedback, actions);

      group.addEventListener("change", () => {
        check.disabled = false;
      });
      form.addEventListener("submit", event => {
        event.preventDefault();
        const selected = group.querySelector("input:checked");
        if (!selected || group.disabled) return;

        const index = Number(selected.value);
        const correct = index === question.correct;
        const verdict = element("strong", correct ? "Верно." : "Пока неверно.");
        const explanation = correct ? question.explanation : question.options[index].feedback;
        const message = element("p");
        message.append(verdict, " " + explanation);
        feedback.replaceChildren(message, sourceLink(source));
        feedback.classList.toggle("is-correct", correct);
        feedback.hidden = false;
        group.disabled = true;
        check.hidden = true;
        retry.hidden = correct;
        next.hidden = !correct;
        feedback.focus();
      });
      retry.addEventListener("click", () => renderQuestion(true));
      next.addEventListener("click", () => {
        if (lastInQuiz) {
          renderCompletion();
          return;
        }
        if (lastInBlock) {
          blockIndex += 1;
          questionIndex = 0;
        } else {
          questionIndex += 1;
        }
        renderQuestion(true);
      });

      body.replaceChildren(heading, progress, form);
      if (focusPrompt) prompt.focus();
    }

    renderQuestion();
  }

  document.querySelectorAll("details[data-lesson-quiz]").forEach(panel => {
    const body = panel.querySelector("[data-quiz-body]");
    let loading = false;
    let started = false;

    async function openQuiz() {
      if (started || loading) return;
      loading = true;
      const loadingMessage = element("p", "Открываем вопросы…");
      loadingMessage.setAttribute("role", "status");
      body.replaceChildren(loadingMessage);
      try {
        const response = await fetch(panel.dataset.lessonQuiz);
        if (!response.ok) throw new Error("Quiz HTTP " + response.status);
        startQuiz(body, readQuiz(await response.json()));
        started = true;
      } catch {
        const error = element("p", "Не удалось открыть вопросы.");
        error.setAttribute("role", "status");
        const retry = button("Повторить загрузку");
        retry.addEventListener("click", openQuiz);
        body.replaceChildren(error, retry);
      } finally {
        loading = false;
      }
    }

    panel.addEventListener("toggle", () => {
      if (panel.open) openQuiz();
    });
    if (panel.open) openQuiz();
  });
})();
