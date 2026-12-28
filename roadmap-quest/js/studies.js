/**
 * Registro de estudos + fatia de progresso por trilha.
 * XP, sequência, loja e heatmap ficam globais.
 */
(function (global) {
  const REGISTRY_PATH = "data/studies.json";
  const STUDY_KEYS = [
    "nodes",
    "projects",
    "quizAnswered",
    "topicQuizzes",
    "resourceChecks",
    "remoteDone",
    "lessonFocusMin",
    "quizBankVersion",
    "resumeLessonId"
  ];

  let registry = null;

  function emptySlice() {
    return {
      nodes: {},
      projects: {},
      quizAnswered: {},
      topicQuizzes: {},
      resourceChecks: {},
      remoteDone: {},
      lessonFocusMin: {},
      quizBankVersion: null,
      resumeLessonId: null
    };
  }

  function snapshot(progress) {
    const slice = emptySlice();
    const src = progress || {};
    STUDY_KEYS.forEach((key) => {
      const fallback = emptySlice()[key];
      slice[key] = src[key] == null ? fallback : src[key];
    });
    return JSON.parse(JSON.stringify(slice));
  }

  function applySlice(progress, slice) {
    const src = slice || emptySlice();
    STUDY_KEYS.forEach((key) => {
      const fallback = emptySlice()[key];
      progress[key] = src[key] == null ? fallback : src[key];
    });
    return progress;
  }

  function flush(progress) {
    if (!progress) return progress;
    if (!progress.activeStudyId) progress.activeStudyId = "information-systems";
    if (!progress.studies || typeof progress.studies !== "object") progress.studies = {};
    progress.studies[progress.activeStudyId] = snapshot(progress);
    return progress;
  }

  function migrate(progress) {
    if (!progress) return progress;
    if (!progress.studies || typeof progress.studies !== "object") progress.studies = {};
    if (!progress.activeStudyId) progress.activeStudyId = "information-systems";
    if (!progress.studies["information-systems"] && progress.nodes) {
      progress.studies["information-systems"] = snapshot(progress);
    }
    const active = progress.activeStudyId;
    if (progress.studies[active]) applySlice(progress, progress.studies[active]);
    else progress.studies[active] = snapshot(progress);
    return progress;
  }

  function switchStudy(progress, studyId) {
    flush(progress);
    progress.activeStudyId = studyId || "information-systems";
    if (!progress.studies[progress.activeStudyId]) {
      progress.studies[progress.activeStudyId] = emptySlice();
    }
    applySlice(progress, progress.studies[progress.activeStudyId]);
    return progress;
  }

  function studyDoneCount(progress, studyId) {
    const slice =
      progress && progress.activeStudyId === studyId
        ? snapshot(progress)
        : (progress && progress.studies && progress.studies[studyId]) || emptySlice();
    const nodes = slice.nodes || {};
    let done = 0;
    Object.keys(nodes).forEach((id) => {
      if (nodes[id] === "done") done += 1;
    });
    return done;
  }

  async function loadRegistry() {
    const res = await fetch(REGISTRY_PATH, { cache: "no-store" });
    if (!res.ok) throw new Error("Falha ao carregar data/studies.json");
    registry = await res.json();
    if (!registry.studies) registry.studies = [];
    return registry;
  }

  function getRegistry() {
    return registry || { defaultStudyId: "information-systems", studies: [] };
  }

  function findStudy(id) {
    const list = getRegistry().studies || [];
    return list.find((s) => s.id === id) || list[0] || null;
  }

  function activeStudy(progress) {
    const id = (progress && progress.activeStudyId) || getRegistry().defaultStudyId || "information-systems";
    return findStudy(id) || findStudy("information-systems");
  }

  global.SQStudies = {
    loadRegistry,
    getRegistry,
    findStudy,
    activeStudy,
    migrate,
    flush,
    switchStudy,
    snapshot,
    studyDoneCount,
    emptySlice
  };
})(window);
