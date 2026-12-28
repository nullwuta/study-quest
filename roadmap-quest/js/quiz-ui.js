/**
 * Aba Quiz (revisão). Gates de aula/bloco continuam em app.js (usam o painel detail).
 * Montado via SQQuizUI.mount(ctx) — opcional; se não montar, app.js usa as funções locais.
 */
(function (global) {
  let ctx = null;

  function c() {
    if (!ctx) throw new Error("SQQuizUI: mount() primeiro");
    return ctx;
  }

  function mount(api) {
    ctx = api;
  }

  function availableQuizItems() {
    const { state, leaves, lessonQuizPassed } = c();
    const bank = (state.data.quizzes && state.data.quizzes.questions) || {};
    return leaves()
      .filter((l) => lessonQuizPassed(l.id) && bank[l.id])
      .map((l) => ({
        id: l.id,
        title: l.title,
        topicTitle: l.topicTitle,
        topicId: l.topicId,
        q: bank[l.id],
        already: true
      }));
  }

  function renderQuizHome() {
    const { $, state, fmt } = c();
    const items = availableQuizItems();
    const lead = $("#quiz-lead");
    if (lead) {
      if (!items.length) {
        lead.textContent = "Acerte o quiz da aula na jornada para liberar a revisão.";
      } else if (state.quizPrioritize) {
        lead.textContent = `Revisão de ${items.length} aula(s). Prioridade: erros recentes, depois o mesmo bloco. Errar aqui não trava a trilha.`;
      } else {
        lead.textContent = `Revisão de ${items.length} aula(s) com o quiz do gate já certo. Errar aqui não trava a trilha.`;
      }
    }
    const prioritize = $("#quiz-prioritize");
    if (prioritize) prioritize.checked = !!state.quizPrioritize;
    const stats = $("#quiz-stats");
    if (stats) {
      stats.innerHTML = `
      <div class="chip">Disponíveis <strong>${items.length}</strong></div>
      <div class="chip">Quiz XP <strong>${fmt(state.progress.quizXp || 0)}</strong></div>`;
    }
    const start = $("#quiz-start");
    if (start) start.disabled = items.length === 0;
    if (!state.quiz.queue.length) {
      const card = $("#quiz-card");
      const res = $("#quiz-result");
      if (card) card.hidden = true;
      if (res) res.hidden = true;
    }
  }

  global.SQQuizUI = {
    mount,
    availableQuizItems,
    renderQuizHome
  };
})(window);
