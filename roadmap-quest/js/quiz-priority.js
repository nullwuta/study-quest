/**
 * Ordem da revisão na aba Quiz.
 * Não altera o gate da aula: só escolhe a fila quando a pessoa pede prioridade.
 */
(function (global) {
  function stamp(rec) {
    const raw = (rec && (rec.reviewWrongAt || rec.at)) || "";
    const ms = Date.parse(raw);
    return Number.isFinite(ms) ? ms : 0;
  }

  function shuffle(list, random) {
    const out = list.slice();
    for (let i = out.length - 1; i > 0; i--) {
      const j = Math.floor(random() * (i + 1));
      const tmp = out[i];
      out[i] = out[j];
      out[j] = tmp;
    }
    return out;
  }

  function prioritizeReview(items, answered, options) {
    const list = Array.isArray(items) ? items.slice() : [];
    const recs = answered || {};
    const random = (options && options.random) || Math.random;
    if (!options || !options.prioritize) return shuffle(list, random);

    const wrong = [];
    const wrongTopics = new Set();
    for (const item of list) {
      const rec = recs[item.id] || {};
      if (rec.reviewWrong) {
        wrong.push(item);
        if (item.topicId) wrongTopics.add(item.topicId);
      }
    }
    wrong.sort((a, b) => stamp(recs[b.id]) - stamp(recs[a.id]));

    const wrongIds = new Set(wrong.map((item) => item.id));
    const neighbors = [];
    const rest = [];
    for (const item of list) {
      if (wrongIds.has(item.id)) continue;
      if (item.topicId && wrongTopics.has(item.topicId)) neighbors.push(item);
      else rest.push(item);
    }
    return wrong.concat(shuffle(neighbors, random), shuffle(rest, random));
  }

  global.SQQuizPriority = { prioritizeReview };
})(window);
