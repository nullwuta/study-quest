/**
 * Load SI roadmap + enriched topics + quizzes.
 */
(function (global) {
  const SI_PATH = "data/roadmaps/information-systems-m21g9.json";
  const GROK_CACHE_PATH = "data/roadmaps/grok-build.json";
  const TOPICS_PATH = "data/si-topics.json";
  const CICLO0_FALLBACK = "data/ciclo0-topics.json";
  const GROK_BRIDGE_PATH = "data/grok-bridge.json";
  const GRADE_PATH = "data/grade-map.json";
  const QUIZ_PATH = "data/si-quizzes.json";
  const QUIZ_FALLBACK = "data/ciclo0-quizzes.json";
  const PROJECTS_PATH = "data/projects.json";
  const CATALOG_PATH = "data/roadmap-catalog.json";

  async function fetchJson(path) {
    const res = await fetch(path, { cache: "no-store" });
    if (!res.ok) throw new Error(`Falha ao carregar ${path}: ${res.status}`);
    return res.json();
  }

  async function fetchJsonOptional(path) {
    try {
      return await fetchJson(path);
    } catch (_) {
      return null;
    }
  }

  async function loadAll(study) {
    const paths = study || {
      tree: SI_PATH,
      topics: TOPICS_PATH,
      quizzes: QUIZ_PATH,
      projects: PROJECTS_PATH,
      grokBridge: GROK_BRIDGE_PATH,
      gradeMap: GRADE_PATH,
      kind: "si"
    };
    const isSi = !study || study.kind === "si" || study.id === "information-systems";
    const [
      si,
      topicsPrimary,
      ciclo0,
      grokBridge,
      grade,
      quizzesPrimary,
      quizzesFb,
      grokCache,
      projects,
      catalog
    ] = await Promise.all([
      fetchJson(paths.tree || SI_PATH),
      fetchJsonOptional(paths.topics || TOPICS_PATH),
      isSi ? fetchJsonOptional(CICLO0_FALLBACK) : Promise.resolve(null),
      paths.grokBridge ? fetchJsonOptional(paths.grokBridge) : Promise.resolve(null),
      paths.gradeMap ? fetchJsonOptional(paths.gradeMap) : Promise.resolve(null),
      fetchJsonOptional(paths.quizzes || QUIZ_PATH),
      isSi ? fetchJsonOptional(QUIZ_FALLBACK) : Promise.resolve(null),
      isSi ? fetchJsonOptional(GROK_CACHE_PATH) : Promise.resolve(null),
      fetchJsonOptional(paths.projects || PROJECTS_PATH),
      fetchJsonOptional(CATALOG_PATH)
    ]);

    const topics = topicsPrimary || ciclo0;
    if (!topics || !topics.nodes) {
      throw new Error("Nenhum conteúdo de aulas para este estudo");
    }

    return {
      si,
      topics,
      ciclo0: topics, // backward compat aliases
      grokBridge: grokBridge || { steps: [] },
      grade: grade || { modules: [] },
      quizzes: quizzesPrimary ||
        quizzesFb || { questions: {}, xpPerCorrect: 15, xpPerfectBonus: 40 },
      grokCache,
      projects: projects || { version: 1, xpPass: 120, projects: [] },
      catalog: catalog || { version: 1, roadmaps: [], count: 0 },
      study: paths
    };
  }

  function nodeContent(topics, nodeId) {
    return (topics && topics.nodes && topics.nodes[nodeId]) || null;
  }

  function flattenLeaves(tree) {
    const out = [];
    for (const sec of tree.sections || []) {
      for (const topic of sec.topics || []) {
        for (const child of topic.children || []) {
          out.push({ ...child, sectionId: sec.id, topicId: topic.id });
        }
      }
    }
    return out;
  }

  /** Seções do estudo ativo. SI ainda insere Grok Build depois de Foundations. */
  function journeySections(si, grokBridge) {
    const secs = (si.sections || []).map((s) => ({ ...s, topics: (s.topics || []).map((t) => ({ ...t })) }));
    const grokSteps = (grokBridge && grokBridge.steps) || [];
    if (grokSteps.length) {
      const grokSec = {
        id: "grok-bridge",
        title: "Grok Build",
        unlockedByDefault: false,
        topics: [
          {
            id: "grok-bridge-core",
            title: "Ponte Ciclo 0",
            children: grokSteps.map((s) => ({ id: s.id, title: s.title }))
          }
        ]
      };
      const idx = secs.findIndex((s) => s.id === "foundations");
      if (idx >= 0) secs.splice(idx + 1, 0, grokSec);
      else secs.unshift(grokSec);
    }
    return secs;
  }

  function lessonDone(progress, id, quizzes, quizVersion) {
    const cleared = global.SQGates
      ? SQGates.isCleared(progress, id)
      : SQGamification.isLeafDone(progress, id);
    const quizOk =
      !quizzes || !global.SQGates ? true : SQGates.lessonQuizPassed(progress, id, quizVersion);
    return !!(cleared && quizOk);
  }

  function sectionLessons(sec, progress, quizzes, quizVersion) {
    const lessons = [];
    for (const topic of (sec && sec.topics) || []) {
      for (const child of topic.children || []) {
        lessons.push({
          id: child.id,
          title: child.title || child.id,
          sectionId: sec.id,
          sectionTitle: sec.title,
          topicTitle: topic.title || topic.id,
          done: lessonDone(progress, child.id, quizzes, quizVersion),
          learning: ((progress && progress.nodes) || {})[child.id] === "learning"
        });
      }
    }
    return lessons;
  }

  function sectionLessonProgress(sec, progress, quizzes, quizVersion) {
    const lessons = sectionLessons(sec, progress, quizzes, quizVersion);
    return {
      done: lessons.filter((l) => l.done).length,
      total: lessons.length,
      lessons
    };
  }

  function lessonsForDiscipline(discipline, tree, progress, quizzes, quizVersion) {
    const topics = {};
    const sections = {};
    const byLesson = {};
    for (const sec of tree.sections || []) {
      sections[sec.title] = sec;
      for (const topic of sec.topics || []) {
        topics[topic.id] = { sec, topic };
        for (const child of topic.children || []) {
          byLesson[child.id] = { sec, topic, child };
        }
      }
    }
    const lessons = [];
    const seen = new Set();
    const pushLesson = (sec, topic, child) => {
      if (!child || seen.has(child.id)) return;
      seen.add(child.id);
      lessons.push({
        id: child.id,
        title: child.title || child.id,
        sectionId: sec.id,
        sectionTitle: sec.title,
        topicTitle: topic.title || topic.id,
        done: lessonDone(progress, child.id, quizzes, quizVersion),
        learning: ((progress && progress.nodes) || {})[child.id] === "learning"
      });
    };
    const topicIds = discipline.siTopics || [];
    const lessonIds = discipline.siLessons || [];
    const sectionTitles = discipline.siSections || [];
    if (!topicIds.length && !lessonIds.length && !sectionTitles.length) {
      return lessons;
    }
    if (topicIds.length || lessonIds.length) {
      topicIds.forEach((topicId) => {
        const hit = topics[topicId];
        if (!hit) return;
        for (const child of hit.topic.children || []) pushLesson(hit.sec, hit.topic, child);
      });
      lessonIds.forEach((lessonId) => {
        const hit = byLesson[lessonId];
        if (hit) pushLesson(hit.sec, hit.topic, hit.child);
      });
      return lessons;
    }
    (discipline.siSections || []).forEach((title) => {
      const sec = sections[title];
      if (!sec) return;
      sectionLessons(sec, progress, quizzes, quizVersion).forEach((lesson) => {
        if (seen.has(lesson.id)) return;
        seen.add(lesson.id);
        lessons.push(lesson);
      });
    });
    return lessons;
  }

  function gradeCoverage(grade, tree, progress, quizzes, projectsPack, quizVersion) {
    const disciplines = [];
    for (const mod of grade.modules || []) {
      for (const d of mod.disciplines || []) {
        if (d.skip) {
          disciplines.push({
            ...d,
            module: mod.name,
            covered: false,
            skipped: true,
            pct: null
          });
          continue;
        }
        const lessons = lessonsForDiscipline(d, tree, progress, quizzes, quizVersion);
        const gap = d.gap || "";
        if (!lessons.length) {
          disciplines.push({
            ...d,
            module: mod.name,
            covered: false,
            skipped: false,
            lacuna: true,
            partial: false,
            pct: null,
            doneLessons: 0,
            totalLessons: 0,
            lessons: [],
            gap
          });
          continue;
        }
        const done = lessons.filter((lesson) => lesson.done).length;
        const total = lessons.length;
        const pct = total ? Math.round((done / total) * 100) : 0;
        disciplines.push({
          ...d,
          module: mod.name,
          covered: pct === 100 && !gap,
          skipped: false,
          lacuna: false,
          partial: !!gap,
          pct,
          doneLessons: done,
          totalLessons: total,
          lessons,
          gap
        });
      }
    }
    const measured = disciplines.filter((d) => !d.skipped && !d.lacuna);
    const gapCount = disciplines.filter((d) => d.lacuna).length;
    const avg =
      measured.length === 0
        ? 0
        : Math.round(measured.reduce((s, d) => s + (d.pct || 0), 0) / measured.length);
    return { disciplines, averagePct: avg, gapCount, measuredCount: measured.length };
  }

  global.SQRoadmap = {
    loadAll,
    nodeContent,
    flattenLeaves,
    journeySections,
    gradeCoverage,
    SI_PATH,
    TOPICS_PATH
  };
})(window);
