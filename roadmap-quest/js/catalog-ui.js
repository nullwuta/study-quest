/**
 * UI do Catálogo roadmap.sh (lista, árvore, tópico, quiz).
 * Ao abrir um mapa oficial: confere a árvore ao vivo com o pack local.
 * Aula nova ou mapa desatualizado pede para colar a URL no chat.
 * app.js chama SQCatalogUI.mount(ctx) uma vez.
 */
(function (global) {
  let ctx = null;

  function c() {
    if (!ctx) throw new Error("SQCatalogUI: mount() primeiro");
    return ctx;
  }

  function mount(api) {
    ctx = api;
  }

  let suggestPack = null;

  async function loadSuggestPack() {
    if (suggestPack) return suggestPack;
    try {
      const res = await fetch("data/catalog-suggest.json", { cache: "no-store" });
      suggestPack = res.ok ? await res.json() : { rules: [] };
    } catch (_) {
      suggestPack = { rules: [] };
    }
    return suggestPack;
  }

  function knownStudyIds() {
    const registry = (c().state && c().state.registry) || {};
    return new Set((registry.studies || []).map((row) => row.id));
  }

  function chatPromptFor(slug) {
    return (
      "Monta o estudo deste roadmap oficial e confere se está atualizado: https://roadmap.sh/" +
      slug
    );
  }

  function closeCatalogPrompt() {
    const box = document.getElementById("catalog-prompt");
    if (box) box.hidden = true;
  }

  function showCatalogPrompt(slug, why) {
    const { toast, escapeHtml } = c();
    const box = document.getElementById("catalog-prompt");
    const title = document.getElementById("catalog-prompt-title");
    const whyEl = document.getElementById("catalog-prompt-why");
    const text = document.getElementById("catalog-prompt-text");
    const copy = document.getElementById("catalog-prompt-copy");
    const mapBtn = document.getElementById("catalog-prompt-map");
    const close = document.getElementById("catalog-prompt-close");
    if (!box || !text) return;
    const prompt = chatPromptFor(slug);
    if (title) title.textContent = "Cole o pedido no chat";
    if (whyEl) whyEl.textContent = why || "Este mapa oficial ainda precisa virar estudo no nível da SI.";
    text.textContent = prompt;
    box.hidden = false;
    if (copy) {
      copy.onclick = async () => {
        try {
          await navigator.clipboard.writeText(prompt);
          if (toast) toast("Pedido copiado · cole no chat");
        } catch (_) {
          if (toast) toast(prompt);
        }
      };
    }
    if (mapBtn) {
      mapBtn.onclick = () => {
        closeCatalogPrompt();
        openCatalogRoadmap(slug);
      };
    }
    if (close) close.onclick = closeCatalogPrompt;
    box.onclick = (ev) => {
      if (ev.target === box) closeCatalogPrompt();
    };
    document.onkeydown = (ev) => {
      if (ev.key === "Escape" && box && !box.hidden) closeCatalogPrompt();
    };
    void escapeHtml;
  }

  async function currentSuggestion() {
    const pack = await loadSuggestPack();
    const known = knownStudyIds();
    const catalog = ((c().state.data && c().state.data.catalog) || {}).roadmaps || [];
    const bySlug = {};
    catalog.forEach((row) => {
      bySlug[row.slug] = row;
    });
    for (const rule of pack.rules || []) {
      if (rule.studyId && known.has(rule.studyId)) continue;
      if (!rule.slug) continue;
      const row = bySlug[rule.slug];
      if (!row) continue;
      return { rule, row };
    }
    return null;
  }

  async function renderSuggestion() {
    const host = document.getElementById("catalog-suggest");
    if (!host) return;
    const unlocked = c().trilha0Complete();
    if (!unlocked) {
      host.hidden = true;
      host.innerHTML = "";
      return;
    }
    const hit = await currentSuggestion();
    if (!hit) {
      host.hidden = true;
      host.innerHTML = "";
      return;
    }
    const { escapeHtml } = c();
    host.hidden = false;
    host.innerHTML = `
      <strong>Sugestão opcional · ${escapeHtml(hit.row.title)}</strong>
      <p class="muted">${escapeHtml(hit.rule.why || "")} Você pode escolher outro mapa.</p>
      <div class="actions-row">
        <button type="button" class="btn btn-amber" id="catalog-suggest-open">Abrir sugestão</button>
      </div>`;
    const btn = document.getElementById("catalog-suggest-open");
    if (btn) {
      btn.addEventListener("click", () =>
        showCatalogPrompt(hit.rule.slug, hit.rule.why)
      );
    }
  }

  async function loadCatalogContent(slug) {
    try {
      const res = await fetch("data/catalog-content/" + encodeURIComponent(slug) + ".json", {
        cache: "no-store"
      });
      if (!res.ok) return null;
      return await res.json();
    } catch (_) {
      return null;
    }
  }

  async function catalogPackMeta(slug) {
    const { cache } = c();
    if (cache[slug] != null) return cache[slug];
    const pack = await loadCatalogContent(slug);
    const empty = !pack || !pack.nodes || !Object.keys(pack.nodes).length;
    cache[slug] = {
      empty,
      pack,
      siLevel: !!(
        pack &&
        pack.siLevelCurated &&
        (pack.curateVersion || 0) >= 6 &&
        (pack.videoCurateVersion || 0) >= 3
      )
    };
    return cache[slug];
  }

  function invalidatePackCache(slug) {
    const { cache } = c();
    delete cache[slug];
  }

  async function checkFreshness(slug) {
    try {
      const res = await fetch(
        "/api/catalog/freshness?slug=" + encodeURIComponent(slug),
        { cache: "no-store" }
      );
      return await res.json();
    } catch (e) {
      return {
        ok: false,
        status: "offline",
        fresh: false,
        message: String(e && e.message) || "falha de rede",
        chatPrompt:
          "Monta o estudo deste roadmap oficial e confere se está atualizado: https://roadmap.sh/" +
          slug,
        sourceUrl: "https://roadmap.sh/" + slug
      };
    }
  }

  function chatPromptOf(slug, fresh) {
    return (
      (fresh && fresh.chatPrompt) ||
      "Monta o estudo deste roadmap oficial e confere se está atualizado: https://roadmap.sh/" +
        slug
    );
  }

  function freshnessBanner(slug, fresh) {
    const { escapeHtml } = c();
    const prompt = chatPromptOf(slug, fresh);
    const status = (fresh && fresh.status) || "offline";
    if (status === "fresh") {
      return `<div class="catalog-fresh ok" id="catalog-fresh">
        <strong>Mapa conferido</strong>
        <p>Pack local alinhado com o roadmap.sh (${escapeHtml(
          String(fresh.liveCount || 0)
        )} tópicos).</p>
      </div>`;
    }
    const bits = [];
    if (fresh && fresh.addedCount) bits.push(fresh.addedCount + " tópico(s) novo(s)");
    if (fresh && fresh.removedCount) bits.push(fresh.removedCount + " tópico(s) saíram");
    if (fresh && fresh.renamedCount) bits.push(fresh.renamedCount + " título(s) mudaram");
    const detail = bits.length ? bits.join(" · ") : (fresh && fresh.message) || "";
    const samples = []
      .concat((fresh && fresh.added) || [])
      .slice(0, 4)
      .map((row) => row.title)
      .filter(Boolean);
    const title =
      status === "missing"
        ? "Este mapa oficial ainda não tem aula"
        : status === "stale"
          ? "O mapa oficial mudou"
          : "Não deu para conferir o site agora";
    return `<div class="catalog-fresh warn" id="catalog-fresh">
      <strong>${escapeHtml(title)}</strong>
      <p>${escapeHtml(detail || "Cole a URL no chat para montar ou atualizar a aula.")}</p>
      ${
        samples.length
          ? `<p class="muted">Novos: ${escapeHtml(samples.join(" · "))}</p>`
          : ""
      }
      <p>Cole no chat:</p>
      <code id="catalog-chat-prompt">${escapeHtml(prompt)}</code>
      <div class="actions-row" style="border:0;padding-top:0.6rem">
        <button type="button" class="btn btn-amber" id="catalog-copy-prompt">Copiar pedido</button>
        <a class="btn" href="${escapeHtml(
          (fresh && fresh.sourceUrl) || "https://roadmap.sh/" + slug
        )}" target="_blank" rel="noopener">Abrir no roadmap.sh</a>
      </div>
    </div>`;
  }

  function bindFreshnessCopy(slug, fresh) {
    const { toast } = c();
    const btn = document.getElementById("catalog-copy-prompt");
    if (!btn) return;
    const prompt = chatPromptOf(slug, fresh);
    btn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(prompt);
        if (toast) toast("Pedido copiado · cole no chat");
      } catch (_) {
        if (toast) toast(prompt);
      }
    });
  }

  async function renderCatalogHome() {
    const { $, state, escapeHtml, trilha0Complete, catalogRows, refreshTrackLock } = c();
    refreshTrackLock();
    const root = $("#catalog-list");
    if (!root) return;
    root.innerHTML = "";
    const unlocked = trilha0Complete();
    await renderSuggestion();
    const rows = catalogRows().slice().sort((a, b) => (a.orderIndex || 0) - (b.orderIndex || 0));
    const metas = await Promise.all(rows.map((row) => catalogPackMeta(row.slug)));
    let visible = 0;
    const total = rows.length;
    rows.forEach((row, i) => {
      if (metas[i].empty && !unlocked) return;
      visible += 1;
      const step = row.journeyStep || row.orderIndex + 1 || i + 1;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className =
        "catalog-item" +
        (row.slug === state.catalogSlug ? " on" : "") +
        (row.coveredInTrilha0 ? " covered" : "");
      btn.disabled = !unlocked;
      const badge = row.coveredInTrilha0
        ? " · coberto na Trilha 0"
        : metas[i].empty
          ? " · montar no chat"
          : " · pack local";
      btn.innerHTML = `
        <strong>#${step}/${total} · ${escapeHtml(row.title)}</strong>
        <span class="meta">${escapeHtml(row.type)} · ${escapeHtml(row.slug)}${badge}</span>`;
      btn.addEventListener("click", () => showCatalogPrompt(row.slug));
      root.appendChild(btn);
    });
    refreshTrackLock(visible);
    const lead = $("#catalog-lead");
    if (lead && unlocked) {
      lead.textContent =
        total +
        " roadmaps oficiais · a sugestão é opcional · ao escolher, copie o pedido e cole no chat";
    }
  }

  async function openCatalogRoadmap(slug) {
    const {
      $,
      state,
      escapeHtml,
      trilha0Complete,
      syncEnabled,
      persist,
      toast
    } = c();
    if (!trilha0Complete()) return;
    state.catalogSlug = slug;
    const panel = $("#catalog-tree");
    panel.innerHTML = `<p class="muted">Conferindo ${escapeHtml(slug)} no roadmap.sh…</p>`;
    renderCatalogHome();

    const fresh = await checkFreshness(slug);
    state.catalogFresh = fresh;
    invalidatePackCache(slug);

    const localPack = await loadCatalogContent(slug);
    let data = null;
    try {
      const res = await SQRoadmapSync.tree(slug);
      if (res.data && res.data.ok !== false) data = res.data;
    } catch (_) {}
    if ((!data || !(data.topics || []).length) && localPack && localPack.nodes) {
      const order = localPack.order || Object.keys(localPack.nodes);
      data = {
        ok: true,
        title: localPack.title || slug,
        slug,
        topics: order.map((id) => ({
          id,
          title: (localPack.nodes[id] && localPack.nodes[id].title) || id,
          kind: (localPack.nodes[id] && localPack.nodes[id].kind) || "topic"
        })),
        localFallback: true
      };
    }
    if (!data) {
      panel.innerHTML = `<p class="muted">Não foi possível carregar este mapa.</p>`;
      return;
    }
    state.catalogTree = data;
    let remoteDone = new Set();
    if (syncEnabled() && !data.localFallback) {
      try {
        const pull = await SQRoadmapSync.pullResource(slug, "roadmap");
        if (pull.data && pull.data.ok) remoteDone = new Set(pull.data.done || []);
      } catch (_) {}
    }
    const localKey = "catalog:" + slug;
    state.progress.catalog = state.progress.catalog || {};
    const local = state.progress.catalog[localKey] || {};
    // Pull remoto só sinaliza. Done do mapa continua sendo o estudo local.
    const doneMap = { ...local };
    doneMap.__started = true;
    state.progress.catalog[localKey] = doneMap;
    persist();
    state.catalogDone = doneMap;
    state.catalogRemote = remoteDone;

    const topics = data.topics || [];
    const doneN = topics.filter((t) => doneMap[t.id] === "done").length;
    const src = data.localFallback ? "pack local" : "roadmap.sh";
    const cat = (state.data && state.data.catalog) || {};
    const row = ((cat.roadmaps || []).find((r) => r.slug === slug) || {});
    const step = row.journeyStep || (row.orderIndex != null ? row.orderIndex + 1 : "?");
    const total = cat.journeyTotal || (cat.roadmaps || []).length || "?";
    panel.innerHTML = `
      <h3>${escapeHtml(data.title)}</h3>
      ${freshnessBanner(slug, fresh)}
      <p class="muted">Jornada #${step}/${total} · ${doneN}/${topics.length} · ${src} · sync ${
        syncEnabled() ? "ligado" : "desligado"
      }</p>
      <div id="catalog-topics"></div>
      <div class="actions-row" style="border:0;padding-top:0.75rem">
        <a class="btn" href="https://roadmap.sh/${encodeURIComponent(
          slug
        )}" target="_blank" rel="noopener">Abrir no roadmap.sh</a>
        ${
          row.nextSlug
            ? `<button type="button" class="btn" id="cat-next">Próximo da jornada →</button>`
            : ""
        }
      </div>`;
    const list = $("#catalog-topics");
    topics.forEach((t) => {
      const rowBtn = document.createElement("button");
      rowBtn.type = "button";
      const isDone = doneMap[t.id] === "done";
      const remoteOnly = !isDone && state.catalogRemote && state.catalogRemote.has(t.id);
      rowBtn.className = "catalog-topic" + (isDone ? " done" : "");
      rowBtn.innerHTML = `<span class="check" aria-hidden="true"></span>
        <span class="title">${escapeHtml(t.title)}${remoteOnly ? " · no site" : ""}</span>
        <span class="xp">${escapeHtml(t.kind || "")}</span>`;
      rowBtn.addEventListener("click", () => showCatalogTopic(slug, t, data));
      list.appendChild(rowBtn);
    });
    const nextBtn = $("#cat-next");
    if (nextBtn && row.nextSlug) {
      nextBtn.addEventListener("click", () => showCatalogPrompt(row.nextSlug));
    }
    bindFreshnessCopy(slug, fresh);
  }

  async function showCatalogTopic(slug, topic) {
    const { $, state, escapeHtml } = c();
    const pack = await loadCatalogContent(slug);
    const node = pack && pack.nodes && pack.nodes[topic.id];
    const localKey = "catalog:" + slug;
    const doneMap = (state.progress.catalog && state.progress.catalog[localKey]) || {};
    const isDone = doneMap[topic.id] === "done";
    const panel = $("#catalog-tree");
    const q = node && node.quiz;
    let quizHtml = "";
    if (q && (q.options || []).length) {
      quizHtml = `<div class="quiz-card" style="margin-top:0.85rem;box-shadow:none">
        <div class="quiz-progress">Quiz rápido</div>
        ${
          q.scenario
            ? `<div class="quiz-scenario"><span class="quiz-scenario-label">Enunciado</span><p>${escapeHtml(
                q.scenario
              )}</p></div>`
            : ""
        }
        <h3 class="quiz-prompt">${escapeHtml(q.prompt || "")}</h3>
        <div class="quiz-options" id="cat-quiz-opts"></div>
        <div id="cat-quiz-fb"></div>
      </div>`;
    }
    const vids = (node && node.videos) || [];
    const reads = (node && (node.reads || node.officialLinks)) || [];
    const terms = (node && node.source && node.source.keyTerms) || [];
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
      if (r.source === "roadmap-official") return kind || "article";
      return kind || "article";
    };
    const vidCards = vids
      .map((v) => {
        const isOff =
          v.source === "roadmap-official" ||
          v.resourceType === "video" ||
          (v.why && String(v.why).toLowerCase().includes("free resource"));
        const dur = (v.duration || "").trim();
        const thumb = v.videoId
          ? `https://img.youtube.com/vi/${escapeHtml(v.videoId)}/hqdefault.jpg`
          : "";
        return `<a class="video" href="${escapeHtml(v.url || "#")}" target="_blank" rel="noopener">
          <span class="thumb-wrap">${
            thumb
              ? `<img src="${thumb}" alt="" loading="lazy" width="120" height="68" />`
              : ""
          }${dur ? `<span class="dur-pill">${escapeHtml(dur)}</span>` : ""}</span>
          <div class="video-meta">
            <strong>${escapeHtml(v.title || "Vídeo")}</strong>
            <div class="meta-line">${resBadge(isOff ? "video" : "busca")}<span>${escapeHtml(
              v.channel || ""
            )}</span></div>
          </div>
          <span class="btn open">Abrir</span>
        </a>`;
      })
      .join("");
    const readCards = reads
      .map(
        (r) =>
          `<a class="read-card" href="${escapeHtml(r.url || "#")}" target="_blank" rel="noopener">
            ${resBadge(readKind(r))}
            <div class="read-meta"><strong>${escapeHtml(r.title || r.url)}</strong></div>
            <span class="btn open">Abrir</span>
          </a>`
      )
      .join("");
    const freeHtml =
      vids.length || reads.length
        ? `<div class="block free-resources">
            <h4>Para estudar agora</h4>
            <p class="muted">Free Resources do mapa + Wikipedia + busca</p>
            ${
              vids.length
                ? `<div class="res-group"><p class="res-group-label">Vídeos</p><div class="videos res-stack">${vidCards}</div></div>`
                : ""
            }
            ${
              reads.length
                ? `<div class="res-group"><p class="res-group-label">Leituras</p><div class="res-stack">${readCards}</div></div>`
                : ""
            }
          </div>`
        : "";
    const body = node
      ? `<div class="block"><h4>Resumo</h4><p>${escapeHtml(node.summary || "")}</p></div>
         ${
           terms.length
             ? `<div class="block"><h4>Âncoras</h4><p>${escapeHtml(terms.join(", "))}</p></div>`
             : ""
         }
         <div class="block"><h4>Dominar</h4><ul>${(node.learn || [])
           .map((x) => `<li>${escapeHtml(x)}</li>`)
           .join("")}</ul></div>
         <div class="block job"><h4>No seu trabalho</h4><p>${escapeHtml(
           node.jobBridge || ""
         )}</p></div>
         <div class="block"><h4>Exemplo</h4><p>${escapeHtml(node.example || "")}</p></div>
         <div class="block"><h4>Check</h4><p>${escapeHtml(node.check || "")}</p></div>
         ${freeHtml}
         ${quizHtml}`
      : `<div class="catalog-fresh warn">
           <strong>Este tópico ainda não tem aula local</strong>
           <p>Cole no chat:</p>
           <code>${escapeHtml(chatPromptOf(slug, state.catalogFresh))}</code>
         </div>`;
    panel.innerHTML = `
      <button type="button" class="btn" id="cat-back">← Lista do mapa</button>
      <h3 style="margin-top:0.75rem">${escapeHtml(topic.title)}</h3>
      ${body}
      <div class="actions-row">
        <button type="button" class="btn btn-amber" id="cat-toggle">${
          isDone ? "Desmarcar" : "Concluir · sync"
        }</button>
        <a class="btn" href="https://roadmap.sh/${encodeURIComponent(
          slug
        )}" target="_blank" rel="noopener">roadmap.sh</a>
      </div>`;
    $("#cat-back").onclick = () => openCatalogRoadmap(slug);
    $("#cat-toggle").onclick = () => toggleCatalogTopic(slug, topic);
    if (q && $("#cat-quiz-opts")) {
      const opts = $("#cat-quiz-opts");
      (q.options || []).forEach((opt, i) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "quiz-opt";
        b.textContent = opt;
        b.addEventListener("click", () => {
          const ok = i === q.answer;
          opts.querySelectorAll("button").forEach((x) => (x.disabled = true));
          b.classList.add(ok ? "correct" : "wrong");
          const fb = $("#cat-quiz-fb");
          if (fb) {
            fb.innerHTML = `<div class="quiz-explain">${
              ok ? "Certo." : "Ainda não."
            } ${c().escapeHtml(q.explain || "")}</div>`;
          }
        });
        opts.appendChild(b);
      });
    }
  }

  async function toggleCatalogTopic(slug, topic) {
    const { state, persist, syncEnabled, toast } = c();
    const localKey = "catalog:" + slug;
    state.progress.catalog = state.progress.catalog || {};
    const map = { ...(state.progress.catalog[localKey] || {}) };
    const wasDone = map[topic.id] === "done";
    const next = wasDone ? "pending" : "done";
    if (next === "done") map[topic.id] = "done";
    else delete map[topic.id];
    map.__started = true;
    state.progress.catalog[localKey] = map;
    persist();
    if (syncEnabled()) {
      SQRoadmapSync.markRemote(slug, topic.id, next === "done" ? "done" : "pending")
        .then(({ data }) => {
          if (data && data.ok) toast("roadmap.sh · " + topic.title);
          else if (data && data.message) toast("Sync: " + data.message);
        })
        .catch(() => toast("Sync do catálogo falhou · progresso local salvo"));
    }
    openCatalogRoadmap(slug);
  }

  global.SQCatalogUI = {
    mount,
    renderCatalogHome,
    openCatalogRoadmap,
    showCatalogTopic,
    toggleCatalogTopic,
    loadCatalogContent,
    catalogPackMeta,
    checkFreshness
  };
})(window);
