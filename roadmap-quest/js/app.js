(function () {
  const $ = (s) => document.querySelector(s);
  const G = () => window.SQGamification;

  const state = {
    data: null,
    progress: null,
    selectedId: null,
    openPhases: new Set(),
    gradeOpenId: null,
    activeSectionId: null,
    track: "trilha0",
    studyId: "information-systems",
    registry: null,
    catalogSlug: null,
    catalogTree: null,
    catalogDone: {},
    view: "jornada",
    lastLevelId: null,
    timerOn: false,
    timerStartedAt: null,
    timerAccumMs: 0,
    timerTick: null,
    timerLessonId: null,
    quiz: {
      queue: [],
      index: 0,
      correct: 0,
      answered: false,
      picked: null,
      awardedIds: new Set()
    },
    quizPrioritize: false
  };

  function toast(msg) {
    const el = $("#toast");
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(toast._t);
    toast._t = setTimeout(() => el.classList.remove("show"), 3400);
  }

  function journeySections() {
    return SQRoadmap.journeySections(state.data.si, state.data.grokBridge);
  }

  function journeyTree() {
    return { sections: journeySections() };
  }

  function contentFor(id) {
    const pack = state.data.topics || state.data.ciclo0;
    return SQRoadmap.nodeContent(pack, id);
  }

  function contentMap() {
    const pack = state.data.topics || state.data.ciclo0;
    return (pack && pack.nodes) || {};
  }

  function isDone(id) {
    return G().isLeafDone(state.progress, id);
  }

  function quizBankVersion() {
    return (state.data && state.data.quizzes && state.data.quizzes.version) || 0;
  }

  function projectsPack() {
    return (state.data && state.data.projects) || { projects: [], xpPass: 120 };
  }

  function quizzesPack() {
    return (state.data && state.data.quizzes) || {};
  }

  /** Strict done (Skip não libera próxima aula / quiz). */
  function isCleared(id) {
    return SQGates.isCleared(state.progress, id);
  }

  function lessonQuizPassed(id) {
    return SQGates.lessonQuizPassed(state.progress, id, quizBankVersion());
  }

  /** Restaura done se quiz da aula já passou; opcionalmente abre quiz pendente. */
  function repairProgress(opts) {
    const quiet = !!(opts && opts.quiet);
    const openQuiz = !(opts && opts.openQuiz === false);
    const fixed = [];
    const nodes = { ...(state.progress.nodes || {}) };
    Object.keys(nodes).forEach((id) => {
      const st = nodes[id];
      if ((st === "learning" || st === "todo") && lessonQuizPassed(id)) {
        nodes[id] = "done";
        fixed.push(id);
      }
    });
    state.progress.nodes = nodes;
    if (fixed.length) persist();
    let opened = null;
    if (openQuiz) {
      const mini = pendingMiniQuiz();
      if (mini) {
        opened = mini.id;
        selectLesson(mini.id);
        setTimeout(() => openGateQuiz("lesson", mini.id), quiet ? 450 : 200);
      }
    }
    if (!quiet) {
      if (fixed.length && opened) {
        toast(`Reparadas ${fixed.length} aula(s) · abrindo quiz pendente`);
      } else if (fixed.length) {
        toast(`Reparadas ${fixed.length} aula(s) como concluída`);
      } else if (opened) {
        toast("Abrindo quiz pendente");
      } else {
        toast("Progresso OK — nada a reparar");
      }
    }
    return { fixed: fixed.length, opened };
  }

  function topicQuizPassed(topicId) {
    return SQGates.topicQuizPassed(state.progress, topicId, quizBankVersion());
  }

  function topicQuizBank(topicId) {
    return SQGates.topicQuizBank(quizzesPack(), topicId);
  }

  function sectionFullyValidated(sec) {
    return SQGates.sectionFullyValidated(sec, state.progress, quizzesPack(), quizBankVersion());
  }

  function sectionUnlocked(sectionIndex) {
    return SQGates.sectionUnlocked(
      journeySections(),
      sectionIndex,
      state.progress,
      quizzesPack(),
      projectsPack(),
      quizBankVersion()
    );
  }

  function pendingProject() {
    return SQGates.pendingProject(
      journeySections(),
      state.progress,
      quizzesPack(),
      projectsPack(),
      quizBankVersion()
    );
  }

  function trilha0Complete() {
    return SQGates.trilha0Complete(
      journeySections(),
      state.progress,
      quizzesPack(),
      projectsPack(),
      quizBankVersion()
    );
  }

  function activeStudy() {
    return (window.SQStudies && SQStudies.findStudy(state.studyId)) || {
      id: "information-systems",
      title: "Sistemas de Informação",
      short: "SI + Grok",
      kind: "si",
      grade: true
    };
  }

  function siCatalogUnlocked() {
    if (state.studyId === "information-systems") return trilha0Complete();
    return !!(state.progress && state.progress.siComplete);
  }

  function studyIsOpen(study) {
    return study && (study.status === "ready" || study.status === "partial" || study.kind === "si");
  }

  function catalogRows() {
    const rows = ((state.data && state.data.catalog && state.data.catalog.roadmaps) || []).slice();
    // Esconde entradas marcadas sem conteúdo local útil
    return rows.filter((r) => r.empty !== true && r.hideUntilEnrich !== true);
  }

  const CATALOG_EMPTY_CACHE = {};

  function setTrack(track) {
    if (track === "catalog" && !siCatalogUnlocked()) {
      toast("Termine Sistemas de Informação (aulas e desafios) primeiro");
      return;
    }
    state.track = track;
    const t0 = $("#trilha0-pane");
    const cat = $("#catalog-pane");
    if (t0) t0.hidden = track !== "trilha0";
    if (cat) cat.hidden = track !== "catalog";
    document.querySelectorAll(".track-btn").forEach((b) => {
      const on = b.dataset.track === track;
      b.classList.toggle("on", on);
      b.setAttribute("aria-selected", on ? "true" : "false");
    });
    if (track === "catalog") renderCatalogHome();
  }

  function refreshTrackLock(visibleCatalogCount) {
    const unlocked = siCatalogUnlocked();
    const btn = $("#track-catalog");
    const lock = $("#catalog-lock");
    const msg = $("#catalog-locked-msg");
    if (btn) {
      btn.disabled = !unlocked;
      btn.title = unlocked
        ? "Catálogo roadmap.sh"
        : "Libera ao concluir Sistemas de Informação";
    }
    if (lock) lock.hidden = unlocked;
    if (msg) msg.hidden = unlocked;
    const lead = $("#catalog-lead");
    if (lead && unlocked) {
      const n =
        typeof visibleCatalogCount === "number"
          ? visibleCatalogCount
          : catalogRows().length;
      lead.textContent = n + " roadmaps em ordem de evolução · tracker + sync";
    }
  }

  function renderCatalogHome() {
    return SQCatalogUI.renderCatalogHome();
  }
  function openCatalogRoadmap(slug) {
    return SQCatalogUI.openCatalogRoadmap(slug);
  }
  function showCatalogTopic(slug, topic, tree) {
    return SQCatalogUI.showCatalogTopic(slug, topic, tree);
  }
  function loadCatalogContent(slug) {
    return SQCatalogUI.loadCatalogContent(slug);
  }

  function topicUnlocked(sec, topicIndex, sectionIndex) {
    return SQGates.topicUnlocked(
      sec,
      topicIndex,
      sectionIndex,
      journeySections(),
      state.progress,
      quizzesPack(),
      projectsPack(),
      quizBankVersion()
    );
  }

  function leafUnlocked(sec, topic, topicIndex, childIndex, sectionIndex) {
    return SQGates.leafUnlocked(
      sec,
      topic,
      topicIndex,
      childIndex,
      sectionIndex,
      journeySections(),
      state.progress,
      quizzesPack(),
      projectsPack(),
      quizBankVersion()
    );
  }

  function leaves() {
    return SQGates.flattenLeaves(
      journeySections(),
      state.progress,
      quizzesPack(),
      projectsPack(),
      quizBankVersion()
    );
  }

  function pendingMiniQuiz() {
    return SQGates.pendingMiniQuiz(leaves(), state.progress, quizBankVersion());
  }

  function pendingTopicQuiz() {
    return SQGates.pendingTopicQuiz(
      journeySections(),
      state.progress,
      quizzesPack(),
      projectsPack(),
      quizBankVersion()
    );
  }

  function nextLeaf() {
    return SQGates.nextLeaf(
      leaves(),
      state.progress,
      quizzesPack(),
      projectsPack(),
      quizBankVersion(),
      journeySections()
    );
  }

  /** Depois do quiz, abre a aula de baixo. Se ela ainda estiver travada, abre o quiz que trava. */
  function advanceFromLesson(fromId) {
    renderAll();
    const list = leaves();
    const following = SQGates.followingLeaf(list, fromId);
    if (following && following.unlocked) {
      selectLesson(following.id);
      const panel = $("#detail");
      if (panel) panel.scrollIntoView({ behavior: "smooth", block: "start" });
      return;
    }
    const current = list.find((l) => l.id === fromId);
    if (current) {
      const sec = journeySections().find((s) => s.id === current.sectionId);
      const topic = sec && (sec.topics || [])[current.topicIndex];
      const kids = (topic && topic.children) || [];
      const lastOfBlock = kids.length && kids[kids.length - 1].id === fromId;
      const blockReady =
        lastOfBlock &&
        kids.every((c) => isCleared(c.id) && lessonQuizPassed(c.id)) &&
        topicQuizBank(topic.id) &&
        !topicQuizPassed(topic.id);
      if (blockReady) {
        openGateQuiz("topic", topic.id);
        return;
      }
    }
    const mini = pendingMiniQuiz();
    if (mini) {
      selectLesson(mini.id);
      openGateQuiz("lesson", mini.id);
      return;
    }
    const t = pendingTopicQuiz();
    if (t) {
      openGateQuiz("topic", t.topic.id);
      return;
    }
    const n = nextLeaf();
    if (n) {
      selectLesson(n.id);
      return;
    }
    if (current) selectLesson(fromId);
    renderContinue();
  }

  function currentSectionIndex() {
    const secs = journeySections();
    for (let i = 0; i < secs.length; i++) {
      if (!G().sectionAllDone(state.progress, secs[i])) return i;
    }
    return Math.max(0, secs.length - 1);
  }

  function currentTopicKey() {
    const secs = journeySections();
    const si = currentSectionIndex();
    const sec = secs[si];
    if (!sec) return null;
    const topics = sec.topics || [];
    for (let i = 0; i < topics.length; i++) {
      if (!G().topicAllChildrenDone(state.progress, topics[i])) return topics[i].id;
    }
    return topics[0] && topics[0].id;
  }

  function fmt(n) {
    return Number(n || 0).toLocaleString("pt-BR");
  }

  function weekEndsIn() {
    const now = new Date();
    const day = (now.getDay() + 6) % 7;
    const daysLeft = 6 - day;
    if (daysLeft === 0) return "hoje";
    if (daysLeft === 1) return "1 dia";
    return daysLeft + " dias";
  }

  function persist() {
    if (state.progress) {
      state.progress.updatedAt = new Date().toISOString();
      if (window.SQStudies) SQStudies.flush(state.progress);
      if (state.studyId === "information-systems" && trilha0Complete()) {
        state.progress.siComplete = true;
      }
    }
    if (window.SQDrive) SQDrive.scheduleSave(state.progress);
    else localStorage.setItem("studyquest.progress", JSON.stringify(state.progress));
  }

  function safeUrl(u) {
    try {
      const parsed = new URL(String(u || ""), location.href);
      if (parsed.protocol === "http:" || parsed.protocol === "https:") return parsed.href;
    } catch (_) {}
    return "#";
  }

  function safeVideoId(id) {
    const s = String(id || "");
    return /^[A-Za-z0-9_-]{6,20}$/.test(s) ? s : "";
  }

  function lessonValidated(id) {
    return isDone(id) && lessonQuizPassed(id);
  }

  function countValidatedLeaves(optionalOnly) {
    let done = 0;
    let total = 0;
    for (const sec of journeySections()) {
      if (!!sec.optional !== !!optionalOnly) continue;
      for (const topic of sec.topics || []) {
        for (const child of topic.children || []) {
          total += 1;
          if (lessonValidated(child.id)) done += 1;
        }
      }
    }
    return { done, total };
  }

  function remainingMinutes() {
    const map = contentMap();
    let rem = 0;
    for (const leaf of leaves()) {
      const sec = journeySections().find((s) => s.id === leaf.sectionId);
      if (sec && sec.optional) continue;
      if (!lessonValidated(leaf.id)) rem += G().lessonMinutes(map[leaf.id]);
    }
    return rem;
  }

  function studiedMinutes() {
    const map = contentMap();
    let done = 0;
    for (const leaf of leaves()) {
      if (lessonValidated(leaf.id)) done += G().lessonMinutes(map[leaf.id]);
    }
    return done;
  }

  function maybeLevelUp(prevLevelId) {
    const lv = G().levelForXp(state.progress.xp);
    if (prevLevelId && lv.id !== prevLevelId) {
      $("#levelup-name").textContent = lv.name;
      $("#levelup").hidden = false;
    }
    state.lastLevelId = lv.id;
  }

  function renderContinue() {
    /* A faixa de continuar saiu da jornada. A aula aberta já fica em progresso. */
  }

  function renderSidebar() {
    state.progress = G().rollDay(state.progress);
    const p = state.progress;
    const track = countValidatedLeaves(false);
    const optional = countValidatedLeaves(true);
    const done = track.done;
    const total = track.total;
    const pct = total ? Math.round((done / total) * 1000) / 10 : 0;
    const studied = studiedMinutes();
    const totalMin = studied + remainingMinutes();
    const hStudied = Math.round(studied / 60);
    const hTotal = Math.max(1, Math.round(totalMin / 60));

    $("#progress-ring").style.setProperty("--p", Math.min(100, pct));
    $("#ring-pct").textContent = pct + "%";
    $("#ring-sub").textContent = `${done} de ${total} aulas da trilha`;
    const ringHint = $("#ring-hint");
    if (ringHint) {
      ringHint.hidden = !optional.total;
      ringHint.textContent = optional.total
        ? `Faculdade ${optional.done} de ${optional.total}`
        : "";
    }
    const ringHours = $("#ring-hours");
    if (ringHours) ringHours.textContent = `~${hStudied}h estudadas de ${hTotal}h`;

    const lv = G().levelForXp(p.xp);
    const next = G().nextLevel(p.xp);
    $("#level-name").textContent = lv.name;
    let fill = 100;
    let xpLine = fmt(p.xp) + " XP total";
    if (next) {
      fill = Math.min(100, Math.round(((p.xp - lv.xp) / (next.xp - lv.xp)) * 100));
      const lack = Math.max(0, next.xp - p.xp);
      xpLine = `${fmt(lack)} XP p/ ${next.name}`;
    }
    $("#level-xp").textContent = xpLine;
    $("#level-fill").style.width = fill + "%";

    const goal = G().WEEKLY_GOAL_XP || 600;
    const weekMin = p.weekMinutes || 0;
    const weekPct = Math.min(100, Math.round((weekMin / goal) * 100));
    $("#week-goal-text").textContent = `${fmt(weekMin)} / ${fmt(goal)} min`;
    $("#week-goal-fill").style.width = weekPct + "%";
    const weekHint = $("#week-goal-hint");
    if (weekHint) {
      const left = Math.max(0, goal - weekMin);
      weekHint.textContent =
        left === 0 ? "Meta da semana batida 🎯" : `Faltam ${fmt(left)} min pra meta (~${Math.round(left / 60)}h)`;
    }

    $("#stat-saldo").innerHTML = `${fmt(G().availableXp(p))}`;
    $("#stat-streak").textContent = (p.streak || 0) + "d";
    $("#stat-hoje").innerHTML = `${fmt(p.todayMinutes || 0)}<span class="stat-unit">min</span>`;
    const sem = $("#stat-semana");
    if (sem) sem.innerHTML = `${fmt(weekMin)}<span class="stat-unit">min</span>`;
    $("#nav-xp").textContent = fmt(G().availableXp(p)) + " XP";

    const risk = G().streakAtRisk(p);
    $("#streak-risk").hidden = !risk;
    $("#stat-streak-wrap").classList.toggle("at-risk", risk);

    const heat = $("#heatmap");
    heat.innerHTML = "";
    G()
      .heatmapGrid(p, 17)
      .forEach((d) => {
        const el = document.createElement("div");
        el.className = "heat";
        if (d.future) el.classList.add("future");
        const m = d.minutes;
        if (m >= 120) el.classList.add("l4");
        else if (m >= 60) el.classList.add("l3");
        else if (m >= 30) el.classList.add("l2");
        else if (m > 0) el.classList.add("l1");
        else el.classList.add("l0");
        el.title = `${d.date}: ${m} min`;
        heat.appendChild(el);
      });

    const pace = p.paceMinPerDay || 120;
    $("#pace-range").value = String(pace);
    $("#pace-label").textContent = pace >= 60 ? pace / 60 + "h" : pace + "m";
    const eta = G().etaDate(p, remainingMinutes());
    $("#pace-line").innerHTML = `No ritmo atual, fim em <strong>${eta}</strong>`;

    renderContinue();
  }

  function ensureActiveSection() {
    const secs = journeySections();
    if (!secs.length) return;
    let idx = secs.findIndex((s) => s.id === state.activeSectionId);
    if (idx < 0 || !sectionUnlocked(idx)) {
      idx = currentSectionIndex();
      state.activeSectionId = secs[idx].id;
    }
  }

  function renderSectionSelect() {
    const sel = $("#section-select");
    const hint = $("#section-hint");
    if (!sel) return;
    ensureActiveSection();
    const secs = journeySections();
    const here = currentSectionIndex();
    sel.innerHTML = "";
    secs.forEach((sec, si) => {
      const unlocked = sectionUnlocked(si);
      const done = G().sectionAllDone(state.progress, sec);
      const opt = document.createElement("option");
      opt.value = sec.id;
      opt.disabled = !unlocked;
      const mark = done ? "✓ " : unlocked ? "" : "🔒 ";
      const you = si === here && !done ? " · você está aqui" : "";
      opt.textContent = `${mark}${sec.title}${you}`;
      if (sec.id === state.activeSectionId) opt.selected = true;
      sel.appendChild(opt);
    });
    const active = secs.find((s) => s.id === state.activeSectionId);
    const si = secs.findIndex((s) => s.id === state.activeSectionId);
    if (active && hint) {
      const leavesN = (active.topics || []).flatMap((t) => t.children || []);
      const doneN = leavesN.filter((c) => isDone(c.id)).length;
      hint.textContent = sectionUnlocked(si)
        ? `${doneN} de ${leavesN.length} aulas nesta seção`
        : "Bloqueada — conclua a seção anterior";
    }
  }

  function renderPhases() {
    const root = $("#phases");
    root.innerHTML = "";
    ensureActiveSection();
    renderSectionSelect();
    const secs = journeySections();
    const si = secs.findIndex((s) => s.id === state.activeSectionId);
    const sec = secs[si];
    if (!sec) return;
    const unlocked = sectionUnlocked(si);
    const hereTopic = currentTopicKey();
    const map = contentMap();
    const hereSec = currentSectionIndex();

    if (!unlocked) {
      root.innerHTML =
        '<p class="muted" style="padding:1rem">Esta seção ainda está bloqueada. Termine a seção anterior para liberar.</p>';
      return;
    }

    // Seed open state once per section view: current topic, else first incomplete
    if (!state.openPhases.size) {
      const seed =
        (sec.topics || []).find(
          (t) => si === hereSec && t.id === hereTopic && !(t.children || []).every((c) => isDone(c.id))
        ) ||
        (sec.topics || []).find((t) => {
          const kids = t.children || [];
          return kids.length && !kids.every((c) => isDone(c.id));
        }) ||
        (sec.topics || [])[0];
      if (seed) state.openPhases.add(seed.id);
    }

    (sec.topics || []).forEach((topic, i) => {
      const kids = topic.children || [];
      const doneN = kids.filter((c) => isDone(c.id)).length;
      const allDone = doneN === kids.length && kids.length > 0;
      const isHere = si === hereSec && topic.id === hereTopic && !allDone;
      const open = state.openPhases.has(topic.id);
      const phase = document.createElement("div");
      phase.className =
        "phase" + (allDone ? " done" : "") + (isHere ? " here" : "") + (open ? " open" : "");

      const pct = kids.length ? Math.round((doneN / kids.length) * 100) : 0;
      const head = document.createElement("button");
      head.type = "button";
      head.className = "phase-head";
      head.setAttribute("aria-expanded", open ? "true" : "false");
      head.innerHTML = `
        <span class="phase-num">${allDone ? "✓" : i + 1}</span>
        <span class="phase-meta">
          <h3>${escapeHtml(topic.title)}${
            isHere
              ? '<span class="here-tag">agora</span>'
              : allDone
                ? '<span class="here-tag done-tag">ok</span>'
                : ""
          }</h3>
          <div class="sub">${doneN}/${kids.length} aulas · ${pct}%</div>
          <div class="phase-bar"><i style="width:${pct}%"></i></div>
        </span>
        <span class="phase-chev" aria-hidden="true"></span>`;
      head.addEventListener("click", () => {
        if (state.openPhases.has(topic.id)) state.openPhases.delete(topic.id);
        else state.openPhases.add(topic.id);
        renderPhases();
      });
      phase.appendChild(head);

      if (open) {
        const list = document.createElement("div");
        list.className = "lessons";
        kids.forEach((ch, ci) => {
          const mins = G().lessonMinutes(map[ch.id]);
          const btn = document.createElement("button");
          btn.type = "button";
          const learningRow = ((state.progress.nodes || {})[ch.id] || "todo") === "learning";
          btn.className =
            "lesson-row" +
            (isCleared(ch.id) ? " done" : "") +
            (learningRow ? " learning" : "") +
            (ch.id === state.selectedId ? " active" : "");
          const unlockedRow = leafUnlocked(sec, topic, i, ci, si);
          const quizPending = isCleared(ch.id) && !lessonQuizPassed(ch.id);
          btn.disabled = !unlockedRow && !isCleared(ch.id);
          btn.innerHTML = `
            <span class="check" aria-hidden="true"></span>
            <span class="title">${escapeHtml(ch.title)}${
              quizPending
                ? ' <span class="here-tag">quiz</span>'
                : !unlockedRow
                  ? " 🔒"
                  : learningRow
                    ? ' <span class="here-tag">em progresso</span>'
                    : (state.progress.remoteDone && state.progress.remoteDone[ch.id] && !isCleared(ch.id)
                    ? ' <span class="here-tag">site</span>'
                    : "")
            }</span>
            <span class="xp">${mins} min</span>`;
          btn.addEventListener("click", (e) => {
            e.stopPropagation();
            if (!unlockedRow && !isCleared(ch.id)) {
              toast("Conclua a aula anterior + quiz");
              return;
            }
            if (quizPending) openGateQuiz("lesson", ch.id);
            else selectLesson(ch.id);
          });
          list.appendChild(btn);
        });
        phase.appendChild(list);
      }
      root.appendChild(phase);
    });
  }

  /** A aula aberta fica em progresso sozinha, e o ponto de retomada fica gravado. */
  function markLessonInProgress(id) {
    if (!state.progress || !id) return;
    if (!state.progress.nodes) state.progress.nodes = {};
    const prev = state.progress.nodes[id] || "todo";
    let changed = state.progress.resumeLessonId !== id;
    state.progress.resumeLessonId = id;
    if (prev !== "done" && prev !== "learning") {
      const r = G().setNodeStatus(state.progress, journeyTree(), id, "learning", contentMap());
      state.progress = r.progress;
      state.progress.resumeLessonId = id;
      changed = true;
    }
    if (changed) persist();
    if ((state.progress.nodes || {})[id] === "learning") syncLearningMark(id);
  }

  const learningSynced = new Set();

  /** Envia ao roadmap.sh a aula que ficou em progresso sozinha. */
  function syncLearningMark(id) {
    if (!id || !syncEnabled()) return;
    if (((state.progress && state.progress.nodes) || {})[id] !== "learning") return;
    if (state.progress.remoteDone && state.progress.remoteDone[id]) return;
    if (learningSynced.has(id)) return;
    learningSynced.add(id);
    pushRoadmapMark(id, "learning", true);
  }

  function resumeLesson() {
    const list = leaves();
    const mini = pendingMiniQuiz();
    if (mini) return mini;
    const savedId = state.progress && state.progress.resumeLessonId;
    const savedIndex = savedId ? list.findIndex((l) => l.id === savedId) : -1;
    const saved = savedIndex >= 0 ? list[savedIndex] : null;
    if (saved && (saved.unlocked || isCleared(saved.id))) {
      if (!isCleared(saved.id) || !lessonQuizPassed(saved.id)) return saved;
      const after = list.slice(savedIndex + 1).find((l) => l.unlocked && !isCleared(l.id));
      return after || saved;
    }
    const learning = [...list]
      .reverse()
      .find((l) => l.unlocked && ((state.progress && state.progress.nodes) || {})[l.id] === "learning");
    if (learning) return learning;
    const open = list.find((l) => l.unlocked && !isCleared(l.id));
    return open || nextLeaf() || list[0] || null;
  }

  function selectLesson(id) {
    const leaf = leaves().find((l) => l.id === id);
    if (leaf && !leaf.unlocked) {
      toast("Seção bloqueada — conclua a anterior");
      return;
    }
    state.selectedId = id;
    if (leaf) {
      if (state.activeSectionId !== leaf.sectionId) {
        state.activeSectionId = leaf.sectionId;
        state.openPhases.clear();
      }
      state.openPhases.add(leaf.topicId);
    }
    markLessonInProgress(id);
    const c = contentFor(id) || {};
    const stRaw = state.progress.nodes[id] || "todo";
    const stLabel =
      { todo: "a fazer", learning: "em progresso", done: "concluída", skip: "pulada" }[stRaw] ||
      stRaw;
    const mins = G().lessonMinutes(c);
    const videos = c.videos || [];
    const reads = c.reads || [];
    const learn = (c.learn || []).map((x) => `<li>${escapeHtml(x)}</li>`).join("");
    const resBadge = (kind) => {
      const k = String(kind || "article").toLowerCase();
      const map = {
        roadmap: ["Roadmap", "res-badge roadmap"],
        official: ["Official", "res-badge official"],
        article: ["Article", "res-badge article"],
        video: ["Video", "res-badge video"],
        course: ["Course", "res-badge course"],
        project: ["Project", "res-badge project"],
        wikipedia: ["Wiki", "res-badge wiki"],
        wiki: ["Wiki", "res-badge wiki"],
        busca: ["Busca", "res-badge busca"],
        opensource: ["Open source", "res-badge article"],
      };
      const [label, cls] = map[k] || ["Link", "res-badge article"];
      return `<span class="${cls}">${label}</span>`;
    };
    const readKind = (r) => {
      let kind = r.resourceType || r.type || "";
      const u = r.url || "";
      if (r.source === "wikipedia" || /wikipedia\.org/i.test(u)) return "wikipedia";
      if (r.source === "roadmap-official" || r.source === "roadmap-si") {
        return kind || ( /roadmap\.sh/i.test(u) ? "roadmap" : "official");
      }
      if (kind) return kind;
      return "article";
    };
    const checkBtn = (key) => {
      const on = resourceChecked(id, key);
      return `<button type="button" class="res-check${on ? " on" : ""}" data-res-key="${escapeAttr(
        key
      )}" aria-pressed="${on ? "true" : "false"}" title="Marcar como visto">${
        on ? "✓" : ""
      }</button>`;
    };
    const vids = videos
      .map((v) => {
        const vid = safeVideoId(v.videoId);
        const thumb = vid ? `https://img.youtube.com/vi/${vid}/hqdefault.jpg` : "";
        const isOff =
          v.source === "roadmap-official" ||
          v.resourceType === "video" ||
          (v.why && String(v.why).toLowerCase().includes("free resource")) ||
          (v.why && String(v.why).toLowerCase().includes("oficial"));
        const dur = (v.duration || "").trim();
        const key = resourceKey("video", v);
        return `<div class="res-row${resourceChecked(id, key) ? " checked" : ""}">
          ${checkBtn(key)}
          <a class="video" href="${escapeAttr(safeUrl(v.url))}" target="_blank" rel="noopener noreferrer">
            <span class="thumb-wrap">
              <img src="${thumb}" alt="" loading="lazy" width="120" height="68" />
              ${dur ? `<span class="dur-pill">${escapeHtml(dur)}</span>` : ""}
            </span>
            <div class="video-meta">
              <strong>${escapeHtml(v.title)}</strong>
              <div class="meta-line">${resBadge(isOff ? "video" : "busca")}<span>${escapeHtml(
                v.channel || ""
              )}</span></div>
            </div>
            <span class="btn open">Abrir</span>
          </a>
        </div>`;
      })
      .join("");
    const readCards = reads
      .map((r) => {
        const kind = readKind(r);
        const key = resourceKey("read", r);
        return `<div class="res-row${resourceChecked(id, key) ? " checked" : ""}">
          ${checkBtn(key)}
          <a class="read-card" href="${escapeAttr(safeUrl(r.url))}" target="_blank" rel="noopener noreferrer">
            ${resBadge(kind)}
            <div class="read-meta"><strong>${escapeHtml(r.title || r.url)}</strong></div>
            <span class="btn open">Abrir</span>
          </a>
        </div>`;
      })
      .join("");
    const officialExtra = (c.officialLinks || [])
      .filter((r) => r && r.url && !(reads || []).some((x) => x.url === r.url))
      .map((r) => {
        const key = resourceKey("read", r);
        return `<div class="res-row${resourceChecked(id, key) ? " checked" : ""}">
          ${checkBtn(key)}
          <a class="read-card" href="${escapeAttr(safeUrl(r.url))}" target="_blank" rel="noopener noreferrer">
            ${resBadge(/roadmap\.sh/i.test(r.url || "") ? "roadmap" : "official")}
            <div class="read-meta"><strong>${escapeHtml(r.title || "roadmap.sh")}</strong></div>
            <span class="btn open">Abrir</span>
          </a>
        </div>`;
      })
      .join("");
    const hasResources = videos.length || reads.length || officialExtra;
    const freeHtml = hasResources
      ? `<div class="block free-resources">
          <h4>Para estudar agora</h4>
          <p class="muted">Marque o que já viu · vídeos e leituras desta aula</p>
          ${
            videos.length
              ? `<div class="res-group"><p class="res-group-label">Vídeos</p><div class="videos res-stack">${vids}</div></div>`
              : ""
          }
          ${
            reads.length || officialExtra
              ? `<div class="res-group"><p class="res-group-label">Leituras</p><div class="res-stack">${readCards}${officialExtra}</div></div>`
              : ""
          }
        </div>`
      : "";

    const panel = $("#detail");
    panel.classList.remove("empty-detail");
    const doneAlready = isDone(id);
    panel.innerHTML = `
      <h2>${escapeHtml(c.title || (leaf && leaf.title) || id)}</h2>
      <p class="muted">${mins} min · +${mins} XP${
        leaf ? ` · ${escapeHtml(leaf.sectionTitle)}` : ""
      } · <strong>${stLabel}</strong></p>
      <div class="block"><h4>Resumo</h4><p>${escapeHtml(c.summary || "")}</p></div>
      <div class="block"><h4>O que dominar</h4><ul>${learn || "<li class='muted'>—</li>"}</ul></div>
      <div class="block"><h4>Exemplo</h4><p>${escapeHtml(c.example || "")}</p></div>
      <div class="block job"><h4>No seu trabalho</h4><p>${escapeHtml(c.jobBridge || "")}</p></div>
      <div class="block"><h4>Auto-check</h4><p>${escapeHtml(c.check || "")}</p></div>
      ${freeHtml}
      <div class="actions-row">
        <button type="button" class="btn btn-amber" data-st="done"${
          doneAlready ? " disabled" : ""
        }>Concluir · +${mins} XP</button>
        <button type="button" class="btn" data-st="skip"${
          doneAlready ? " disabled" : ""
        }>Pular</button>
        <button type="button" class="btn" id="btn-foco">Foco</button>
      </div>`;
    panel.querySelectorAll("[data-st]").forEach((btn) => {
      btn.addEventListener("click", () => applyStatus(id, btn.getAttribute("data-st")));
    });
    panel.querySelectorAll(".res-check").forEach((btn) => {
      btn.addEventListener("click", (ev) => {
        ev.preventDefault();
        ev.stopPropagation();
        const key = btn.getAttribute("data-res-key");
        if (!key) return;
        toggleResourceCheck(id, key);
        const row = btn.closest(".res-row");
        const on = resourceChecked(id, key);
        btn.classList.toggle("on", on);
        btn.setAttribute("aria-pressed", on ? "true" : "false");
        btn.textContent = on ? "✓" : "";
        if (row) row.classList.toggle("checked", on);
      });
    });
    const foco = panel.querySelector("#btn-foco");
    if (foco) foco.addEventListener("click", startTimer);
    renderPhases();
    renderContinue();
    if (window.matchMedia("(max-width: 760px)").matches) {
      panel.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  function escapeHtml(s) {
    return String(s || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }
  function escapeAttr(s) {
    return escapeHtml(s).replace(/'/g, "&#39;");
  }

  function syncEnabled() {
    return !!state.progress.roadmapSyncEnabled && window.SQRoadmapSync;
  }

  function ensureSyncQueues() {
    if (!Array.isArray(state.progress.pendingMarks)) state.progress.pendingMarks = [];
  }

  function formatSyncWhen(iso) {
    if (!iso) return "—";
    try {
      const d = new Date(iso);
      if (Number.isNaN(d.getTime())) return "—";
      return d.toLocaleString("pt-BR", {
        day: "2-digit",
        month: "2-digit",
        hour: "2-digit",
        minute: "2-digit"
      });
    } catch (_) {
      return "—";
    }
  }

  function refreshSyncMetaUi() {
    const meta = $("#sync-meta");
    if (!meta) return;
    ensureSyncQueues();
    const when = formatSyncWhen(state.progress.lastSyncAt);
    const pending = state.progress.pendingMarks.length;
    const ok = state.progress.lastSyncOk;
    let line = `Último sync: ${when}`;
    if (ok === false) line += " · falhou";
    else if (ok === true) line += " · ok";
    if (pending) line += ` · ${pending} na fila de retry`;
    meta.textContent = line;
  }

  async function refreshSyncStatusUi() {
    const el = $("#sync-status");
    const toggle = $("#sync-toggle");
    if (toggle) {
      toggle.classList.toggle("on", !!state.progress.roadmapSyncEnabled);
      toggle.setAttribute("aria-pressed", state.progress.roadmapSyncEnabled ? "true" : "false");
    }
    refreshSyncMetaUi();
    if (!el || !window.SQRoadmapSync) return;
    try {
      const { data } = await SQRoadmapSync.status();
      if (data && data.connected) {
        el.className = "sync-status on";
        el.textContent = `Conectado${data.email ? " · " + data.email : data.name ? " · " + data.name : ""}`;
      } else {
        el.className = "sync-status off";
        el.textContent = "Desconectado";
      }
    } catch (_) {
      el.className = "sync-status off";
      el.textContent = "Servidor offline (abra via serve.py)";
    }
  }

  function enqueuePendingMark(questId, statusName) {
    ensureSyncQueues();
    const key = questId + "::" + statusName;
    const list = state.progress.pendingMarks.filter((m) => !(m && m.questId === questId));
    list.push({ questId, status: statusName, at: new Date().toISOString(), key });
    // cap queue
    state.progress.pendingMarks = list.slice(-40);
    persist();
    refreshSyncMetaUi();
  }

  async function flushPendingMarks(silent) {
    if (!syncEnabled()) return { flushed: 0 };
    ensureSyncQueues();
    const queue = [...state.progress.pendingMarks];
    if (!queue.length) return { flushed: 0 };
    const kept = [];
    let flushed = 0;
    for (const item of queue) {
      if (!item || !item.questId) continue;
      const localStatus = ((state.progress.nodes || {})[item.questId] || "todo");
      if (item.status === "learning" && localStatus !== "learning") continue;
      try {
        const { data } = await SQRoadmapSync.mark(item.questId, item.status || "done");
        if (data && (data.ok || data.skipped)) {
          flushed += 1;
        } else {
          kept.push(item);
        }
      } catch (_) {
        kept.push(item);
      }
    }
    state.progress.pendingMarks = kept;
    persist();
    refreshSyncMetaUi();
    if (!silent && flushed) toast(`Sync: ${flushed} marca(s) reenviada(s)`);
    return { flushed, remaining: kept.length };
  }

  async function pullRoadmapMerge(silent) {
    if (!syncEnabled()) return { merged: 0 };
    try {
      await flushPendingMarks(true);
      const { data } = await SQRoadmapSync.pull();
      if (!data || data.ok === false) {
        state.progress.lastSyncAt = new Date().toISOString();
        state.progress.lastSyncOk = false;
        persist();
        refreshSyncMetaUi();
        if (!silent) toast("Sync pull: " + ((data && data.message) || "falhou"));
        return { merged: 0, error: true };
      }
      const remote = data.questDone || [];
      const remoteSet = new Set(remote);
      let merged = 0;
      state.progress.remoteDone = { ...(state.progress.remoteDone || {}) };
      remote.forEach((qid) => {
        if (!G().isLeafDone(state.progress, qid) && !state.progress.remoteDone[qid]) {
          // Site marcou Done: só sinaliza. XP e unlock continuam no estudo local + quiz.
          state.progress.remoteDone[qid] = true;
          merged += 1;
        }
      });
      // Empurra Done locais que a UI AI ainda não tem (ex.: mapa antigo usava bucket errado)
      let pushed = 0;
      const remoteLearning = new Set(data.questLearning || []);
      leaves().forEach((leaf) => {
        if (isDone(leaf.id) && !remoteSet.has(leaf.id)) {
          pushed += 1;
          SQRoadmapSync.mark(leaf.id, "done").catch(() => {
            enqueuePendingMark(leaf.id, "done");
          });
          return;
        }
        const local = ((state.progress.nodes || {})[leaf.id] || "todo");
        const currentId = state.selectedId || state.progress.resumeLessonId;
        if (local === "learning" && leaf.id === currentId && !remoteSet.has(leaf.id) && !remoteLearning.has(leaf.id)) {
          pushed += 1;
          learningSynced.add(leaf.id);
          SQRoadmapSync.mark(leaf.id, "learning").catch(() => {
            learningSynced.delete(leaf.id);
            enqueuePendingMark(leaf.id, "learning");
          });
        } else if (local === "learning" && remoteLearning.has(leaf.id)) {
          learningSynced.add(leaf.id);
        }
      });
      state.progress.lastSyncAt = new Date().toISOString();
      state.progress.lastSyncOk = true;
      persist();
      refreshSyncMetaUi();
      if (merged) renderAll();
      if (!silent) {
        const bits = [];
        if (merged) bits.push(`${merged} marcada(s) no site · conclua localmente para liberar`);
        if (pushed) bits.push(`${pushed} enviada(s) ao roadmap.sh`);
        toast(bits.length ? `Sync: ${bits.join(" · ")}` : "Sync: já alinhado");
      }
      return { merged, pushed };
    } catch (e) {
      state.progress.lastSyncAt = new Date().toISOString();
      state.progress.lastSyncOk = false;
      persist();
      refreshSyncMetaUi();
      if (!silent) toast("Sync pull indisponível");
      return { merged: 0, error: true };
    }
  }

  function pushRoadmapMark(id, status, quiet) {
    if (status !== "done" && status !== "learning" && status !== "skip" && status !== "skipped") {
      return;
    }
    const remoteStatus = status === "skip" ? "skipped" : status;
    if (remoteStatus !== "learning") learningSynced.delete(id);
    if (!window.SQRoadmapSync) return;
    if (!syncEnabled()) {
      if (status === "done" && !quiet) {
        toast("Concluído local · Sync desligado (Loja → Sync) p/ marcar no roadmap.sh");
      }
      return;
    }
    SQRoadmapSync.mark(id, remoteStatus)
      .then(({ data }) => {
        if (data && data.skipped) {
          if (!quiet) toast("Sync: aula sem mapa no roadmap.sh");
          return;
        }
        if (data && data.ok) {
          if (!quiet) toast("roadmap.sh · marcado");
          // remove from pending if previously queued
          ensureSyncQueues();
          state.progress.pendingMarks = state.progress.pendingMarks.filter(
            (m) => !(m && m.questId === id)
          );
          state.progress.lastSyncAt = new Date().toISOString();
          state.progress.lastSyncOk = true;
          persist();
          refreshSyncMetaUi();
        } else {
          learningSynced.delete(id);
          enqueuePendingMark(id, remoteStatus);
          if (!quiet) {
            if (data && data.message) toast("Sync: " + data.message + " · na fila");
            else toast("Sync falhou · na fila de retry");
          }
        }
      })
      .catch(() => {
        learningSynced.delete(id);
        enqueuePendingMark(id, remoteStatus);
        if (!quiet) toast("Sync offline · serve.py? marca na fila");
      });
  }

  let lastFocusPullAt = 0;
  function maybeSyncOnFocus() {
    if (!syncEnabled()) return;
    const now = Date.now();
    if (now - lastFocusPullAt < 5 * 60 * 1000) return;
    lastFocusPullAt = now;
    pullRoadmapMerge(true);
  }

  function applyStatus(id, status) {
    const leaf = leaves().find((l) => l.id === id);
    if (leaf && !leaf.unlocked && !isCleared(id)) {
      toast("Conclua a aula anterior + quiz");
      return;
    }
    if (status === "skip") {
      toast("Pular não libera a trilha nem dá XP — use Concluir + quiz");
    }
    const prev = (state.progress.nodes || {})[id];
    // Não rebaixa aula já concluída com "Em progresso"
    if (prev === "done" && (status === "learning" || status === "todo")) {
      toast("Aula já concluída — use o quiz se ainda estiver pendente");
      if (!lessonQuizPassed(id)) {
        setTimeout(() => openGateQuiz("lesson", id), 200);
      }
      return;
    }
    const prevLv = G().levelForXp(state.progress.xp).id;
    const r = G().setNodeStatus(state.progress, journeyTree(), id, status, contentMap());
    state.progress = r.progress;
    if (status === "done" && r.awarded) toast(r.messages.join(" · "));
    else toast(r.messages.length ? r.messages.join(" · ") : "Status: " + status);
    persist();
    maybeLevelUp(prevLv);
    renderAll();
    selectLesson(id);
    pushRoadmapMark(id, status);
    if (status === "done" && !lessonQuizPassed(id)) {
      setTimeout(() => openGateQuiz("lesson", id), 350);
    }
  }

  function resourceKey(kind, item) {
    if (kind === "video") return "v:" + (item.videoId || item.url || item.title || "");
    return "r:" + (item.url || item.title || "");
  }

  function resourceChecked(lessonId, key) {
    const bag = (state.progress.resourceChecks || {})[lessonId] || {};
    return !!bag[key];
  }

  function toggleResourceCheck(lessonId, key) {
    const all = { ...(state.progress.resourceChecks || {}) };
    const bag = { ...(all[lessonId] || {}) };
    bag[key] = !bag[key];
    all[lessonId] = bag;
    state.progress.resourceChecks = all;
    persist();
  }

  function openGateQuiz(kind, key) {
    setView("jornada");
    const panel = $("#detail");
    if (!panel) return;
    panel.classList.remove("empty-detail");

    if (kind === "lesson") {
      const bank = (state.data.quizzes && state.data.quizzes.questions) || {};
      const q = bank[key];
      const leaf = leaves().find((l) => l.id === key);
      if (!q) {
        // no quiz → auto-pass
        state.progress.quizAnswered = {
          ...(state.progress.quizAnswered || {}),
          [key]: { correct: true, at: new Date().toISOString(), auto: true }
        };
        persist();
        toast("Sem quiz cadastrado — liberado");
        renderAll();
        return;
      }
      state.activeSectionId = leaf ? leaf.sectionId : state.activeSectionId;
      panel.innerHTML = `
        <p class="eyebrow">Quiz da aula</p>
        <h2>${escapeHtml((leaf && leaf.title) || key)}</h2>
        <p class="muted">Acerte para liberar a próxima aula.</p>
        <div class="quiz-card" style="margin-top:0.75rem;box-shadow:none">
          <div class="quiz-progress">1 pergunta</div>
          ${
            q.scenario
              ? `<div class="quiz-scenario"><span class="quiz-scenario-label">Enunciado</span><p>${escapeHtml(
                  q.scenario
                )}</p></div>`
              : ""
          }
          <h3 class="quiz-prompt">${escapeHtml(q.prompt)}</h3>
          <div class="quiz-options" id="gate-opts"></div>
          <div id="gate-fb"></div>
        </div>`;
      const opts = $("#gate-opts");
      q.options.forEach((opt, i) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "quiz-opt";
        b.textContent = opt;
        b.addEventListener("click", () => {
          const ok = i === q.answer;
          opts.querySelectorAll("button").forEach((x) => (x.disabled = true));
          b.classList.add(ok ? "correct" : "wrong");
          const fb = $("#gate-fb");
          fb.innerHTML = `<div class="quiz-explain">${
            ok ? "Certo." : "Ainda não."
          } ${escapeHtml(q.explain || "")}</div>
            <div class="actions-row" style="border:0;padding-top:0.6rem">
              <button type="button" class="btn btn-amber" id="gate-next">${
                ok ? "Seguir" : "Tentar de novo"
              }</button>
            </div>`;
          state.progress.quizAnswered = { ...(state.progress.quizAnswered || {}) };
          if (ok) {
            const first = !state.progress.quizAnswered[key]?.correct;
            state.progress.quizAnswered[key] = {
              correct: true,
              gatePassed: true,
              at: new Date().toISOString(),
              v: quizBankVersion()
            };
            if (first) {
              const per = (state.data.quizzes && state.data.quizzes.xpPerCorrect) || 15;
              const prevLv = state.lastLevelId;
              state.progress = G().awardQuizXp(state.progress, per);
              maybeLevelUp(prevLv);
              toast(`Quiz ok · +${per} XP`);
            }
            persist();
          } else {
            const prev = state.progress.quizAnswered[key] || {};
            state.progress.quizAnswered[key] = {
              ...prev,
              // Erro no gate só conta se a aula ainda não tinha passado.
              correct: !!(prev.correct || prev.gatePassed),
              gatePassed: !!(prev.gatePassed || prev.correct),
              at: new Date().toISOString()
            };
            persist();
          }
          $("#gate-next").onclick = () => {
            if (ok) advanceFromLesson(key);
            else openGateQuiz("lesson", key);
          };
        });
        opts.appendChild(b);
      });
      return;
    }

    // topic quiz
    const pack = topicQuizBank(key);
    if (!pack || !(pack.questions || []).length) {
      state.progress.topicQuizzes = {
        ...(state.progress.topicQuizzes || {}),
        [key]: { passed: true, auto: true }
      };
      persist();
      renderAll();
      return;
    }
    const queue = pack.questions.slice();
    let index = 0;
    let correct = 0;
    const renderOne = () => {
      const q = queue[index];
      panel.innerHTML = `
        <p class="eyebrow">Quiz do bloco</p>
        <h2>${escapeHtml(pack.title || key)}</h2>
        <p class="muted">Acerte as ${queue.length} para liberar o próximo módulo.</p>
        <div class="quiz-card" style="margin-top:0.75rem;box-shadow:none">
          <div class="quiz-progress">Pergunta ${index + 1} de ${queue.length}</div>
          ${
            q.scenario
              ? `<div class="quiz-scenario"><span class="quiz-scenario-label">Enunciado</span><p>${escapeHtml(
                  q.scenario
                )}</p></div>`
              : ""
          }
          <h3 class="quiz-prompt">${escapeHtml(q.prompt)}</h3>
          <div class="quiz-options" id="gate-opts"></div>
          <div id="gate-fb"></div>
        </div>`;
      const opts = $("#gate-opts");
      q.options.forEach((opt, i) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "quiz-opt";
        b.textContent = opt;
        b.addEventListener("click", () => {
          const ok = i === q.answer;
          if (ok) correct += 1;
          opts.querySelectorAll("button").forEach((x) => (x.disabled = true));
          b.classList.add(ok ? "correct" : "wrong");
          const fb = $("#gate-fb");
          fb.innerHTML = `<div class="quiz-explain">${escapeHtml(q.explain || "")}</div>
            <div class="actions-row" style="border:0;padding-top:0.6rem">
              <button type="button" class="btn btn-amber" id="gate-next">Continuar</button>
            </div>`;
          $("#gate-next").onclick = () => {
            index += 1;
            if (index >= queue.length) finishTopicGate(key, correct, queue.length);
            else renderOne();
          };
        });
        opts.appendChild(b);
      });
    };
    renderOne();
  }

  function finishTopicGate(topicId, correct, total) {
    const pass = correct === total;
    const panel = $("#detail");
    if (!pass) {
      panel.innerHTML = `
        <p class="eyebrow">Quiz do bloco</p>
        <h2>Ainda não</h2>
        <p>${correct}/${total} certas. Refaça o bloco (precisa gabaritar).</p>
        <button type="button" class="btn btn-amber" id="gate-retry">Tentar de novo</button>`;
      $("#gate-retry").onclick = () => openGateQuiz("topic", topicId);
      return;
    }
    const prev = (state.progress.topicQuizzes || {})[topicId];
    state.progress.topicQuizzes = {
      ...(state.progress.topicQuizzes || {}),
      [topicId]: {
        passed: true,
        score: correct,
        at: new Date().toISOString(),
        v: quizBankVersion()
      }
    };
    let xp = 0;
    if (!prev || !prev.passed) {
      xp = (state.data.quizzes && state.data.quizzes.xpTopicPass) || 45;
      const prevLv = state.lastLevelId;
      state.progress = G().awardQuizXp(state.progress, xp);
      maybeLevelUp(prevLv);
    }
    persist();
    panel.innerHTML = `
      <p class="eyebrow">Quiz do bloco</p>
      <h2>Bloco liberado</h2>
      <p>${correct}/${total}${xp ? ` · +${xp} XP` : ""}</p>
      <button type="button" class="btn btn-amber" id="gate-go">Seguir</button>`;
    $("#gate-go").onclick = () => {
      const kids = ((journeySections().flatMap((s) => s.topics || []).find((t) => t.id === topicId) || {}).children) || [];
      const last = kids[kids.length - 1];
      if (last) advanceFromLesson(last.id);
      else {
        renderAll();
        const n = nextLeaf();
        if (n) selectLesson(n.id);
        else renderContinue();
      }
    };
    toast(xp ? `Bloco ok · +${xp} XP` : "Bloco ok");
    renderAll();
  }

  function allRewards() {
    const S = G().SHOP;
    return [
      ...S.today.map((r) => ({ ...r, bucket: "hoje" })),
      ...S.week.map((r) => ({ ...r, bucket: "semana" })),
      ...S.bigGoals.map((r) => ({ ...r, bucket: "meta" }))
    ];
  }

  function renderLoja() {
    state.progress = G().rollDay(state.progress);
    const p = state.progress;
    const avail = G().availableXp(p);
    $("#loja-saldo").textContent = fmt(avail) + " XP";
    $("#loja-break").textContent = `aulas +${fmt(p.lessonXp || 0)} · gastos −${fmt(
      p.spentXp || 0
    )} · semana fecha em ${weekEndsIn()}`;
    refreshSyncStatusUi();

    const stock = p.stock || {};
    const caps = G().SHOP.stockCaps;
    let stockHtml = `
      <div class="chip">Descanso <strong>${stock.restDays || 0}/${caps.restDays}</strong></div>
      <div class="chip">Escudos <strong>${stock.shields || 0}/${caps.shields}</strong></div>`;
    if ((stock.shields || 0) > 0 && G().streakAtRisk(p)) {
      stockHtml += `<button type="button" class="btn btn-amber" id="use-shield">Usar escudo agora</button>`;
    }
    if ((stock.restDays || 0) > 0 && G().streakAtRisk(p)) {
      stockHtml += `<button type="button" class="btn" id="use-rest">Usar descanso agora</button>`;
    }
    $("#loja-estoque").innerHTML = stockHtml;
    const shieldBtn = $("#use-shield");
    if (shieldBtn) {
      shieldBtn.addEventListener("click", () => {
        const res = G().useShield(state.progress);
        if (!res.ok) return toast(res.reason);
        state.progress = res.progress;
        persist();
        toast("Escudo usado — streak protegido");
        renderAll();
      });
    }
    const restBtn = $("#use-rest");
    if (restBtn) {
      restBtn.addEventListener("click", () => {
        const res = G().useRestDay(state.progress);
        if (!res.ok) return toast(res.reason);
        state.progress = res.progress;
        persist();
        toast("Descanso usado — streak protegido");
        renderAll();
      });
    }

    const toggle = $("#afford-toggle");
    toggle.classList.toggle("on", !!p.studyBeforeSpend);
    toggle.setAttribute("aria-pressed", p.studyBeforeSpend ? "true" : "false");

    const goals = $("#loja-goals");
    goals.innerHTML = "";
    G().SHOP.bigGoals.forEach((g) => {
      const pct = Math.min(100, Math.round((avail / g.cost) * 100));
      const faltam = Math.max(0, g.cost - avail);
      const eta = G().etaDate(p, faltam);
      const card = document.createElement("div");
      card.className = "goal-card";
      const can = G().canBuy(p, g);
      card.innerHTML = `
        <h3>${escapeHtml(g.name)}</h3>
        <div class="phase-bar"><i style="width:${pct}%"></i></div>
        <p class="muted" style="margin:0.55rem 0 0">${fmt(avail)} de ${fmt(g.cost)} XP · ${pct}%</p>
        <p class="muted" style="margin:0.25rem 0 0">No seu ritmo: ${eta} · faltam ${fmt(faltam)}</p>
        <div class="actions-row" style="border:0;padding-top:0.6rem;margin-top:0.4rem">
          <button type="button" class="btn btn-amber" data-buy="${g.id}" ${
            can.ok ? "" : "disabled"
          }>Resgatar</button>
        </div>`;
      goals.appendChild(card);
    });

    const grid = $("#loja-rewards");
    grid.innerHTML = "";

    function section(label, items) {
      const lab = document.createElement("div");
      lab.className = "section-label";
      lab.style.gridColumn = "1 / -1";
      lab.textContent = label;
      grid.appendChild(lab);
      items.forEach((r) => {
        const check = G().canBuy(p, r);
        const card = document.createElement("div");
        card.className = "reward" + (check.ok ? "" : " locked");
        const need =
          r.needStudyMin != null
            ? `Precisa ${Math.floor(r.needStudyMin / 60)}h${String(r.needStudyMin % 60).padStart(2, "0")} de aula`
            : r.weekendOnly
              ? "Só sábado e domingo"
              : "";
        const faltamXp = Math.max(0, r.cost - avail);
        const pctXp = Math.min(100, Math.round((avail / Math.max(1, r.cost)) * 100));
        card.innerHTML = `
          <strong>${escapeHtml(r.name)}</strong>
          <div class="cost">${fmt(r.cost)} XP</div>
          <p class="muted" style="margin:0;font-size:0.8rem">${escapeHtml(need)}</p>
          ${
            faltamXp > 0
              ? `<div class="phase-bar" style="margin-top:0.45rem"><i style="width:${pctXp}%"></i></div>
                 <p class="muted" style="margin:0.25rem 0 0;font-size:0.78rem">Faltam ${fmt(faltamXp)} XP</p>`
              : ""
          }
          ${
            check.ok
              ? `<div class="actions-row" style="border:0;padding:0.5rem 0 0;margin:0">
                  <button type="button" class="btn btn-amber" data-buy="${r.id}">Comprar</button>
                </div>`
              : `<div class="lock">${escapeHtml(check.reason)}</div>`
          }`;
        grid.appendChild(card);
      });
    }

    const S = G().SHOP;
    section("Para hoje", S.today);
    section("Para a semana", S.week);

    grid.querySelectorAll("[data-buy]").forEach((btn) => {
      btn.addEventListener("click", () => buy(btn.getAttribute("data-buy")));
    });
    goals.querySelectorAll("[data-buy]").forEach((btn) => {
      btn.addEventListener("click", () => buy(btn.getAttribute("data-buy")));
    });
  }

  function buy(id) {
    const reward = allRewards().find((r) => r.id === id);
    if (!reward) return;
    const res = G().buyReward(state.progress, reward);
    if (!res.ok) return toast(res.reason);
    state.progress = res.progress;
    persist();
    toast("Comprou: " + reward.name);
    renderAll();
  }

  function formatTimer() {
    let ms = state.timerAccumMs;
    if (state.timerOn && state.timerStartedAt) ms += Date.now() - state.timerStartedAt;
    const sec = Math.floor(ms / 1000);
    $("#timer-clock").textContent =
      String(Math.floor(sec / 60)).padStart(2, "0") + ":" + String(sec % 60).padStart(2, "0");
  }

  function syncTimerUi() {
    const bar = $("#timer-bar");
    const focoBtn = $("#nav-foco");
    if (bar) bar.hidden = !state.timerOn;
    if (focoBtn) {
      focoBtn.hidden = !!state.timerOn;
      focoBtn.setAttribute("aria-pressed", state.timerOn ? "true" : "false");
    }
    formatTimer();
  }

  const TIMER_KEY = "studyquest.timer";

  function saveTimerState() {
    try {
      sessionStorage.setItem(
        TIMER_KEY,
        JSON.stringify({
          on: state.timerOn,
          startedAt: state.timerStartedAt,
          accum: state.timerAccumMs,
          lessonId: state.timerLessonId
        })
      );
    } catch (_) {}
  }

  function restoreTimerState() {
    try {
      const raw = JSON.parse(sessionStorage.getItem(TIMER_KEY) || "null");
      if (!raw) return;
      state.timerAccumMs = Number(raw.accum) || 0;
      state.timerLessonId = raw.lessonId || null;
      if (raw.on && raw.startedAt) {
        state.timerOn = true;
        state.timerStartedAt = Number(raw.startedAt) || Date.now();
        clearInterval(state.timerTick);
        state.timerTick = setInterval(formatTimer, 250);
      }
    } catch (_) {}
  }

  function startTimer() {
    if (state.timerOn) {
      toast("Foco já está ligado");
      syncTimerUi();
      return;
    }
    state.timerOn = true;
    state.timerStartedAt = Date.now();
    state.timerLessonId = state.selectedId || state.timerLessonId;
    clearInterval(state.timerTick);
    state.timerTick = setInterval(formatTimer, 250);
    saveTimerState();
    syncTimerUi();
    toast("Foco ligado — o relógio sobe no topo");
  }

  async function stopTimer() {
    if (state.timerOn && state.timerStartedAt) {
      state.timerAccumMs += Date.now() - state.timerStartedAt;
    }
    state.timerOn = false;
    state.timerStartedAt = null;
    clearInterval(state.timerTick);
    state.timerTick = null;
    const minutes = state.timerAccumMs / 60000;
    const prevLv = G().levelForXp(state.progress.xp).id;
    if (minutes >= 0.5) {
      state.progress = G().addSessionMinutes(state.progress, minutes);
      const lessonId = state.timerLessonId || state.selectedId;
      if (lessonId) {
        state.progress.lessonFocusMin = { ...(state.progress.lessonFocusMin || {}) };
        state.progress.lessonFocusMin[lessonId] =
          (state.progress.lessonFocusMin[lessonId] || 0) + Math.round(minutes);
      }
      if (window.SQDrive && SQDrive.appendSession) {
        await SQDrive.appendSession({
          at: new Date().toISOString(),
          minutes: Math.round(minutes * 10) / 10,
          nodeId: lessonId
        });
      }
      toast(`Sessão ~${Math.round(minutes)} min · +${Math.round(minutes)} XP`);
      persist();
      maybeLevelUp(prevLv);
      renderAll();
    } else if (minutes > 0) {
      toast("Sessão muito curta (mín. ~30s)");
    }
    state.timerAccumMs = 0;
    state.timerLessonId = null;
    saveTimerState();
    syncTimerUi();
  }

  function setView(name) {
    if (name === "grade" && !activeStudy().grade) {
      toast("A grade da faculdade é da trilha de Sistemas de Informação");
      name = "jornada";
    }
    state.view = name;
    document.querySelectorAll(".nav-btn").forEach((b) => {
      b.classList.toggle("on", b.dataset.view === name);
    });
    $("#view-jornada").classList.toggle("on", name === "jornada");
    const estudosView = $("#view-estudos");
    if (estudosView) estudosView.classList.toggle("on", name === "estudos");
    const desafioView = $("#view-desafio");
    if (desafioView) desafioView.classList.toggle("on", name === "desafio");
    $("#view-quiz").classList.toggle("on", name === "quiz");
    $("#view-loja").classList.toggle("on", name === "loja");
    const gradeView = $("#view-grade");
    if (gradeView) gradeView.classList.toggle("on", name === "grade");
    document.querySelectorAll(".nav-btn").forEach((b) => {
      if (b.dataset.view === name) b.setAttribute("aria-current", "page");
      else b.removeAttribute("aria-current");
    });
    if (name === "loja") renderLoja();
    if (name === "quiz") renderQuizHome();
    if (name === "desafio") renderDesafioHome();
    if (name === "grade") renderGrade();
    if (name === "estudos") renderStudies();
  }

  function renderAll() {
    renderStudyChrome();
    renderSidebar();
    renderPhases();
    refreshTrackLock();
    if (state.track === "catalog") renderCatalogHome();
    if (state.view === "loja") renderLoja();
    if (state.view === "quiz") renderQuizHome();
    if (state.view === "desafio") renderDesafioHome();
    if (state.view === "grade") renderGrade();
    if (state.view === "estudos") renderStudies();
  }

  function renderStudyChrome() {
    const study = activeStudy();
    const chip = $("#study-chip");
    if (chip) chip.textContent = study.short || study.title || "Estudo";
    const heading = $("#study-heading");
    if (heading) heading.textContent = study.title || "Estudo";
    const track = $("#track-trilha0");
    if (track) track.textContent = "Trilha · " + (study.short || study.title || "estudo");
    const gradeBtn = $("#nav-grade");
    if (gradeBtn) gradeBtn.hidden = !study.grade;
    const sel = $("#study-switch");
    if (sel && state.registry) {
      const current = sel.value;
      sel.innerHTML = "";
      (state.registry.studies || []).forEach((s) => {
        if (!studyIsOpen(s)) return;
        const opt = document.createElement("option");
        opt.value = s.id;
        opt.textContent = s.title;
        sel.appendChild(opt);
      });
      sel.value = study.id;
      if (!sel.value && current) sel.value = current;
    }
  }

  function renderStudies() {
    const root = $("#study-cards");
    if (!root || !state.registry) return;
    root.innerHTML = "";
    (state.registry.studies || []).forEach((study) => {
      const card = document.createElement("button");
      card.type = "button";
      card.className = "study-card" + (study.id === state.studyId ? " on" : "");
      const done = window.SQStudies ? SQStudies.studyDoneCount(state.progress, study.id) : 0;
      const total = study.leafCount ? ` · ${done}/${study.leafCount} aulas` : (done ? ` · ${done} aulas feitas` : "");
      const status = study.status === "ready" || study.kind === "si" ? "Pronto" : study.status === "partial" ? "Base pronta" : "Montando";
      card.innerHTML = `<strong>${escapeHtml(study.title)}</strong><span class="muted">${escapeHtml(status)}${escapeHtml(total)}</span>`;
      card.disabled = !studyIsOpen(study);
      card.addEventListener("click", () => openStudy(study.id));
      root.appendChild(card);
    });
  }

  async function refreshRegistry() {
    if (!window.SQStudies) return;
    state.registry = await SQStudies.loadRegistry();
    renderStudyChrome();
    if (state.view === "estudos") renderStudies();
  }

  async function openStudy(studyId) {
    const study = SQStudies.findStudy(studyId);
    if (!studyIsOpen(study)) {
      toast("Esse estudo ainda está sendo montado");
      return;
    }
    if (study.id === state.studyId && state.data) {
      setView("jornada");
      setTrack("trilha0");
      return;
    }
    try {
      persist();
      SQStudies.switchStudy(state.progress, study.id);
      state.studyId = study.id;
      state.data = await SQRoadmap.loadAll(study);
      state.selectedId = null;
      state.openPhases.clear();
      const secs = journeySections();
      state.activeSectionId = (secs[0] && secs[0].id) || null;
      persist();
      setTrack("trilha0");
      setView("jornada");
      renderAll();
      const first = resumeLesson();
      if (first) selectLesson(first.id);
      toast("Estudo: " + (study.title || study.id));
    } catch (err) {
      toast("Não abri o estudo: " + (err.message || err));
    }
  }

  async function pollStudyStatus(studyId) {
    const statusEl = $("#study-ingest-status");
    for (let i = 0; i < 240; i++) {
      try {
        const res = await fetch("/api/studies/status?id=" + encodeURIComponent(studyId), { cache: "no-store" });
        const data = await res.json();
        if (statusEl) statusEl.textContent = data.message || data.status || "";
        if (data.status === "ready" || data.status === "partial" || data.status === "error") {
          await refreshRegistry();
          if (data.status === "error") toast(data.message || "Falha ao montar o estudo");
          else {
            toast(data.status === "ready" ? "Estudo pronto" : "Base pronta — vídeos podem ainda estar entrando");
            await openStudy(studyId);
          }
          return;
        }
      } catch (_) {}
      await new Promise((r) => setTimeout(r, 1500));
    }
  }

  function renderGrade() {
    const root = $("#grade-list");
    const summary = $("#grade-summary");
    if (!root || !state.data) return;
    const cov = SQRoadmap.gradeCoverage(
      state.data.grade,
      state.data.si,
      state.progress,
      quizzesPack(),
      projectsPack(),
      quizBankVersion()
    );
    if (summary) {
      const gaps = cov.gapCount
        ? `<div class="chip">Lacunas <strong>${cov.gapCount}</strong></div>`
        : "";
      summary.innerHTML = `<div class="chip">Cobertura média <strong>${cov.averagePct}%</strong></div>${gaps}`;
    }
    root.innerHTML = "";
    let lastMod = "";
    (cov.disciplines || []).forEach((d) => {
      if (d.module !== lastMod) {
        lastMod = d.module;
        const h = document.createElement("h3");
        h.className = "grade-mod";
        h.textContent = d.module;
        root.appendChild(h);
      }
      const open = !d.skipped && state.gradeOpenId === d.id;
      const row = document.createElement("button");
      row.type = "button";
      row.className =
        "grade-row" +
        (d.skipped ? " skip" : d.lacuna ? " gap" : d.covered ? " ok" : d.partial ? " partial" : "") +
        (open ? " open" : "");
      const pct = d.skipped
        ? "fora da trilha"
        : d.lacuna
          ? "lacuna"
          : `${d.pct || 0}% · ${d.doneLessons || 0}/${d.totalLessons || 0} aulas${d.partial ? " · parcial" : ""}`;
      row.setAttribute("aria-expanded", open ? "true" : "false");
      row.innerHTML = `<strong>${escapeHtml(d.name)}</strong><span>${escapeHtml(pct)}</span>`;
      if (!d.skipped) {
        row.addEventListener("click", () => {
          state.gradeOpenId = open ? null : d.id;
          renderGrade();
        });
      } else {
        row.disabled = true;
      }
      root.appendChild(row);
      if (!open) return;
      const panel = document.createElement("div");
      panel.className = "grade-lessons";
      if (d.gap) {
        const note = document.createElement("p");
        note.className = "grade-gap";
        note.textContent = d.gap;
        panel.appendChild(note);
      }
      if (d.lacuna && !(d.lessons || []).length) {
        root.appendChild(panel);
        return;
      }
      let lastSection = "";
      let lastTopic = "";
      (d.lessons || []).forEach((lesson) => {
        if (lesson.sectionTitle !== lastSection) {
          lastSection = lesson.sectionTitle;
          lastTopic = "";
          const secHead = document.createElement("p");
          secHead.className = "grade-lesson-sec";
          secHead.textContent = lesson.sectionTitle;
          panel.appendChild(secHead);
        }
        if (lesson.topicTitle !== lastTopic) {
          lastTopic = lesson.topicTitle;
          const topicHead = document.createElement("p");
          topicHead.className = "grade-lesson-topic";
          topicHead.textContent = lesson.topicTitle;
          panel.appendChild(topicHead);
        }
        const item = document.createElement("button");
        item.type = "button";
        item.className =
          "grade-lesson" + (lesson.done ? " done" : lesson.learning ? " learning" : "");
        const mark = lesson.done ? "Feita" : lesson.learning ? "Em progresso" : "A fazer";
        item.innerHTML = `<span>${escapeHtml(lesson.title)}</span><span>${escapeHtml(mark)}</span>`;
        item.addEventListener("click", (ev) => {
          ev.stopPropagation();
          setView("jornada");
          selectLesson(lesson.id);
        });
        panel.appendChild(item);
      });
      root.appendChild(panel);
    });
  }

  /* —— Desafios —— */
  function renderDesafioHome() {
    const pack = projectsPack();
    const list = SQProjects.listProjects(pack);
    const secs = journeySections();
    const doneN = list.filter((p) => SQProjects.isProjectPassed(state.progress, p.id)).length;
    const stats = $("#desafio-stats");
    if (stats) {
      stats.innerHTML = `
        <div class="chip">Passou <strong>${doneN}/${list.length}</strong></div>
        <div class="chip">Cada desafio pede todos os campos certos</div>
        <div class="chip">XP desafios <strong>${fmt(state.progress.projectXp || 0)}</strong></div>`;
    }
    const root = $("#desafio-list");
    if (!root) return;
    root.innerHTML = "";
    list.forEach((p) => {
      const sec = secs.find((s) => s.id === p.afterSectionId);
      // Mesma regra do unlock de seção: Done + quizzes aula/bloco
      const ready = sec ? sectionFullyValidated(sec) : false;
      const passed = SQProjects.isProjectPassed(state.progress, p.id);
      const locked = !ready;
      const card = document.createElement("button");
      card.type = "button";
      card.className =
        "desafio-card" + (passed ? " passed" : "") + (locked ? " locked" : "");
      card.disabled = locked;
      card.innerHTML = `
        <span class="eyebrow">${escapeHtml(p.eyebrow)}</span>
        <strong>${escapeHtml(p.title)}</strong>
        <span class="muted">${
          locked
            ? "Conclua aulas + quizzes da seção"
            : passed
              ? "Validado ✓"
              : "Pronto para enviar"
        }</span>`;
      card.addEventListener("click", () => openDesafio(p.id));
      root.appendChild(card);
    });
  }

  function openDesafio(projectId) {
    const pack = projectsPack();
    const project = SQProjects.listProjects(pack).find((p) => p.id === projectId);
    const panel = $("#desafio-panel");
    if (!project || !panel) return;
    const sec = journeySections().find((s) => s.id === project.afterSectionId);
    if (sec && !sectionFullyValidated(sec) && !SQProjects.isProjectPassed(state.progress, project.id)) {
      toast("Conclua aulas + quizzes da seção antes do desafio");
      return;
    }
    setView("desafio");
    const passed = SQProjects.isProjectPassed(state.progress, project.id);
    const fieldsHtml = (project.fields || [])
      .map((f) => {
        if (f.type === "choice") {
          const opts = (f.options || [])
            .map(
              (o) =>
                `<label class="desafio-opt"><input type="radio" name="f-${escapeAttr(
                  f.id
                )}" value="${escapeAttr(o.value)}" /> ${escapeHtml(o.label)}</label>`
            )
            .join("");
          return `<div class="desafio-field" data-fid="${escapeAttr(f.id)}">
            <label>${escapeHtml(f.label)}</label>
            <p class="muted">${escapeHtml(f.hint || "")}</p>
            <div class="desafio-opts">${opts}</div>
            <p class="field-msg muted" hidden></p>
          </div>`;
        }
        const tag = f.type === "pairs" || (f.hint || "").length > 40 ? "textarea" : "input";
        return `<div class="desafio-field" data-fid="${escapeAttr(f.id)}">
          <label for="f-${escapeAttr(f.id)}">${escapeHtml(f.label)}</label>
          <p class="muted">${escapeHtml(f.hint || "")}</p>
          <${tag} id="f-${escapeAttr(f.id)}" ${
            tag === "input" ? 'type="text"' : 'rows="3"'
          } placeholder="${escapeAttr(f.placeholder || "")}" ${
            passed ? "disabled" : ""
          }></${tag}>
          <p class="field-msg muted" hidden></p>
        </div>`;
      })
      .join("");

    panel.hidden = false;
    panel.innerHTML = `
      <p class="eyebrow">${escapeHtml(project.eyebrow)}</p>
      <h2>${escapeHtml(project.title)}</h2>
      <div class="block"><h4>Cenário</h4><p>${escapeHtml(project.scenario).replace(
        /\n/g,
        "<br>"
      )}</p></div>
      <div class="block"><h4>Objetivo</h4><p>${escapeHtml(project.goal)}</p></div>
      <div class="block"><h4>Restrições</h4><ul>${(project.constraints || [])
        .map((c) => `<li>${escapeHtml(c)}</li>`)
        .join("")}</ul></div>
      ${
        (project.factAnchors || []).length
          ? `<div class="block"><h4>Vocabulário da seção</h4>
        <p>${escapeHtml((project.factAnchors || []).slice(0, 10).join(", "))}</p>
        <p class="muted" style="margin-top:0.4rem">Títulos das aulas desta seção. Use-os para nomear o caso.</p>
        ${
          (project.relatedReads || []).length
            ? `<ul class="read-list">${(project.relatedReads || [])
                .slice(0, 4)
                .map(
                  (r) =>
                    `<li><a href="${escapeAttr(safeUrl(r.url))}" target="_blank" rel="noopener">${escapeHtml(
                      r.title || r.url
                    )}</a></li>`
                )
                .join("")}</ul>`
            : ""
        }
      </div>`
          : ""
      }
      <div class="block job">
        <h4>Entrada</h4><p>${escapeHtml(project.inputNote || "")}</p>
        <h4 style="margin-top:0.6rem">Saída</h4><p>${escapeHtml(project.outputNote || "")}</p>
      </div>
      <form id="desafio-form" class="desafio-form">${fieldsHtml}
        <div class="actions-row">
          <button type="submit" class="btn btn-amber" ${passed ? "disabled" : ""}>${
            passed ? "Já validado" : "Enviar para validar"
          }</button>
          <button type="button" class="btn" id="desafio-back">Lista</button>
        </div>
        <div id="desafio-result" class="desafio-result" hidden></div>
      </form>`;

    $("#desafio-back").addEventListener("click", () => {
      panel.hidden = true;
      renderDesafioHome();
    });
    const form = $("#desafio-form");
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      if (passed) return;
      submitDesafio(project);
    });
    panel.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function readDesafioSubmission(project) {
    const out = {};
    (project.fields || []).forEach((f) => {
      if (f.type === "choice") {
        const checked = document.querySelector(`input[name="f-${f.id}"]:checked`);
        out[f.id] = checked ? checked.value : "";
      } else {
        const el = document.getElementById("f-" + f.id);
        out[f.id] = el ? el.value : "";
      }
    });
    return out;
  }

  function desafioAdvanceText(project) {
    const pack = projectsPack();
    const same = SQProjects.projectsForSection(pack, project.afterSectionId);
    const pendingSame = same.some(
      (item) => item.id !== project.id && !SQProjects.isProjectPassed(state.progress, item.id)
    );
    if (pendingSame) return "Ainda falta outro desafio desta seção.";
    const secs = journeySections();
    const idx = secs.findIndex((s) => s.id === project.afterSectionId);
    const next = idx >= 0 ? secs[idx + 1] : null;
    if (next && sectionUnlocked(idx + 1)) return `${next.title} liberada.`;
    return "Seção validada.";
  }

  function submitDesafio(project) {
    const pack = projectsPack();
    const submission = readDesafioSubmission(project);
    const verdict = SQProjects.validateProject(project, submission, pack);
    state.progress.projects = { ...(state.progress.projects || {}) };
    const prev = state.progress.projects[project.id] || { attempts: 0, passed: false };
    const attempts = (prev.attempts || 0) + 1;
    const fieldNodes = document.querySelectorAll(".desafio-field");
    fieldNodes.forEach((node) => {
      const fid = node.getAttribute("data-fid");
      const msg = node.querySelector(".field-msg");
      const r = verdict.results[fid];
      node.classList.toggle("ok", !!(r && r.ok));
      node.classList.toggle("bad", !!(r && !r.ok));
      if (msg) {
        msg.hidden = false;
        msg.textContent = r ? (r.ok ? "Certo neste campo" : "Ajustar: " + (r.detail || "revisar")) : "";
      }
    });
    const box = $("#desafio-result");
    if (verdict.ok) {
      let xpGain = 0;
      if (!prev.passed) {
        const prevLv = state.lastLevelId;
        xpGain = (pack.xpPass || 120) | 0;
        state.progress = G().awardProjectXp(state.progress, xpGain);
        maybeLevelUp(prevLv);
      }
      state.progress.projects[project.id] = {
        passed: true,
        attempts,
        at: new Date().toISOString()
      };
      persist();
      box.hidden = false;
      box.className = "desafio-result ok";
      box.innerHTML = `<strong>Passou</strong> · ${verdict.passed}/${verdict.total} campos${
        xpGain ? ` · +${xpGain} XP` : ""
      }. ${desafioAdvanceText(project)}`;
      toast(xpGain ? `Desafio ok · +${xpGain} XP` : "Desafio ok");
      renderAll();
      openDesafio(project.id);
    } else {
      state.progress.projects[project.id] = {
        passed: false,
        attempts,
        lastFail: new Date().toISOString()
      };
      persist();
      box.hidden = false;
      box.className = "desafio-result bad";
      const hints = (verdict.hints || []).map((h) => `<li>${escapeHtml(h)}</li>`).join("");
      box.innerHTML = `<strong>Ainda não</strong> · ${verdict.passed}/${verdict.total} campos ok
        (precisa acertar todos os campos).
        <p class="muted" style="margin:0.4rem 0 0">Campos em vermelho mostram o que ajustar — gabarito continua oculto.</p>
        <ul>${hints}</ul>`;
      toast(`Desafio: ${verdict.passed}/${verdict.total}`);
    }
  }

  /* —— Quiz —— */
  function quizBank() {
    return (state.data.quizzes && state.data.quizzes.questions) || {};
  }

  function availableQuizItems() {
    if (window.SQQuizUI && SQQuizUI.availableQuizItems) return SQQuizUI.availableQuizItems();
    const bank = quizBank();
    const answered = state.progress.quizAnswered || {};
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
    if (window.SQQuizUI && SQQuizUI.renderQuizHome) return SQQuizUI.renderQuizHome();
    const items = availableQuizItems();
    $("#quiz-lead").textContent = !items.length
      ? "Acerte o quiz da aula na jornada para liberar a revisão."
      : state.quizPrioritize
        ? `Revisão de ${items.length} aula(s). Prioridade: erros recentes, depois o mesmo bloco. Errar aqui não trava a trilha.`
        : `Revisão de ${items.length} aula(s) com o quiz do gate já certo. Errar aqui não trava a trilha.`;
    const prioritize = $("#quiz-prioritize");
    if (prioritize) prioritize.checked = !!state.quizPrioritize;
    $("#quiz-stats").innerHTML = `
      <div class="chip">Disponíveis <strong>${items.length}</strong></div>
      <div class="chip">Quiz XP <strong>${fmt(state.progress.quizXp || 0)}</strong></div>`;
    $("#quiz-start").disabled = items.length === 0;
    if (!state.quiz.queue.length) {
      $("#quiz-card").hidden = true;
      $("#quiz-result").hidden = true;
    }
  }

  function startQuiz(forceAll) {
    const items = availableQuizItems();
    let pool = forceAll ? items : items.filter((x) => !x.already);
    if (!pool.length) pool = items;
    if (!pool.length) {
      toast("Acerte o quiz da aula na jornada para liberar a revisão");
      return;
    }
    const order = window.SQQuizPriority && SQQuizPriority.prioritizeReview;
    pool = order
      ? order(pool, state.progress.quizAnswered || {}, { prioritize: !!state.quizPrioritize })
      : pool.slice().sort(() => Math.random() - 0.5);
    state.quiz = {
      queue: pool,
      index: 0,
      correct: 0,
      answered: false,
      picked: null,
      awardedIds: new Set()
    };
    $("#quiz-result").hidden = true;
    renderQuizQuestion();
  }

  function renderQuizQuestion() {
    const qz = state.quiz;
    const card = $("#quiz-card");
    if (qz.index >= qz.queue.length) {
      finishQuiz();
      return;
    }
    const item = qz.queue[qz.index];
    const q = item.q;
    card.hidden = false;
    card.innerHTML = `
      <div class="quiz-progress">Pergunta ${qz.index + 1} de ${qz.queue.length} · ${escapeHtml(
        item.topicTitle
      )} · ${escapeHtml(item.title)}</div>
      ${
        q.scenario
          ? `<div class="quiz-scenario"><span class="quiz-scenario-label">Enunciado</span><p>${escapeHtml(
              q.scenario
            )}</p></div>`
          : ""
      }
      <h2 class="quiz-prompt">${escapeHtml(q.prompt)}</h2>
      <div class="quiz-options" id="quiz-options"></div>
      <div id="quiz-feedback"></div>
      <div class="actions-row" style="border:0;padding-top:0.75rem;margin-top:0.5rem">
        <button type="button" class="btn btn-amber" id="quiz-next" ${
          qz.answered ? "" : "disabled"
        }>Próxima</button>
      </div>`;
    const opts = $("#quiz-options");
    (q.options || []).forEach((opt, i) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "quiz-opt";
      b.textContent = opt;
      if (qz.answered) {
        b.disabled = true;
        if (i === q.answer) b.classList.add("correct");
        if (qz.picked === i && i !== q.answer) b.classList.add("wrong");
      } else {
        b.addEventListener("click", () => answerQuiz(i));
      }
      opts.appendChild(b);
    });
    if (qz.answered) {
      const fb = $("#quiz-feedback");
      const ok = qz.picked === q.answer;
      fb.innerHTML = `<div class="quiz-explain">${
        ok ? "Certo." : "Quase."
      } ${escapeHtml(q.explain || "")}</div>`;
    }
    const next = $("#quiz-next");
    if (next) {
      next.addEventListener("click", () => {
        state.quiz.index += 1;
        state.quiz.answered = false;
        state.quiz.picked = null;
        renderQuizQuestion();
      });
    }
  }

  function answerQuiz(picked) {
    const qz = state.quiz;
    if (qz.answered) return;
    const item = qz.queue[qz.index];
    const q = item.q;
    qz.answered = true;
    qz.picked = picked;
    const ok = picked === q.answer;
    if (ok) qz.correct += 1;

    const per = (state.data.quizzes && state.data.quizzes.xpPerCorrect) || 15;
    state.progress.quizAnswered = { ...(state.progress.quizAnswered || {}) };

    if (!lessonQuizPassed(item.id)) {
      persist();
      renderQuizQuestion();
      return;
    }
    if (ok && !state.progress.quizAnswered[item.id]?.correct && !qz.awardedIds.has(item.id)) {
      const prevLv = G().levelForXp(state.progress.xp).id;
      state.progress = G().awardQuizXp(state.progress, per);
      state.progress.quizAnswered[item.id] = {
        at: new Date().toISOString(),
        correct: true,
        v: quizBankVersion()
      };
      qz.awardedIds.add(item.id);
      maybeLevelUp(prevLv);
      toast(`+${per} XP no quiz`);
    } else if (ok) {
      state.progress.quizAnswered[item.id] = {
        ...(state.progress.quizAnswered[item.id] || {}),
        correct: true,
        reviewWrong: false,
        at: new Date().toISOString(),
        v: quizBankVersion()
      };
    } else if (!ok) {
      const prev = state.progress.quizAnswered[item.id] || {};
      const now = new Date().toISOString();
      state.progress.quizAnswered[item.id] = {
        ...prev,
        at: now,
        reviewWrong: true,
        reviewWrongAt: now,
        // Revisão não derruba o gate já passado.
        correct: !!(prev.correct || prev.gatePassed),
        gatePassed: !!(prev.gatePassed || prev.correct),
        v: prev.v || quizBankVersion()
      };
    }
    persist();
    renderQuizQuestion();
  }

  function finishQuiz() {
    const qz = state.quiz;
    $("#quiz-card").hidden = true;
    const res = $("#quiz-result");
    res.hidden = false;
    const total = qz.queue.length;
    const pct = total ? Math.round((qz.correct / total) * 100) : 0;
    let bonus = 0;
    const perfectBonus = (state.data.quizzes && state.data.quizzes.xpPerfectBonus) || 40;
    const today = G().todayStr();
    if (total >= 3 && qz.correct === total && state.progress.lastPerfectQuizDate !== today) {
      const prevLv = G().levelForXp(state.progress.xp).id;
      state.progress = G().awardQuizXp(state.progress, perfectBonus);
      state.progress.lastPerfectQuizDate = today;
      bonus = perfectBonus;
      maybeLevelUp(prevLv);
      persist();
    }
    res.innerHTML = `
      <h2>Rodada concluída</h2>
      <p>${qz.correct} de ${total} certas (${pct}%)${
        bonus ? ` · bônus perfeito +${bonus} XP` : ""
      }</p>
      <p class="muted">Revise na Jornada o que errou e tente de novo depois.</p>
      <div class="actions-row" style="border:0;padding-top:0.6rem">
        <button type="button" class="btn btn-amber" id="quiz-again">Nova rodada</button>
        <button type="button" class="btn" id="quiz-to-jornada">Voltar à Jornada</button>
      </div>`;
    $("#quiz-again").addEventListener("click", () => startQuiz(true));
    $("#quiz-to-jornada").addEventListener("click", () => setView("jornada"));
    renderQuizHome();
  }

  function setBoot(msg, pct, err) {
    const screen = $("#boot-screen");
    if (!screen) return;
    $("#boot-msg").textContent = msg;
    $("#boot-fill").style.width = Math.min(100, pct) + "%";
    const retry = $("#boot-retry");
    if (err) {
      retry.hidden = false;
      retry.onclick = () => location.reload();
    }
  }

  async function boot() {
    setBoot("Preparando…", 10);
    try {
      if (window.SQDrive) {
        setBoot("Checando armazenamento…", 25);
        await Promise.race([
          SQDrive.gapiLoaded(),
          new Promise((r) => setTimeout(() => r(false), 3000))
        ]);
      }
      setBoot("Carregando estudos…", 40);
      state.registry = window.SQStudies ? await SQStudies.loadRegistry() : { studies: [] };

      setBoot("Restaurando progresso…", 55);
      let progressEarly = null;
      try {
        progressEarly = window.SQDrive
          ? SQDrive.loadLocalProgress()
          : JSON.parse(localStorage.getItem("studyquest.progress") || "null");
      } catch (_) {
        progressEarly = null;
      }
      if (window.SQStudies) SQStudies.migrate(progressEarly || G().defaultProgress());
      const wantedId = (progressEarly && progressEarly.activeStudyId) || "information-systems";
      const wanted = (state.registry.studies || []).find((s) => s.id === wantedId);
      const bootStudy = studyIsOpen(wanted) ? wanted : SQStudies.findStudy("information-systems");
      state.studyId = (bootStudy && bootStudy.id) || "information-systems";

      setBoot("Carregando roadmap e aulas…", 65);
      state.data = await SQRoadmap.loadAll(bootStudy);

      setBoot("Restaurando progresso…", 80);
      let progress = null;
      if (window.SQDrive) {
        progress = SQDrive.loadLocalProgress();
        if (SQDrive.isDriveConfigured && SQDrive.isDriveConfigured() && SQDrive.isSignedIn && SQDrive.isSignedIn()) {
          try {
            progress = (await SQDrive.pullProgress()) || progress;
          } catch (_) {}
        }
      } else {
        try {
          progress = JSON.parse(localStorage.getItem("studyquest.progress") || "null");
        } catch (_) {
          progress = null;
        }
      }
      state.progress = G().rollDay(progress || G().defaultProgress());
      state.quizPrioritize = !!state.progress.quizPrioritize;
      if (window.SQStudies) {
        SQStudies.migrate(state.progress);
        if (state.progress.activeStudyId !== state.studyId) {
          SQStudies.switchStudy(state.progress, state.studyId);
        }
      }
      if (!state.progress.quizAnswered) state.progress.quizAnswered = {};
      if (!state.progress.topicQuizzes) state.progress.topicQuizzes = {};
      if (!state.progress.projects) state.progress.projects = {};
      if (!state.progress.catalog) state.progress.catalog = {};
      if (!state.progress.resourceChecks) state.progress.resourceChecks = {};
      if (!state.progress.remoteDone) state.progress.remoteDone = {};
      if (!state.progress.lessonFocusMin) state.progress.lessonFocusMin = {};
      if (state.progress.projectXp == null) state.progress.projectXp = 0;
      if (state.progress.roadmapSyncEnabled == null) state.progress.roadmapSyncEnabled = false;
      if (!Array.isArray(state.progress.pendingMarks)) state.progress.pendingMarks = [];
      // Versão do banco de quizzes: carimba progresso antigo; em bump real invalida
      {
        const v = quizBankVersion();
        const prev = state.progress.quizBankVersion;
        if (v && prev !== v) {
          if (prev == null) {
            Object.values(state.progress.quizAnswered).forEach((r) => {
              if (r && r.correct && r.v == null) r.v = v;
            });
            Object.values(state.progress.topicQuizzes).forEach((r) => {
              if (r && r.passed && r.v == null) r.v = v;
            });
          } else {
            Object.keys(state.progress.quizAnswered).forEach((id) => {
              const r = state.progress.quizAnswered[id];
              if (r && r.v != null && r.v !== v) {
                state.progress.quizAnswered[id] = {
                  ...r,
                  correct: false,
                  gatePassed: false
                };
              }
            });
            Object.keys(state.progress.topicQuizzes).forEach((id) => {
              const r = state.progress.topicQuizzes[id];
              if (r && r.v != null && r.v !== v) {
                state.progress.topicQuizzes[id] = { ...r, passed: false };
              }
            });
            toast("Quizzes atualizados — refaça os que pedirem de novo");
          }
          state.progress.quizBankVersion = v;
        }
      }
      // Repara downgrade acidental: learning/todo com quiz da aula já certo → done (sem re-XP)
      {
        const r = repairProgress({ quiet: true, openQuiz: false });
        if (r.fixed) {
          toast(`Progresso reparado: ${r.fixed} aula(s) restaurada(s) como concluída`);
        }
      }
      state.lastLevelId = G().levelForXp(state.progress.xp).id;

      if (syncEnabled()) {
        setBoot("Sincronizando roadmap.sh…", 90);
        await pullRoadmapMerge(true);
      }

      const secs = journeySections();
      state.activeSectionId = secs[currentSectionIndex()]?.id || secs[0]?.id;
      const topicKey = currentTopicKey();
      if (topicKey) state.openPhases.add(topicKey);

      setBoot("Pronto", 100);
      $("#boot-screen").hidden = true;
      $("#app-root").hidden = false;

      if (window.SQCatalogUI) {
        SQCatalogUI.mount({
          $,
          state,
          escapeHtml,
          toast,
          persist,
          trilha0Complete,
          catalogRows,
          refreshTrackLock,
          syncEnabled,
          cache: CATALOG_EMPTY_CACHE,
          registry: state.registry
        });
      }
      if (window.SQQuizUI) {
        SQQuizUI.mount({
          $,
          state,
          fmt,
          leaves,
          isDone,
          lessonQuizPassed
        });
      }

      renderAll();
      // Retoma a aula em que a pessoa estava. Quiz pendente só abre se for dessa aula.
      const first = resumeLesson();
      if (first) {
        selectLesson(first.id);
        if (isCleared(first.id) && !lessonQuizPassed(first.id)) {
          setTimeout(() => openGateQuiz("lesson", first.id), 450);
        }
      }
      refreshSyncStatusUi();

      document.querySelectorAll(".nav-btn").forEach((b) => {
        b.addEventListener("click", () => setView(b.dataset.view));
      });
      const studyChip = $("#study-chip");
      if (studyChip) studyChip.addEventListener("click", () => setView("estudos"));
      const studySwitch = $("#study-switch");
      if (studySwitch) {
        studySwitch.addEventListener("change", () => openStudy(studySwitch.value));
      }
      const ingestForm = $("#study-ingest-form");
      if (ingestForm) {
        ingestForm.addEventListener("submit", async (e) => {
          e.preventDefault();
          const url = ($("#study-url") && $("#study-url").value) || "";
          const title = ($("#study-title") && $("#study-title").value) || "";
          const statusEl = $("#study-ingest-status");
          const btn = $("#study-ingest-btn");
          if (btn) btn.disabled = true;
          if (statusEl) statusEl.textContent = "Montando… isso pode levar alguns minutos.";
          try {
            const res = await fetch("/api/studies/ingest", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ url, title })
            });
            const data = await res.json();
            if (!data.ok) throw new Error(data.message || "Não começou");
            await pollStudyStatus(data.id);
          } catch (err) {
            if (statusEl) statusEl.textContent = err.message || "Falha";
            toast(err.message || "Falha ao montar");
          } finally {
            if (btn) btn.disabled = false;
          }
        });
      }
      document.querySelectorAll(".track-btn").forEach((b) => {
        b.addEventListener("click", () => setTrack(b.dataset.track));
      });
      refreshTrackLock();
      setTrack("trilha0");
      const secSel = $("#section-select");
      if (secSel) {
        secSel.addEventListener("change", () => {
          state.activeSectionId = secSel.value;
          state.openPhases.clear();
          renderPhases();
          const firstIn = leaves().find(
            (l) => l.sectionId === state.activeSectionId && l.unlocked && !isDone(l.id)
          ) || leaves().find((l) => l.sectionId === state.activeSectionId && l.unlocked);
          if (firstIn) selectLesson(firstIn.id);
        });
      }
      $("#timer-stop").addEventListener("click", stopTimer);
      const navFoco = $("#nav-foco");
      if (navFoco) navFoco.addEventListener("click", startTimer);
      restoreTimerState();
      syncTimerUi();
      window.addEventListener("beforeunload", () => {
        if (state.timerOn) saveTimerState();
      });
      // Mantém "Meta, ritmo…" fechado por padrão (menos scroll no rail)
      const more = document.querySelector(".more-stats");
      if (more) more.open = false;
      $("#afford-toggle").addEventListener("click", () => {
        state.progress.studyBeforeSpend = !state.progress.studyBeforeSpend;
        persist();
        renderLoja();
        toast(
          state.progress.studyBeforeSpend
            ? "Estudar antes de gastar: ligado"
            : "Estudar antes de gastar: desligado"
        );
      });
      $("#pace-range").addEventListener("input", (e) => {
        const v = +e.target.value;
        state.progress.paceMinPerDay = v;
        $("#pace-label").textContent = v >= 60 ? v / 60 + "h" : v + "m";
        $("#pace-line").innerHTML = `No ritmo atual, fim em <strong>${G().etaDate(
          state.progress,
          remainingMinutes()
        )}</strong>`;
      });
      $("#pace-range").addEventListener("change", () => {
        persist();
        toast("Ritmo atualizado");
      });
      $("#levelup-ok").addEventListener("click", () => {
        $("#levelup").hidden = true;
      });
      $("#quiz-start").addEventListener("click", () => startQuiz(false));
      $("#quiz-reset").addEventListener("click", () => startQuiz(true));
      const quizPrioritize = $("#quiz-prioritize");
      if (quizPrioritize) {
        quizPrioritize.addEventListener("change", () => {
          state.quizPrioritize = !!quizPrioritize.checked;
          state.progress.quizPrioritize = state.quizPrioritize;
          persist();
          renderQuizHome();
        });
      }

      const syncToggle = $("#sync-toggle");
      if (syncToggle) {
        syncToggle.addEventListener("click", () => {
          state.progress.roadmapSyncEnabled = !state.progress.roadmapSyncEnabled;
          persist();
          refreshSyncStatusUi();
          toast(
            state.progress.roadmapSyncEnabled
              ? "Sync roadmap.sh: ligado"
              : "Sync roadmap.sh: desligado"
          );
          if (state.progress.roadmapSyncEnabled) pullRoadmapMerge(false);
        });
      }
      const syncSave = $("#sync-save");
      if (syncSave) {
        syncSave.addEventListener("click", async () => {
          const input = $("#sync-token");
          const token = (input && input.value) || "";
          if (!token.trim()) {
            toast("Cole o cookie __roadmapsh_jt__");
            return;
          }
          try {
            const { data } = await SQRoadmapSync.saveToken(token.trim());
            if (input) input.value = "";
            if (data && data.connected) {
              state.progress.roadmapSyncEnabled = true;
              persist();
              toast("Conectado ao roadmap.sh");
              await pullRoadmapMerge(false);
            } else {
              toast((data && data.message) || "Falha ao salvar token");
            }
            refreshSyncStatusUi();
          } catch (_) {
            toast("serve.py precisa estar rodando");
          }
        });
      }
      const syncPull = $("#sync-pull");
      if (syncPull) {
        syncPull.addEventListener("click", () => pullRoadmapMerge(false));
      }
      const syncDoctor = $("#sync-doctor");
      if (syncDoctor) {
        syncDoctor.addEventListener("click", async () => {
          const out = $("#sync-doctor-out");
          if (out) {
            out.hidden = false;
            out.textContent = "Diagnosticando…";
          }
          try {
            ensureSyncQueues();
            const { data } = await SQRoadmapSync.doctor();
            const lines = (data && data.checks) || [];
            const local = [
              {
                ok: !!state.progress.roadmapSyncEnabled,
                label: "Sync local ligado"
              },
              {
                ok: state.progress.lastSyncOk !== false || !state.progress.lastSyncAt,
                label: `Último sync: ${formatSyncWhen(state.progress.lastSyncAt)}${
                  state.progress.lastSyncOk === false ? " (falhou)" : ""
                }`
              },
              {
                ok: state.progress.pendingMarks.length === 0,
                label: `Fila de retry: ${state.progress.pendingMarks.length} pendente(s)`
              }
            ];
            const text = [...lines, ...local]
              .map((c) => `${c.ok ? "OK" : "FAIL"} · ${c.label}`)
              .join("\n");
            if (out) out.textContent = text || JSON.stringify(data, null, 2);
            if (state.progress.pendingMarks.length) {
              await flushPendingMarks(false);
            }
            toast(data && data.status && data.status.connected ? "Sync: conectado" : "Sync: veja o diagnóstico");
            refreshSyncMetaUi();
          } catch (_) {
            if (out) out.textContent = "FAIL · serve.py offline ou /api/roadmap/doctor indisponível";
            toast("Diagnosticar: servidor offline");
          }
        });
      }
      document.addEventListener("visibilitychange", () => {
        if (document.visibilityState === "visible") maybeSyncOnFocus();
      });
      window.addEventListener("focus", maybeSyncOnFocus);
      const syncDisc = $("#sync-disconnect");
      if (syncDisc) {
        syncDisc.addEventListener("click", async () => {
          try {
            await SQRoadmapSync.clearToken();
          } catch (_) {}
          state.progress.roadmapSyncEnabled = false;
          persist();
          refreshSyncStatusUi();
          toast("Desconectado do roadmap.sh");
        });
      }

      const repairBtn = $("#progress-repair");
      if (repairBtn) {
        repairBtn.addEventListener("click", () => {
          const r = repairProgress({ quiet: false, openQuiz: true });
          if (r.fixed) renderAll();
        });
      }
      const driveStatus = $("#drive-status");
      const driveConnect = $("#drive-connect");
      const driveSave = $("#drive-save");
      function refreshDriveUi() {
        if (!driveStatus) return;
        if (!window.SQDrive || !SQDrive.isDriveConfigured()) {
          driveStatus.textContent = "Drive opcional · cole o Client ID e salve";
          if (driveConnect) driveConnect.disabled = true;
          return;
        }
        if (driveConnect) driveConnect.disabled = false;
        driveStatus.textContent = SQDrive.isSignedIn()
          ? "Drive conectado · progresso sincroniza sozinho"
          : "Drive configurado · conecte para salvar na nuvem";
      }
      refreshDriveUi();
      if (driveSave) {
        driveSave.addEventListener("click", async () => {
          const input = $("#drive-client-id");
          const clientId = ((input && input.value) || "").trim();
          if (!clientId) {
            toast("Cole o Client ID do Google");
            return;
          }
          try {
            const res = await fetch("/api/drive/config", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ clientId })
            });
            const data = await res.json();
            if (!data.ok) throw new Error(data.message || "não salvou");
            window.STUDY_QUEST_CONFIG = window.STUDY_QUEST_CONFIG || {};
            window.STUDY_QUEST_CONFIG.GOOGLE_CLIENT_ID = clientId;
            if (input) input.value = "";
            if (window.SQDrive && SQDrive.gapiLoaded) await SQDrive.gapiLoaded();
            refreshDriveUi();
            toast("Client ID salvo · agora conecte o Drive");
          } catch (err) {
            toast("Drive: " + ((err && err.message) || "falhou"));
          }
        });
      }
      if (driveConnect) {
        driveConnect.addEventListener("click", async () => {
          if (!window.SQDrive || !SQDrive.isDriveConfigured()) {
            toast("Configure GOOGLE_CLIENT_ID em config.js");
            return;
          }
          try {
            await SQDrive.gapiLoaded();
            await SQDrive.requestToken("consent");
            await SQDrive.connectDrive();
            const remote = await SQDrive.pullProgress();
            if (remote) {
              state.progress = G().rollDay(remote);
              persist();
              renderAll();
            }
            refreshDriveUi();
            toast("Drive conectado");
          } catch (err) {
            toast("Drive: " + ((err && err.message) || "falhou"));
          }
        });
      }
      const expBtn = $("#progress-export");
      if (expBtn && window.SQProgressIO) {
        expBtn.addEventListener("click", () => {
          SQProgressIO.exportProgress(state.progress);
          toast("Progresso exportado");
        });
      }
      const impFile = $("#progress-import-file");
      if (impFile && window.SQProgressIO) {
        impFile.addEventListener("change", async () => {
          const file = impFile.files && impFile.files[0];
          if (!file) return;
          try {
            const text = await file.text();
            const parsed = SQProgressIO.parseImport(text);
            const next = parsed.progress || parsed;
            if (
              !confirm(
                "Importar substitui o progresso local atual (aulas, quizzes, XP). Continuar?"
              )
            ) {
              impFile.value = "";
              return;
            }
            state.progress = G().rollDay(next);
            if (window.SQStudies) SQStudies.migrate(state.progress);
            if (parsed.sessions && window.SQDrive && SQDrive.saveLocalSessions) {
              SQDrive.saveLocalSessions(parsed.sessions);
            }
            SQProgressIO.saveLocal(state.progress);
            persist();
            toast("Progresso importado");
            location.reload();
            return;
          } catch (err) {
            toast("Import falhou: " + (err.message || err));
          }
          impFile.value = "";
        });
      }

      document.addEventListener("keydown", (e) => {
        if (e.ctrlKey || e.metaKey || e.altKey) return;
        if (e.target.matches("input, textarea, select")) return;
        if (e.key === "Escape") {
          const modal = $("#levelup");
          if (modal && !modal.hidden) modal.hidden = true;
        }
        if ((e.key === "d" || e.key === "D") && state.view === "jornada" && state.track === "trilha0" && state.selectedId) {
          if (!isDone(state.selectedId)) applyStatus(state.selectedId, "done");
        }
        if (e.key === "e" || e.key === "E") setView("estudos");
        if (e.key === "j" || e.key === "J") setView("jornada");
        if (e.key === "p" || e.key === "P") setView("desafio");
        if (e.key === "q" || e.key === "Q") setView("quiz");
        if (e.key === "l" || e.key === "L") setView("loja");
        if (e.key === "g" || e.key === "G") setView("grade");
      });

      window.addEventListener("storage", (e) => {
        if (e.key !== "studyquest.progress" || !e.newValue) return;
        try {
          state.progress = G().rollDay(JSON.parse(e.newValue));
          if (window.SQStudies) SQStudies.migrate(state.progress);
          renderAll();
          toast("Progresso atualizado pela outra aba");
        } catch (_) {}
      });
    } catch (e) {
      console.error(e);
      setBoot("Erro: " + (e.message || e), 100, true);
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    boot();
  });
})();
