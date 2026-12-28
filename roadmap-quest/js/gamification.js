/**
 * Study Quest — gamificação estilo Jornada Full Cycle
 * 1 XP = 1 minuto de estudo/aula. Gastar XP não rebaixa o nível.
 */
(function (global) {
  const LEVELS = [
    { id: "estagiario", name: "Estagiário", xp: 0 },
    { id: "junior", name: "Júnior", xp: 1200 },
    { id: "pleno", name: "Pleno", xp: 3500 },
    { id: "senior", name: "Sênior", xp: 7000 },
    { id: "especialista", name: "Especialista", xp: 12000 },
    { id: "staff", name: "Staff", xp: 20000 },
    { id: "principal", name: "Principal", xp: 32000 },
    { id: "analista-si", name: "Analista SI", xp: 48000 }
  ];

  /** Loja no formato do vídeo */
  const SHOP = {
    studyBeforeSpendMin: 30,
    bigGoals: [
      {
        id: "upgrade-setup",
        name: "Upgrade do setup: monitor, cadeira ou teclado",
        cost: 12000
      }
    ],
    today: [
      { id: "anime-ep", name: "Um episódio de anime", cost: 60, needStudyMin: 60 },
      { id: "game-1h", name: "1h de videogame", cost: 120, needStudyMin: 120 }
    ],
    week: [
      {
        id: "sleep-in",
        name: "Dormir até tarde no fim de semana",
        cost: 240,
        weekendOnly: true
      },
      { id: "delivery", name: "Pedir delivery", cost: 480 },
      { id: "cinema", name: "Filme no cinema", cost: 600 },
      { id: "shield", name: "Escudo de streak (congela 1 dia)", cost: 180 }
    ],
    stockCaps: { restDays: 2, shields: 2 }
  };

  const PACE_MIN_PER_DAY = 120; // 2h/dia
  const WEEKLY_GOAL_XP = 600; // ~10h/semana

  /** YYYY-MM-DD no fuso local (não UTC — evita virar o dia às 21h no Brasil). */
  function localDateStr(d = new Date()) {
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return `${y}-${m}-${day}`;
  }

  /** Heatmap estilo GitHub: semanas × 7 dias (seg→dom) */
  function heatmapGrid(progress, weeks = 17) {
    const activity = progress.activity || {};
    const today = new Date();
    today.setHours(12, 0, 0, 0);
    const dow = (today.getDay() + 6) % 7; // mon=0
    const cells = weeks * 7;
    const start = new Date(today);
    start.setDate(start.getDate() - (cells - 1 - (6 - dow)));
    const out = [];
    for (let i = 0; i < cells; i++) {
      const d = new Date(start);
      d.setDate(start.getDate() + i);
      d.setHours(12, 0, 0, 0);
      const key = localDateStr(d);
      const future = d > today;
      out.push({
        date: key,
        minutes: future ? 0 : activity[key] || 0,
        future,
        dow: (d.getDay() + 6) % 7
      });
    }
    return out;
  }

  function streakAtRisk(progress) {
    const t = todayStr();
    if ((progress.todayMinutes || 0) > 0) return false;
    if (!progress.lastStudyDate) return (progress.streak || 0) > 0;
    if (progress.lastStudyDate === t) return false;
    const prev = new Date(progress.lastStudyDate + "T12:00:00");
    const now = new Date(t + "T12:00:00");
    const diff = Math.round((now - prev) / 86400000);
    return diff === 1 && (progress.streak || 0) > 0;
  }

  function useRestDay(progress) {
    progress = rollDay({ ...progress, stock: { ...(progress.stock || {}) } });
    if ((progress.stock.restDays || 0) < 1) {
      return { progress, ok: false, reason: "Sem dias de descanso" };
    }
    progress.stock.restDays -= 1;
    progress.lastStudyDate = todayStr();
    return { progress, ok: true };
  }

  function useShield(progress) {
    progress = rollDay({ ...progress, stock: { ...(progress.stock || {}) } });
    if ((progress.stock.shields || 0) < 1) {
      return { progress, ok: false, reason: "Sem escudos" };
    }
    progress.stock.shields -= 1;
    // Congela o dia: mantém o streak sem exigir estudo
    progress.lastStudyDate = todayStr();
    return { progress, ok: true };
  }

  function todayStr() {
    return localDateStr(new Date());
  }

  function weekStartStr(d = new Date()) {
    const x = new Date(d);
    x.setHours(12, 0, 0, 0);
    const diff = (x.getDay() + 6) % 7;
    x.setDate(x.getDate() - diff);
    return localDateStr(x);
  }

  function parseMinutes(text) {
    if (!text) return 0;
    const t = String(text).trim();
    let m = t.match(/~?\s*(\d+)\s*m(?:in)?/i);
    if (m) return +m[1];
    m = t.match(/(\d+)\s*h/i);
    if (m) return +m[1] * 60;
    m = t.match(/^(\d+):(\d{2})$/);
    if (m) {
      const a = +m[1];
      const b = +m[2];
      // 5:58 → minutos:segundos
      if (a < 60) return Math.max(1, a + (b >= 30 ? 1 : 0));
      return a * 60 + b;
    }
    return 0;
  }

  function lessonMinutes(content) {
    if (!content) return 15;
    if (content.estimatedMinutes) return content.estimatedMinutes;
    const vids = content.videos || [];
    let sum = 0;
    for (const v of vids) sum += parseMinutes(v.duration);
    // reading buffer
    const read = Math.max(5, Math.round(sum * 0.25));
    return Math.max(12, sum + read);
  }

  function defaultProgress() {
    return {
      xp: 0,
      spentXp: 0,
      lessonXp: 0,
      quizXp: 0,
      projectXp: 0,
      level: LEVELS[0].id,
      nodes: {},
      projects: {},
      rewardsBought: [],
      stock: { restDays: 0, shields: 0 },
      activity: {}, // date -> minutes
      streak: 0,
      bestStreak: 0,
      lastStudyDate: null,
      todayMinutes: 0,
      todayDate: todayStr(),
      weekMinutes: 0,
      weekStart: weekStartStr(),
      studyBeforeSpend: true,
      paceMinPerDay: PACE_MIN_PER_DAY,
      roadmapSyncEnabled: false,
      pendingMarks: [],
      lastSyncAt: null,
      lastSyncOk: null,
      quizAnswered: {},
      topicQuizzes: {},
      catalog: {},
      quizBankVersion: null,
      remoteDone: {},
      lessonFocusMin: {},
      lastPerfectQuizDate: null,
      updatedAt: null
    };
  }

  function awardProjectXp(progress, amount) {
    progress = rollDay({ ...progress });
    const a = Math.max(0, amount | 0);
    progress.xp = (progress.xp || 0) + a;
    progress.projectXp = (progress.projectXp || 0) + a;
    progress.level = levelForXp(progress.xp).id;
    return progress;
  }

  function rollDay(progress) {
    const p = { ...progress };
    const t = todayStr();
    if (p.todayDate !== t) {
      p.todayMinutes = 0;
      p.todayDate = t;
    }
    if (p.lastStudyDate && p.lastStudyDate !== t) {
      const prev = new Date(p.lastStudyDate + "T12:00:00");
      const now = new Date(t + "T12:00:00");
      const diff = Math.round((now - prev) / 86400000);
      if (diff > 1) p.streak = 0;
    }
    const ws = weekStartStr();
    if (p.weekStart !== ws) {
      p.weekMinutes = 0;
      p.weekStart = ws;
    }
    if (!p.activity) p.activity = {};
    if (!p.stock) p.stock = { restDays: 0, shields: 0 };
    if (p.studyBeforeSpend == null) p.studyBeforeSpend = true;
    if (!p.paceMinPerDay) p.paceMinPerDay = PACE_MIN_PER_DAY;
    return p;
  }

  function levelForXp(xp) {
    let cur = LEVELS[0];
    for (const lv of LEVELS) if (xp >= lv.xp) cur = lv;
    return cur;
  }

  function nextLevel(xp) {
    const cur = levelForXp(xp);
    const idx = LEVELS.findIndex((l) => l.id === cur.id);
    return LEVELS[idx + 1] || null;
  }

  function availableXp(progress) {
    return Math.max(0, (progress.xp || 0) - (progress.spentXp || 0));
  }

  function touchStreak(progress) {
    const t = todayStr();
    if (progress.lastStudyDate === t) return progress;
    if (!progress.lastStudyDate) progress.streak = 1;
    else {
      const prev = new Date(progress.lastStudyDate + "T12:00:00");
      const now = new Date(t + "T12:00:00");
      const diff = Math.round((now - prev) / 86400000);
      progress.streak = diff === 1 ? (progress.streak || 0) + 1 : 1;
    }
    progress.bestStreak = Math.max(progress.bestStreak || 0, progress.streak || 0);
    progress.lastStudyDate = t;
    return progress;
  }

  function addActivity(progress, minutes) {
    const t = todayStr();
    progress.activity = { ...(progress.activity || {}) };
    progress.activity[t] = (progress.activity[t] || 0) + minutes;
  }

  /** Só "done" conta para progresso/XP. Skip não libera trilha nem bônus. */
  function isLeafDone(progress, leafId) {
    return (progress.nodes || {})[leafId] === "done";
  }

  function topicAllChildrenDone(progress, topic) {
    const kids = topic.children || [];
    if (!kids.length) return isLeafDone(progress, topic.id);
    return kids.every((c) => isLeafDone(progress, c.id));
  }

  function sectionAllDone(progress, section) {
    return (section.topics || []).every((t) => topicAllChildrenDone(progress, t));
  }

  function findParents(tree, nodeId) {
    for (const sec of tree.sections || []) {
      for (const topic of sec.topics || []) {
        if (topic.id === nodeId) return { section: sec, topic: null, leaf: null };
        for (const child of topic.children || []) {
          if (child.id === nodeId) return { section: sec, topic, leaf: child };
        }
      }
    }
    return null;
  }

  function countDoneLeaves(tree, progress) {
    let done = 0;
    let total = 0;
    for (const sec of tree.sections || []) {
      for (const topic of sec.topics || []) {
        for (const child of topic.children || []) {
          total += 1;
          if (isLeafDone(progress, child.id)) done += 1;
        }
      }
    }
    return { done, total };
  }

  function estimateTotalMinutes(tree, contentMap) {
    let total = 0;
    for (const sec of tree.sections || []) {
      for (const topic of sec.topics || []) {
        for (const child of topic.children || []) {
          const c = contentMap && contentMap[child.id];
          total += lessonMinutes(c);
        }
      }
    }
    return total || 1;
  }

  function etaDate(progress, remainingMin) {
    const pace = progress.paceMinPerDay || PACE_MIN_PER_DAY;
    const days = Math.ceil(remainingMin / pace);
    const d = new Date();
    d.setDate(d.getDate() + days);
    return d.toLocaleDateString("pt-BR", { month: "short", year: "numeric" });
  }

  /**
   * @param contentMap optional { nodeId: lessonContent } for XP=minutes
   */
  function setNodeStatus(progress, tree, nodeId, status, contentMap) {
    progress = rollDay({ ...progress, nodes: { ...progress.nodes } });
    const prev = progress.nodes[nodeId];
    const messages = [];
    let awarded = 0;

    // Não rebaixa "done" para learning/todo (evita desfazer conclusão por engano)
    if (prev === "done" && (status === "learning" || status === "todo")) {
      return { progress, awarded: 0, messages: ["Aula já concluída"] };
    }

    progress.nodes[nodeId] = status;

    if (status === "done" && prev !== "done") {
      const parents = findParents(tree, nodeId);
      const content = contentMap && contentMap[nodeId];
      const mins = lessonMinutes(content);
      const credited = Math.max(0, Math.round(((progress.lessonFocusMin || {})[nodeId] || 0)));
      const awardMins = Math.max(0, mins - credited);
      awarded += awardMins;
      if (awardMins) messages.push(`+${awardMins} XP (${awardMins} min de aula)`);
      else messages.push("Aula concluída · minutos do Foco já contaram");
      progress.lessonXp = (progress.lessonXp || 0) + awardMins;
      progress.todayMinutes = (progress.todayMinutes || 0) + awardMins;
      progress.weekMinutes = (progress.weekMinutes || 0) + awardMins;
      if (awardMins) addActivity(progress, awardMins);

      if (parents && parents.leaf && parents.topic) {
        const wasTopicDone = (parents.topic.children || []).every((c) => {
          if (c.id === nodeId) return prev === "done";
          return isLeafDone(progress, c.id);
        });
        if (!wasTopicDone && topicAllChildrenDone(progress, parents.topic)) {
          const bonus = 30;
          awarded += bonus;
          messages.push(`+${bonus} XP (tema completo)`);
        }
        const wasSec = sectionAllDone(
          { ...progress, nodes: { ...progress.nodes, [nodeId]: prev || "todo" } },
          parents.section
        );
        if (!wasSec && sectionAllDone(progress, parents.section)) {
          const bonus = 100;
          awarded += bonus;
          messages.push(`+${bonus} XP (fase completa!)`);
        }
      }
      progress = touchStreak(progress);
    }

    // Skip: marca o nó, sem XP de aula/tema/seção
    if (status === "learning") progress = touchStreak(progress);

    progress.xp = (progress.xp || 0) + awarded;
    progress.level = levelForXp(progress.xp).id;
    return { progress, awarded, messages, level: levelForXp(progress.xp) };
  }

  function addSessionMinutes(progress, minutes) {
    progress = rollDay({ ...progress });
    const m = Math.max(0, Math.round(minutes));
    if (m <= 0) return progress;
    progress.todayMinutes = (progress.todayMinutes || 0) + m;
    progress.weekMinutes = (progress.weekMinutes || 0) + m;
    progress.xp = (progress.xp || 0) + m;
    progress.lessonXp = (progress.lessonXp || 0) + m;
    addActivity(progress, m);
    progress = touchStreak(progress);
    progress.level = levelForXp(progress.xp).id;
    return progress;
  }

  /** XP de quiz: conta no nível/saldo, não como minutos de aula do dia */
  function awardQuizXp(progress, amount) {
    progress = rollDay({ ...progress });
    const a = Math.max(0, Math.round(amount));
    if (a <= 0) return progress;
    progress.xp = (progress.xp || 0) + a;
    progress.quizXp = (progress.quizXp || 0) + a;
    progress.level = levelForXp(progress.xp).id;
    return progress;
  }

  function canBuy(progress, reward) {
    progress = rollDay(progress);
    if (availableXp(progress) < reward.cost) {
      return { ok: false, reason: `Faltam ${reward.cost - availableXp(progress)} XP` };
    }
    if (progress.studyBeforeSpend && (progress.todayMinutes || 0) < (SHOP.studyBeforeSpendMin || 30)) {
      return { ok: false, reason: `Estude ${SHOP.studyBeforeSpendMin} min hoje` };
    }
    if (reward.weekendOnly) {
      const day = new Date().getDay();
      if (day !== 0 && day !== 6) {
        return { ok: false, reason: "Só sábado e domingo" };
      }
    }
    if (reward.needStudyMin && (progress.todayMinutes || 0) < reward.needStudyMin) {
      return { ok: false, reason: `Estude ${reward.needStudyMin} min hoje (aula)` };
    }
    return { ok: true };
  }

  function buyReward(progress, reward) {
    const check = canBuy(progress, reward);
    if (!check.ok) return { progress, ok: false, reason: check.reason };
    progress = { ...progress, stock: { ...(progress.stock || {}) } };
    progress.spentXp = (progress.spentXp || 0) + reward.cost;
    progress.rewardsBought = [
      ...(progress.rewardsBought || []),
      { id: reward.id, name: reward.name, cost: reward.cost, at: new Date().toISOString() }
    ];
    if (reward.id === "sleep-in" || reward.id === "dia-descanso") {
      progress.stock.restDays = Math.min(
        SHOP.stockCaps.restDays,
        (progress.stock.restDays || 0) + 1
      );
    }
    if (reward.id === "shield") {
      progress.stock.shields = Math.min(
        SHOP.stockCaps.shields,
        (progress.stock.shields || 0) + 1
      );
    }
    return { progress, ok: true };
  }

  function sectionUnlocked(tree, sectionIndex, progress) {
    const sec = tree.sections[sectionIndex];
    if (!sec) return false;
    if (sec.unlockedByDefault || sectionIndex === 0) return true;
    return sectionAllDone(progress, tree.sections[sectionIndex - 1]);
  }

  function heatmapDays(progress, days = 119) {
    const out = [];
    const now = new Date();
    now.setHours(12, 0, 0, 0);
    for (let i = days - 1; i >= 0; i--) {
      const d = new Date(now);
      d.setDate(d.getDate() - i);
      const key = localDateStr(d);
      out.push({ date: key, minutes: (progress.activity && progress.activity[key]) || 0 });
    }
    return out;
  }

  global.SQGamification = {
    LEVELS,
    SHOP,
    PACE_MIN_PER_DAY,
    WEEKLY_GOAL_XP,
    defaultProgress,
    rollDay,
    levelForXp,
    nextLevel,
    availableXp,
    setNodeStatus,
    addSessionMinutes,
    awardQuizXp,
    canBuy,
    buyReward,
    sectionUnlocked,
    sectionAllDone,
    awardProjectXp,
    topicAllChildrenDone,
    todayStr,
    weekStartStr,
    localDateStr,
    lessonMinutes,
    parseMinutes,
    countDoneLeaves,
    estimateTotalMinutes,
    etaDate,
    heatmapDays,
    heatmapGrid,
    streakAtRisk,
    useShield,
    useRestDay,
    isLeafDone
  };
})(window);
