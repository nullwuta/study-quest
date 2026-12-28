/**
 * Google Drive persistence (drive.file scope) + localStorage fallback.
 * Requires window.STUDY_QUEST_CONFIG.GOOGLE_CLIENT_ID and GIS + GAPI scripts.
 */
(function (global) {
  const LS_PROGRESS = "studyquest.progress";
  const LS_SESSIONS = "studyquest.sessions";
  const TOKEN_KEY = "studyquest.gis_token";

  let tokenClient = null;
  let accessToken = null;
  let folderId = null;
  let fileIds = { progress: null, sessions: null };
  let saveTimer = null;
  let ready = false;

  function cfg() {
    return global.STUDY_QUEST_CONFIG || {};
  }

  function hasClientId() {
    const id = cfg().GOOGLE_CLIENT_ID || "";
    return id && !id.startsWith("SEU_CLIENT_ID");
  }

  function loadLocalProgress() {
    try {
      const raw = localStorage.getItem(LS_PROGRESS);
      return raw ? JSON.parse(raw) : null;
    } catch (_) {
      return null;
    }
  }

  function saveLocalProgress(progress) {
    localStorage.setItem(LS_PROGRESS, JSON.stringify(progress));
  }

  function loadLocalSessions() {
    try {
      const raw = localStorage.getItem(LS_SESSIONS);
      return raw ? JSON.parse(raw) : { sessions: [] };
    } catch (_) {
      return { sessions: [] };
    }
  }

  function saveLocalSessions(sessionsDoc) {
    localStorage.setItem(LS_SESSIONS, JSON.stringify(sessionsDoc));
  }

  function gapiLoaded() {
    return new Promise((resolve) => {
      if (!hasClientId()) {
        ready = true;
        resolve(false);
        return;
      }
      // Sem scripts GIS/GAPI no HTML → não trava o boot
      if (!global.gapi || !global.gapi.load) {
        ready = true;
        resolve(false);
        return;
      }
      let settled = false;
      const done = (ok) => {
        if (settled) return;
        settled = true;
        ready = true;
        resolve(ok);
      };
      const watchdog = setTimeout(() => done(false), 2500);
      try {
        global.gapi.load("client", async () => {
          try {
            await global.gapi.client.init({
              discoveryDocs: ["https://www.googleapis.com/discovery/v1/apis/drive/v3/rest"]
            });
            if (global.google && global.google.accounts && global.google.accounts.oauth2) {
              tokenClient = global.google.accounts.oauth2.initTokenClient({
                client_id: cfg().GOOGLE_CLIENT_ID,
                scope: "https://www.googleapis.com/auth/drive.file",
                callback: () => {}
              });
            }
            const cached = sessionStorage.getItem(TOKEN_KEY);
            if (cached && global.gapi.client) {
              accessToken = cached;
              global.gapi.client.setToken({ access_token: cached });
            }
            clearTimeout(watchdog);
            done(true);
          } catch (_) {
            clearTimeout(watchdog);
            done(false);
          }
        });
      } catch (_) {
        clearTimeout(watchdog);
        done(false);
      }
    });
  }

  function requestToken(prompt) {
    return new Promise((resolve, reject) => {
      if (!tokenClient) {
        reject(new Error("Google Identity não configurado (config.js)"));
        return;
      }
      tokenClient.callback = (resp) => {
        if (resp.error) {
          reject(new Error(resp.error));
          return;
        }
        accessToken = resp.access_token;
        sessionStorage.setItem(TOKEN_KEY, accessToken);
        global.gapi.client.setToken({ access_token: accessToken });
        resolve(accessToken);
      };
      const opts = {};
      if (prompt) opts.prompt = prompt;
      tokenClient.requestAccessToken(opts);
    });
  }

  async function ensureAuth() {
    if (!hasClientId()) return false;
    if (accessToken) return true;
    await requestToken("");
    return true;
  }

  async function findOrCreateFolder() {
    const name = cfg().DRIVE_FOLDER_NAME || "StudyQuest";
    const q = `name='${name}' and mimeType='application/vnd.google-apps.folder' and trashed=false`;
    const list = await global.gapi.client.drive.files.list({
      q,
      spaces: "drive",
      fields: "files(id,name)",
      pageSize: 5
    });
    const files = (list.result && list.result.files) || [];
    if (files.length) {
      folderId = files[0].id;
      return folderId;
    }
    const created = await global.gapi.client.drive.files.create({
      resource: { name, mimeType: "application/vnd.google-apps.folder" },
      fields: "id"
    });
    folderId = created.result.id;
    return folderId;
  }

  async function findOrCreateJson(fileName) {
    await findOrCreateFolder();
    const q = `name='${fileName}' and '${folderId}' in parents and trashed=false`;
    const list = await global.gapi.client.drive.files.list({
      q,
      spaces: "drive",
      fields: "files(id,name)",
      pageSize: 5
    });
    const files = (list.result && list.result.files) || [];
    if (files.length) return files[0].id;
    const boundary = "sq_boundary";
    const meta = { name: fileName, parents: [folderId], mimeType: "application/json" };
    const body =
      `--${boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n` +
      `${JSON.stringify(meta)}\r\n` +
      `--${boundary}\r\nContent-Type: application/json\r\n\r\n` +
      `{}\r\n` +
      `--${boundary}--`;
    const res = await fetch("https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&fields=id", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${accessToken}`,
        "Content-Type": `multipart/related; boundary=${boundary}`
      },
      body
    });
    if (!res.ok) throw new Error(`Criar ${fileName}: ${res.status}`);
    const json = await res.json();
    return json.id;
  }

  async function readJsonFile(fileId) {
    const res = await fetch(`https://www.googleapis.com/drive/v3/files/${fileId}?alt=media`, {
      headers: { Authorization: `Bearer ${accessToken}` }
    });
    if (!res.ok) throw new Error(`Ler arquivo: ${res.status}`);
    const text = await res.text();
    if (!text.trim()) return {};
    return JSON.parse(text);
  }

  async function writeJsonFile(fileId, obj) {
    const res = await fetch(
      `https://www.googleapis.com/upload/drive/v3/files/${fileId}?uploadType=media`,
      {
        method: "PATCH",
        headers: {
          Authorization: `Bearer ${accessToken}`,
          "Content-Type": "application/json"
        },
        body: JSON.stringify(obj, null, 2)
      }
    );
    if (!res.ok) throw new Error(`Gravar arquivo: ${res.status}`);
  }

  async function connectDrive() {
    await ensureAuth();
    fileIds.progress = await findOrCreateJson("progress.json");
    fileIds.sessions = await findOrCreateJson("sessions.json");
    return { folderId, fileIds };
  }

  function stamp(progress) {
    return Date.parse((progress && progress.updatedAt) || "") || 0;
  }

  function mergeProgress(local, remote) {
    if (!remote || typeof remote !== "object") return local;
    if (!local || typeof local !== "object") return remote;
    // União: Done e quizzes certos vencem; XP fica o maior para não perder estudo.
    const localNewer = stamp(local) >= stamp(remote);
    const newer = localNewer ? local : remote;
    const older = localNewer ? remote : local;
    const out = { ...local, ...remote };
    out.nodes = { ...(older.nodes || {}), ...(newer.nodes || {}) };
    Object.keys(local.nodes || {}).forEach((id) => {
      if (local.nodes[id] === "done") out.nodes[id] = "done";
    });
    Object.keys(remote.nodes || {}).forEach((id) => {
      if (remote.nodes[id] === "done") out.nodes[id] = "done";
    });
    out.resumeLessonId = newer.resumeLessonId || older.resumeLessonId || null;
    out.updatedAt = newer.updatedAt || older.updatedAt;
    out.quizAnswered = { ...(remote.quizAnswered || {}) };
    Object.keys(local.quizAnswered || {}).forEach((id) => {
      const a = local.quizAnswered[id] || {};
      const b = out.quizAnswered[id] || {};
      out.quizAnswered[id] = {
        ...b,
        ...a,
        correct: !!(a.correct || b.correct || a.gatePassed || b.gatePassed),
        gatePassed: !!(a.gatePassed || b.gatePassed || a.correct || b.correct)
      };
    });
    out.topicQuizzes = { ...(local.topicQuizzes || {}), ...(remote.topicQuizzes || {}) };
    Object.keys(local.topicQuizzes || {}).forEach((id) => {
      if (local.topicQuizzes[id] && local.topicQuizzes[id].passed) {
        out.topicQuizzes[id] = { ...(out.topicQuizzes[id] || {}), ...local.topicQuizzes[id], passed: true };
      }
    });
    out.projects = { ...(local.projects || {}), ...(remote.projects || {}) };
    Object.keys(local.projects || {}).forEach((id) => {
      if (local.projects[id] && local.projects[id].passed) out.projects[id] = local.projects[id];
    });
    out.studies = { ...(remote.studies || {}), ...(local.studies || {}) };
    Object.keys(remote.studies || {}).forEach((id) => {
      const a = (local.studies || {})[id];
      const b = remote.studies[id];
      if (!a) {
        out.studies[id] = b;
        return;
      }
      const newerSlice = localNewer ? a : b;
      const olderSlice = localNewer ? b : a;
      const nodes = { ...(olderSlice.nodes || {}), ...(newerSlice.nodes || {}) };
      Object.keys(b.nodes || {}).forEach((nid) => {
        if (b.nodes[nid] === "done") nodes[nid] = "done";
      });
      Object.keys(a.nodes || {}).forEach((nid) => {
        if (a.nodes[nid] === "done") nodes[nid] = "done";
      });
      out.studies[id] = {
        ...olderSlice,
        ...newerSlice,
        nodes,
        resumeLessonId: newerSlice.resumeLessonId || olderSlice.resumeLessonId || null
      };
    });
    out.activeStudyId = local.activeStudyId || remote.activeStudyId || "information-systems";
    if (local.siComplete || remote.siComplete) out.siComplete = true;
    out.xp = Math.max(local.xp || 0, remote.xp || 0);
    out.spentXp = Math.max(local.spentXp || 0, remote.spentXp || 0);
    out.lessonXp = Math.max(local.lessonXp || 0, remote.lessonXp || 0);
    out.quizXp = Math.max(local.quizXp || 0, remote.quizXp || 0);
    out.projectXp = Math.max(local.projectXp || 0, remote.projectXp || 0);
    if (stamp(local) > stamp(remote)) {
      out.activity = { ...(remote.activity || {}), ...(local.activity || {}) };
    }
    return out;
  }

  async function pullProgress() {
    const local = loadLocalProgress();
    if (!hasClientId()) return local;
    try {
      if (!accessToken) return local;
      if (!fileIds.progress) await connectDrive();
      const remote = await readJsonFile(fileIds.progress);
      if (remote && typeof remote.xp === "number") return mergeProgress(local, remote);
      return local;
    } catch (_) {
      return local;
    }
  }

  async function pushProgress(progress) {
    saveLocalProgress(progress);
    if (!hasClientId() || !accessToken) return { drive: false };
    try {
      if (!fileIds.progress) await connectDrive();
      await writeJsonFile(fileIds.progress, progress);
      return { drive: true };
    } catch (e) {
      return { drive: false, error: String(e.message || e) };
    }
  }

  function scheduleSave(progress) {
    saveLocalProgress(progress);
    const ms = cfg().DEBOUNCE_MS || 1200;
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => {
      pushProgress(progress);
    }, ms);
  }

  async function appendSession(entry) {
    const doc = loadLocalSessions();
    doc.sessions = doc.sessions || [];
    doc.sessions.push(entry);
    if (doc.sessions.length > 200) doc.sessions = doc.sessions.slice(-200);
    saveLocalSessions(doc);
    if (hasClientId() && accessToken) {
      try {
        if (!fileIds.sessions) await connectDrive();
        await writeJsonFile(fileIds.sessions, doc);
      } catch (_) {
        /* local ok */
      }
    }
    return doc;
  }

  function isDriveConfigured() {
    return hasClientId();
  }

  function isSignedIn() {
    return !!accessToken;
  }

  global.SQDrive = {
    gapiLoaded,
    connectDrive,
    pullProgress,
    pushProgress,
    scheduleSave,
    loadLocalProgress,
    saveLocalProgress,
    loadLocalSessions,
    saveLocalSessions,
    appendSession,
    isDriveConfigured,
    isSignedIn,
    requestToken,
    mergeProgress
  };
})(window);
