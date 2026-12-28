const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { loadQuestJs } = require("./load-quest-js");

const VERSION = 13;

function fixture() {
  const sections = [
    {
      id: "foundations",
      title: "Foundations",
      topics: [
        {
          id: "core",
          title: "Core",
          children: [
            { id: "data", title: "Data" },
            { id: "info", title: "Information" }
          ]
        },
        {
          id: "types",
          title: "Types",
          children: [{ id: "tps", title: "TPS" }]
        }
      ]
    },
    {
      id: "grok-bridge",
      title: "Grok",
      topics: [
        {
          id: "grok-core",
          title: "Ponte",
          children: [{ id: "grok-1", title: "Grok 1" }]
        }
      ]
    },
    {
      id: "cidadania",
      title: "Cidadania",
      optional: true,
      topics: [
        {
          id: "cidadania-bloco",
          title: "Cidadania",
          children: [{ id: "cidadania-1", title: "Cidadania" }]
        }
      ]
    }
  ];
  const quizzes = {
    version: VERSION,
    topics: {
      core: { questions: [{ id: "core::c0" }] },
      types: { questions: [{ id: "types::c0" }] },
      "grok-core": { questions: [{ id: "grok-core::c0" }] },
      "cidadania-bloco": { questions: [{ id: "cidadania-bloco::c0" }] }
    }
  };
  const projects = {
    projects: [
      { id: "proj-foundations", afterSectionId: "foundations" },
      { id: "proj-grok", afterSectionId: "grok-bridge" },
      { id: "proj-cidadania", afterSectionId: "cidadania" }
    ]
  };
  return { sections, quizzes, projects };
}

function progress(partial = {}) {
  return {
    nodes: {},
    quizAnswered: {},
    topicQuizzes: {},
    projects: {},
    ...partial
  };
}

function passLesson(p, id, version = VERSION) {
  p.nodes[id] = "done";
  p.quizAnswered[id] = { correct: true, gatePassed: true, v: version };
}

function passTopic(p, topicId, version = VERSION) {
  p.topicQuizzes[topicId] = { passed: true, score: 3, v: version };
}

function leafOpen(G, sections, quizzes, projects, p, sectionIndex, topicIndex, childIndex) {
  const sec = sections[sectionIndex];
  return G.leafUnlocked(
    sec,
    sec.topics[topicIndex],
    topicIndex,
    childIndex,
    sectionIndex,
    sections,
    p,
    quizzes,
    projects,
    VERSION
  );
}

describe("gates.js", () => {
  const ctx = loadQuestJs();
  const G = ctx.SQGates;

  it("libera a primeira aula e segura a seguinte até Done e quiz", () => {
    const { sections, quizzes, projects } = fixture();
    const p = progress();
    assert.equal(leafOpen(G, sections, quizzes, projects, p, 0, 0, 0), true);
    assert.equal(leafOpen(G, sections, quizzes, projects, p, 0, 0, 1), false);

    p.nodes.data = "done";
    assert.equal(leafOpen(G, sections, quizzes, projects, p, 0, 0, 1), false);

    p.quizAnswered.data = { correct: true, gatePassed: true, v: VERSION };
    assert.equal(leafOpen(G, sections, quizzes, projects, p, 0, 0, 1), true);
  });

  it("Skip e learning não liberam a próxima aula", () => {
    const { sections, quizzes, projects } = fixture();
    const p = progress({ nodes: { data: "learning" } });
    assert.equal(G.isCleared(p, "data"), false);
    assert.equal(leafOpen(G, sections, quizzes, projects, p, 0, 0, 1), false);
  });

  it("quiz de versão antiga não mantém o gate", () => {
    const { sections, quizzes, projects } = fixture();
    const p = progress();
    passLesson(p, "data", VERSION - 1);
    assert.equal(G.lessonQuizPassed(p, "data", VERSION), false);
    assert.equal(leafOpen(G, sections, quizzes, projects, p, 0, 0, 1), false);
  });

  it("erro na revisão não derruba o gate já passado", () => {
    const p = progress({
      quizAnswered: {
        data: { correct: true, gatePassed: true, reviewWrong: true, v: VERSION }
      }
    });
    assert.equal(G.lessonQuizPassed(p, "data", VERSION), true);
  });

  it("bloco seguinte só abre depois do quiz do bloco anterior", () => {
    const { sections, quizzes, projects } = fixture();
    const p = progress();
    passLesson(p, "data");
    passLesson(p, "info");
    assert.equal(G.topicUnlocked(sections[0], 1, 0, sections, p, quizzes, projects, VERSION), false);

    passTopic(p, "core");
    assert.equal(G.topicUnlocked(sections[0], 1, 0, sections, p, quizzes, projects, VERSION), true);
    assert.equal(leafOpen(G, sections, quizzes, projects, p, 0, 1, 0), true);
  });

  it("seção seguinte exige aulas, quizzes e desafio da seção anterior", () => {
    const { sections, quizzes, projects } = fixture();
    const p = progress();
    passLesson(p, "data");
    passLesson(p, "info");
    passTopic(p, "core");
    passLesson(p, "tps");
    passTopic(p, "types");
    assert.equal(G.sectionFullyValidated(sections[0], p, quizzes, VERSION), true);
    assert.equal(G.sectionUnlocked(sections, 1, p, quizzes, projects, VERSION), false);

    p.projects["proj-foundations"] = { passed: true };
    assert.equal(G.sectionUnlocked(sections, 1, p, quizzes, projects, VERSION), true);
  });

  it("seção opcional segue a seção anterior, inclusive o desafio", () => {
    const { sections, quizzes, projects } = fixture();
    const p = progress();
    for (const id of ["data", "info", "tps"]) passLesson(p, id);
    passTopic(p, "core");
    passTopic(p, "types");
    p.projects["proj-foundations"] = { passed: true };
    assert.equal(G.sectionUnlocked(sections, 2, p, quizzes, projects, VERSION), false);

    passLesson(p, "grok-1");
    passTopic(p, "grok-core");
    p.projects["proj-grok"] = { passed: true };
    assert.equal(G.sectionUnlocked(sections, 2, p, quizzes, projects, VERSION), true);
  });

  it("catálogo exige a Trilha 0 completa e ignora seção opcional", () => {
    const { sections, quizzes, projects } = fixture();
    const p = progress();
    for (const id of ["data", "info", "tps"]) passLesson(p, id);
    passTopic(p, "core");
    passTopic(p, "types");
    p.projects["proj-foundations"] = { passed: true };
    assert.equal(G.trilha0Complete(sections, p, quizzes, projects, VERSION), false);

    passLesson(p, "grok-1");
    passTopic(p, "grok-core");
    p.projects["proj-grok"] = { passed: true };
    assert.equal(G.trilha0Complete(sections, p, quizzes, projects, VERSION), true);
    assert.equal(G.sectionFullyValidated(sections[2], p, quizzes, VERSION), false);
  });
});
