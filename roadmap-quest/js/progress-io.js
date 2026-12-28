/**
 * Export / import do progresso local (JSON).
 */
(function (global) {
  const KEY = "studyquest.progress";

  function downloadJson(filename, obj) {
    const blob = new Blob([JSON.stringify(obj, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  function sessionsDoc() {
    if (global.SQDrive && typeof global.SQDrive.loadLocalSessions === "function") {
      return global.SQDrive.loadLocalSessions();
    }
    try {
      return JSON.parse(localStorage.getItem("studyquest.sessions") || "null") || { sessions: [] };
    } catch (_) {
      return { sessions: [] };
    }
  }

  function exportProgress(progress) {
    const payload = {
      exportedAt: new Date().toISOString(),
      app: "study-quest",
      schema: 3,
      progress: progress || {},
      sessions: sessionsDoc()
    };
    const day = new Date().toISOString().slice(0, 10);
    downloadJson(`study-quest-progress-${day}.json`, payload);
    return payload;
  }

  function parseImport(text) {
    const data = JSON.parse(text);
    if (!data || typeof data !== "object") {
      throw new Error("JSON inválido");
    }
    if (data.app && data.app !== "study-quest") {
      throw new Error("Este arquivo não é um backup do Study Quest");
    }
    const progress = data.progress || data;
    if (!progress || typeof progress !== "object" || Array.isArray(progress)) {
      throw new Error("JSON sem objeto progress");
    }
    if (!progress.nodes || typeof progress.nodes !== "object") {
      throw new Error("Backup sem mapa de aulas");
    }
    const base =
      global.SQGamification && typeof global.SQGamification.defaultProgress === "function"
        ? global.SQGamification.defaultProgress()
        : {};
    const merged = { ...base, ...progress };
    merged.nodes = progress.nodes || {};
    merged.projects = progress.projects || {};
    merged.quizAnswered = progress.quizAnswered || {};
    merged.topicQuizzes = progress.topicQuizzes || {};
    merged.catalog = progress.catalog || {};
    merged.resourceChecks = progress.resourceChecks || {};
    merged.remoteDone = progress.remoteDone || {};
    merged.lessonFocusMin = progress.lessonFocusMin || {};
    merged.studies = progress.studies || {};
    merged.activeStudyId = progress.activeStudyId || "information-systems";
    if (progress.siComplete) merged.siComplete = true;
    merged.stock = { ...(base.stock || {}), ...(progress.stock || {}) };
    merged.activity = progress.activity || {};
    if (!Array.isArray(merged.pendingMarks)) merged.pendingMarks = [];
    if (merged.roadmapSyncEnabled == null) merged.roadmapSyncEnabled = false;
    if (merged.xp == null) merged.xp = 0;
    return { progress: merged, sessions: data.sessions || null };
  }

  function saveLocal(progress) {
    localStorage.setItem(KEY, JSON.stringify(progress));
    if (global.SQDrive && typeof global.SQDrive.saveLocalProgress === "function") {
      global.SQDrive.saveLocalProgress(progress);
    }
  }

  global.SQProgressIO = {
    exportProgress,
    parseImport,
    saveLocal,
    KEY
  };
})(window);
