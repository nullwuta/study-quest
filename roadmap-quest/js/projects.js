/**
 * Desafios de validação — enunciado I/O + gabarito oculto + correção estruturada.
 */
(function (global) {
  function stripAccents(s) {
    return String(s || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
  }

  function normToken(s) {
    return stripAccents(s)
      .toLowerCase()
      .replace(/[^a-z0-9_\s\-]/g, " ")
      .replace(/\s+/g, " ")
      .trim();
  }

  function parseTokens(raw, split) {
    const sep = split || ",";
    const text = String(raw || "");
    const parts =
      sep === ">"
        ? text.split(/>/).map((x) => x.trim())
        : text.split(/[,;\n]+/).map((x) => x.trim());
    return parts.map(normToken).filter(Boolean);
  }

  function parsePairs(raw) {
    const lines = String(raw || "")
      .split(/\n+/)
      .map((l) => l.trim())
      .filter(Boolean);
    const out = [];
    for (const line of lines) {
      const m = line.split(/[=:]/);
      if (m.length < 2) continue;
      out.push({ key: normToken(m[0]), val: normToken(m.slice(1).join("=")) });
    }
    return out;
  }

  function groupHit(userTokens, aliases) {
    const blob = " " + userTokens.join(" ") + " ";
    return aliases.some((a) => {
      const n = normToken(a);
      if (!n) return false;
      return blob.includes(" " + n + " ") || userTokens.some((t) => t.includes(n) || n.includes(t));
    });
  }

  function scoreTokens(userRaw, rule, field) {
    const userTokens = parseTokens(userRaw, field && field.split);
    if (!userTokens.length) return { ok: false, detail: "vazio" };
    const groups = rule.anyOf || [];
    let hits = 0;
    groups.forEach((aliases) => {
      if (groupHit(userTokens, aliases)) hits += 1;
    });
    const need = rule.minGroups != null ? rule.minGroups : 1;
    return {
      ok: hits >= need,
      detail: hits >= need ? "ok" : `faltou cobertura (${hits}/${need})`
    };
  }

  function scoreEquals(userRaw, rule) {
    const v = normToken(userRaw);
    const exp = normToken(rule.equals);
    return { ok: v === exp, detail: v === exp ? "ok" : "opção incorreta" };
  }

  function scorePairs(userRaw, rule) {
    const pairs = parsePairs(userRaw);
    if (!pairs.length) return { ok: false, detail: "vazio" };
    const groups = rule.pairGroups || [];
    let hits = 0;
    groups.forEach((g) => {
      const ok = pairs.some(
        (p) =>
          groupHit([p.key], g.keyAny || []) && groupHit([p.val], g.valAny || [])
      );
      if (ok) hits += 1;
    });
    const need = rule.minPairs != null ? rule.minPairs : 1;
    return {
      ok: hits >= need,
      detail: hits >= need ? "ok" : `pares insuficientes (${hits}/${need})`
    };
  }

  function validateField(field, userValue, answerRule) {
    if (!answerRule) return { ok: true, detail: "—" };
    if (answerRule.equals != null) return scoreEquals(userValue, answerRule);
    if (answerRule.pairGroups) return scorePairs(userValue, answerRule);
    if (answerRule.anyOf) return scoreTokens(userValue, answerRule, field);
    return { ok: false, detail: "regra inválida" };
  }

  function validateProject(project, submission, pack) {
    const fields = project.fields || [];
    const answer = project.answer || {};
    const results = {};
    let passed = 0;
    fields.forEach((f) => {
      const r = validateField(f, submission[f.id], answer[f.id]);
      results[f.id] = r;
      if (r.ok) passed += 1;
    });
    const total = fields.length;
    // O desafio só passa com todos os campos certos.
    const choices = fields.filter((f) => f.type === "choice");
    const choicesOk = choices.every((f) => results[f.id] && results[f.id].ok);
    const ratio =
      project.passRatio != null
        ? project.passRatio
        : pack && pack.passRatio != null
          ? pack.passRatio
          : 1;
    const ratioOk = total > 0 && passed / total >= ratio;
    const ok = ratioOk && choicesOk;
    const failed = fields
      .filter((f) => !(results[f.id] && results[f.id].ok))
      .map((f) => ({
        id: f.id,
        label: f.label || f.id,
        detail: (results[f.id] && results[f.id].detail) || "revisar"
      }));
    const autoHints = failed.map(
      (f) => `Reveja “${f.label}” (${f.detail}).`
    );
    const hints = ok
      ? []
      : [...autoHints, ...(project.hintsOnFail || [])].slice(0, 6);
    return {
      ok,
      passed,
      total,
      ratio,
      results,
      failed,
      hints
    };
  }

  function listProjects(pack) {
    return (pack && pack.projects) || [];
  }

  function projectForSection(pack, sectionId) {
    return listProjects(pack).find((p) => p.afterSectionId === sectionId) || null;
  }

  function projectsForSection(pack, sectionId) {
    return listProjects(pack).filter((p) => p.afterSectionId === sectionId);
  }

  function isProjectPassed(progress, projectId) {
    const rec = progress && progress.projects && progress.projects[projectId];
    return !!(rec && rec.passed);
  }

  function sectionProjectDone(progress, pack, sectionId) {
    const list = projectsForSection(pack, sectionId);
    if (!list.length) return true;
    return list.every((p) => isProjectPassed(progress, p.id));
  }

  global.SQProjects = {
    validateProject,
    listProjects,
    projectForSection,
    projectsForSection,
    isProjectPassed,
    sectionProjectDone,
    normToken,
    parseTokens
  };
})(window);
