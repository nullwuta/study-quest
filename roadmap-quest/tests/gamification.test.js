const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { loadQuestJs } = require("./load-quest-js");

function tree() {
  return {
    sections: [
      {
        id: "foundations",
        topics: [
          {
            id: "core",
            children: [
              { id: "data", title: "Data" },
              { id: "info", title: "Information" }
            ]
          }
        ]
      }
    ]
  };
}

describe("gamification.js", () => {
  const ctx = loadQuestJs();
  const Gam = ctx.SQGamification;

  it("aula concluída soma os minutos da aula", () => {
    const progress = Gam.defaultProgress();
    const result = Gam.setNodeStatus(progress, tree(), "data", "done", {
      data: { estimatedMinutes: 16 }
    });
    assert.equal(result.awarded, 16);
    assert.equal(result.progress.xp, 16);
    assert.equal(result.progress.lessonXp, 16);
    assert.equal(result.progress.nodes.data, "done");
  });

  it("Skip não soma XP de aula", () => {
    const progress = Gam.defaultProgress();
    const result = Gam.setNodeStatus(progress, tree(), "data", "learning", {
      data: { estimatedMinutes: 16 }
    });
    assert.equal(result.awarded, 0);
    assert.equal(result.progress.xp, 0);
    assert.equal(Gam.isLeafDone(result.progress, "data"), false);
  });

  it("fechar o tema e a seção soma os bônus de bloco", () => {
    let progress = Gam.defaultProgress();
    progress = Gam.setNodeStatus(progress, tree(), "data", "done", {
      data: { estimatedMinutes: 16 },
      info: { estimatedMinutes: 16 }
    }).progress;
    const closed = Gam.setNodeStatus(progress, tree(), "info", "done", {
      data: { estimatedMinutes: 16 },
      info: { estimatedMinutes: 16 }
    });
    assert.equal(closed.awarded, 16 + 30 + 100);
    assert.equal(closed.progress.xp, 16 + 16 + 30 + 100);
  });

  it("quiz da aula e quiz do bloco somam XP de quiz, sem minuto de aula", () => {
    let progress = Gam.defaultProgress();
    progress = Gam.awardQuizXp(progress, 15);
    progress = Gam.awardQuizXp(progress, 45);
    assert.equal(progress.quizXp, 60);
    assert.equal(progress.xp, 60);
    assert.equal(progress.todayMinutes, 0);
    assert.equal(progress.lessonXp, 0);
  });

  it("desafio da seção soma XP de projeto", () => {
    const progress = Gam.awardProjectXp(Gam.defaultProgress(), 100);
    assert.equal(progress.projectXp, 100);
    assert.equal(progress.xp, 100);
  });

  it("gastar na loja reduz o saldo e mantém o nível", () => {
    let progress = Gam.defaultProgress();
    progress.xp = 1300;
    progress.level = Gam.levelForXp(progress.xp).id;
    progress.todayMinutes = 40;
    progress.studyBeforeSpend = true;
    const bought = Gam.buyReward(progress, { id: "delivery", name: "Pedir delivery", cost: 480 });
    assert.equal(bought.ok, true);
    assert.equal(bought.progress.xp, 1300);
    assert.equal(bought.progress.spentXp, 480);
    assert.equal(Gam.availableXp(bought.progress), 820);
    assert.equal(bought.progress.level, "junior");
    assert.equal(Gam.levelForXp(bought.progress.xp).id, "junior");
  });
});
