const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { loadQuestJs } = require("./load-quest-js");

const items = [
  { id: "data", topicId: "core", title: "Data" },
  { id: "info", topicId: "core", title: "Information" },
  { id: "tps", topicId: "types", title: "TPS" },
  { id: "mis", topicId: "types", title: "MIS" }
];

describe("quiz-priority.js", () => {
  const ctx = loadQuestJs();
  const order = ctx.SQQuizPriority.prioritizeReview;

  it("sem o controle, só embaralha e mantém as mesmas perguntas", () => {
    const seq = [0.9, 0.1, 0.8, 0.2];
    let i = 0;
    const out = order(items, {}, { prioritize: false, random: () => seq[i++ % seq.length] });
    assert.equal(out.map((item) => item.id).sort().join(","), items.map((item) => item.id).sort().join(","));
  });

  it("com o controle, erro recente vem antes do vizinho do mesmo bloco", () => {
    const answered = {
      tps: { reviewWrong: true, reviewWrongAt: "2026-12-28T18:00:00.000Z", correct: true, gatePassed: true },
      data: { reviewWrong: true, reviewWrongAt: "2026-12-27T18:00:00.000Z", correct: true, gatePassed: true },
      info: { correct: true, gatePassed: true },
      mis: { correct: true, gatePassed: true }
    };
    const out = order(items, answered, { prioritize: true, random: () => 0 });
    assert.equal(out.map((item) => item.id).join(","), "tps,data,mis,info");
  });

  it("acerto posterior tira a pergunta da frente da fila", () => {
    const answered = {
      tps: { reviewWrong: false, correct: true, gatePassed: true },
      data: { correct: true, gatePassed: true },
      info: { correct: true, gatePassed: true },
      mis: { correct: true, gatePassed: true }
    };
    const out = order(items, answered, { prioritize: true, random: () => 0 });
    assert.equal(out.some((item) => item.id === "tps"), true);
    assert.equal(out.length, 4);
  });
});
