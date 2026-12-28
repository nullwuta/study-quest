/**
 * Regras de unlock da Trilha 0 (puras — sem DOM).
 * app.js passa progress / quizzes / sections.
 */
(function (global) {
  function isCleared(progress, id) {
    return ((progress && progress.nodes) || {})[id] === "done";
  }

  function lessonQuizPassed(progress, id, quizVersion) {
    const rec = (progress && progress.quizAnswered && progress.quizAnswered[id]) || null;
    if (!rec) return false;
    // Gate fica liberado depois do primeiro acerto da versão atual.
    // Revisão na aba Quiz não pode derrubar a trilha.
    const passed = !!(rec.correct || rec.gatePassed);
    if (!passed) return false;
    const v = quizVersion || 0;
    if (!v) return true;
    if (rec.v != null && rec.v !== v) return false;
    return true;
  }

  function topicQuizPassed(progress, topicId, quizVersion) {
    const rec = (progress && progress.topicQuizzes && progress.topicQuizzes[topicId]) || null;
    if (!(rec && rec.passed)) return false;
    const v = quizVersion || 0;
    if (!v) return true;
    if (rec.v != null && rec.v !== v) return false;
    return true;
  }

  function topicQuizBank(quizzes, topicId) {
    return (quizzes && quizzes.topics && quizzes.topics[topicId]) || null;
  }

  function sectionFullyValidated(sec, progress, quizzes, quizVersion) {
    for (const topic of sec.topics || []) {
      const kids = topic.children || [];
      if (
        !kids.every(
          (c) => isCleared(progress, c.id) && lessonQuizPassed(progress, c.id, quizVersion)
        )
      ) {
        return false;
      }
      if (
        topicQuizBank(quizzes, topic.id) &&
        !topicQuizPassed(progress, topic.id, quizVersion)
      ) {
        return false;
      }
    }
    return (sec.topics || []).length > 0;
  }

  function sectionUnlocked(sections, sectionIndex, progress, quizzes, projectsPack, quizVersion) {
    if (sectionIndex <= 0) return true;
    const prev = sections[sectionIndex - 1];
    if (!prev || !sectionFullyValidated(prev, progress, quizzes, quizVersion)) return false;
    return global.SQProjects.sectionProjectDone(progress, projectsPack, prev.id);
  }

  function topicUnlocked(sec, topicIndex, sectionIndex, sections, progress, quizzes, projectsPack, quizVersion) {
    if (!sectionUnlocked(sections, sectionIndex, progress, quizzes, projectsPack, quizVersion)) {
      return false;
    }
    if (topicIndex <= 0) return true;
    const prev = (sec.topics || [])[topicIndex - 1];
    if (!prev) return true;
    const kids = prev.children || [];
    const allCleared = kids.every(
      (c) => isCleared(progress, c.id) && lessonQuizPassed(progress, c.id, quizVersion)
    );
    if (!allCleared) return false;
    if (topicQuizBank(quizzes, prev.id) && !topicQuizPassed(progress, prev.id, quizVersion)) {
      return false;
    }
    return true;
  }

  function leafUnlocked(
    sec,
    topic,
    topicIndex,
    childIndex,
    sectionIndex,
    sections,
    progress,
    quizzes,
    projectsPack,
    quizVersion
  ) {
    if (
      !topicUnlocked(
        sec,
        topicIndex,
        sectionIndex,
        sections,
        progress,
        quizzes,
        projectsPack,
        quizVersion
      )
    ) {
      return false;
    }
    const kids = topic.children || [];
    for (let i = 0; i < childIndex; i++) {
      const prev = kids[i];
      if (!isCleared(progress, prev.id) || !lessonQuizPassed(progress, prev.id, quizVersion)) {
        return false;
      }
    }
    return true;
  }

  function flattenLeaves(sections, progress, quizzes, projectsPack, quizVersion) {
    const out = [];
    sections.forEach((sec, si) => {
      (sec.topics || []).forEach((topic, ti) => {
        (topic.children || []).forEach((ch, ci) => {
          out.push({
            ...ch,
            sectionId: sec.id,
            sectionTitle: sec.title,
            sectionIndex: si,
            topicId: topic.id,
            topicTitle: topic.title,
            topicIndex: ti,
            unlocked: leafUnlocked(
              sec,
              topic,
              ti,
              ci,
              si,
              sections,
              progress,
              quizzes,
              projectsPack,
              quizVersion
            )
          });
        });
      });
    });
    return out;
  }

  function pendingMiniQuiz(leavesList, progress, quizVersion) {
    return (
      leavesList.find(
        (l) => isCleared(progress, l.id) && !lessonQuizPassed(progress, l.id, quizVersion)
      ) || null
    );
  }

  function pendingTopicQuiz(sections, progress, quizzes, projectsPack, quizVersion) {
    for (let si = 0; si < sections.length; si++) {
      if (!sectionUnlocked(sections, si, progress, quizzes, projectsPack, quizVersion)) continue;
      const sec = sections[si];
      for (let ti = 0; ti < (sec.topics || []).length; ti++) {
        const topic = sec.topics[ti];
        const kids = topic.children || [];
        if (!kids.length) continue;
        if (
          !kids.every(
            (c) => isCleared(progress, c.id) && lessonQuizPassed(progress, c.id, quizVersion)
          )
        ) {
          continue;
        }
        if (!topicQuizBank(quizzes, topic.id)) continue;
        if (!topicQuizPassed(progress, topic.id, quizVersion)) {
          return { topic, section: sec, sectionIndex: si };
        }
      }
    }
    return null;
  }

  /** Aula imediatamente abaixo da aula atual na trilha. */
  function followingLeaf(leavesList, fromId) {
    const list = leavesList || [];
    const idx = list.findIndex((l) => l.id === fromId);
    if (idx < 0 || idx + 1 >= list.length) return null;
    return list[idx + 1];
  }

  function nextLeaf(leavesList, progress, quizzes, projectsPack, quizVersion, sections) {
    if (pendingMiniQuiz(leavesList, progress, quizVersion)) return null;
    if (pendingTopicQuiz(sections, progress, quizzes, projectsPack, quizVersion)) return null;
    const open = leavesList.filter((l) => l.unlocked && !isCleared(progress, l.id));
    const required = open.find((l) => {
      const sec = (sections || []).find((s) => s.id === l.sectionId);
      return !(sec && sec.optional);
    });
    return required || open[0] || null;
  }

  function pendingProject(sections, progress, quizzes, projectsPack, quizVersion) {
    for (let i = 0; i < sections.length; i++) {
      const sec = sections[i];
      if (!sectionFullyValidated(sec, progress, quizzes, quizVersion)) continue;
      const projs = global.SQProjects.projectsForSection
        ? global.SQProjects.projectsForSection(projectsPack, sec.id)
        : [global.SQProjects.projectForSection(projectsPack, sec.id)].filter(Boolean);
      const proj = projs.find((item) => !global.SQProjects.isProjectPassed(progress, item.id));
      if (proj) return proj;
    }
    return null;
  }

  function trilha0Complete(sections, progress, quizzes, projectsPack, quizVersion) {
    const required = (sections || []).filter((sec) => !sec.optional);
    if (!required.length) return false;
    if (!required.every((sec) => sectionFullyValidated(sec, progress, quizzes, quizVersion))) {
      return false;
    }
    return required.every((sec) =>
      global.SQProjects.sectionProjectDone(progress, projectsPack, sec.id)
    );
  }

  global.SQGates = {
    isCleared,
    lessonQuizPassed,
    topicQuizPassed,
    topicQuizBank,
    sectionFullyValidated,
    sectionUnlocked,
    topicUnlocked,
    leafUnlocked,
    flattenLeaves,
    pendingMiniQuiz,
    pendingTopicQuiz,
    nextLeaf,
    followingLeaf,
    pendingProject,
    trilha0Complete
  };
})(window);
