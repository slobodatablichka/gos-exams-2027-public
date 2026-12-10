"use strict";

(() => {
  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function button(text) {
    const node = element("button", text);
    node.type = "button";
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

  function startQuiz(body, quiz, practiceHref) {
    let blockIndex = 0;
    let questionIndex = 0;
    let completed = 0;
    const total = quiz.blocks.reduce((sum, block) => sum + block.questions.length, 0);

    function renderCompletion() {
      const heading = element("h3", "Самопроверка завершена");
      heading.tabIndex = -1;
      const restart = button("Пройти ещё раз");
      restart.addEventListener("click", () => {
        blockIndex = 0;
        questionIndex = 0;
        completed = 0;
        renderQuestion(true);
      });
      body.replaceChildren(heading);
      if (practiceHref) {
        const practice = element("p");
        const link = element("a", "Собрать бдение в тренажёре");
        link.href = practiceHref;
        practice.append(link);
        body.append(practice);
      }
      body.append(restart);
      heading.focus();
    }

    function renderQuestion(focusPrompt = false) {
      const block = quiz.blocks[blockIndex];
      const question = block.questions[questionIndex];
      const source = quiz.sources.get(question.source);
      const heading = element("h3", block.title);
      const progress = element(
        "p",
        "Вопрос " + (completed + 1) + " из " + total,
        "lesson-quiz__progress"
      );
      const group = element("fieldset");
      const prompt = element("legend", question.prompt);
      prompt.tabIndex = -1;
      group.append(prompt);

      const options = question.options.map(option => {
        const choice = button(option.text);
        choice.className = "lesson-quiz__option";
        return choice;
      });
      group.append(...options);

      const hint = element("details", "", "lesson-quiz__hint");
      hint.append(element("summary", "Подсказка"), element("p", question.hint), sourceLink(source));

      const feedback = element("div", "", "lesson-quiz__feedback");
      feedback.tabIndex = -1;
      feedback.setAttribute("role", "status");
      feedback.hidden = true;

      const actions = element("div", "", "lesson-quiz__actions");
      const lastInBlock = questionIndex === block.questions.length - 1;
      const lastInQuiz = lastInBlock && blockIndex === quiz.blocks.length - 1;
      const next = button(lastInQuiz ? "Завершить" : lastInBlock ? "Следующий блок" : "Следующий вопрос");
      next.hidden = true;
      actions.append(next);

      options.forEach((choice, index) => choice.addEventListener("click", () => {
        if (choice.getAttribute("aria-disabled") === "true") return;
        const correct = index === question.correct;
        const verdict = element("strong", correct ? "Верно." : "Пока неверно.");
        const explanation = correct ? question.explanation : question.options[index].feedback;
        const message = element("p");
        message.append(verdict, " " + explanation);
        feedback.replaceChildren(message, sourceLink(source));
        feedback.classList.toggle("is-correct", correct);
        feedback.hidden = false;
        choice.setAttribute("aria-disabled", "true");
        if (correct) {
          options.forEach(option => option.setAttribute("aria-disabled", "true"));
          next.hidden = false;
        }
      }));
      next.addEventListener("click", () => {
        if (lastInQuiz) {
          renderCompletion();
          return;
        }
        completed += 1;
        if (lastInBlock) {
          blockIndex += 1;
          questionIndex = 0;
        } else {
          questionIndex += 1;
        }
        renderQuestion(true);
      });

      body.replaceChildren(heading, progress, group, hint, feedback, actions);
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
        startQuiz(body, readQuiz(await response.json()), panel.dataset.quizPractice);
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
