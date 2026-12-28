/**
 * Client for local serve.py → roadmap.sh progress bridge.
 */
(function (global) {
  async function api(path, opts) {
    const res = await fetch(path, {
      cache: "no-store",
      ...opts,
      headers: {
        Accept: "application/json",
        ...(opts && opts.body ? { "Content-Type": "application/json" } : {}),
        ...((opts && opts.headers) || {})
      }
    });
    let data = null;
    try {
      data = await res.json();
    } catch (_) {
      data = { ok: false, message: "invalid json" };
    }
    return { ok: res.ok && data && data.ok !== false, status: res.status, data };
  }

  function status() {
    return api("/api/roadmap/status");
  }

  function doctor() {
    return api("/api/roadmap/doctor");
  }

  function saveToken(token) {
    return api("/api/roadmap/token", {
      method: "POST",
      body: JSON.stringify({ token })
    });
  }

  function clearToken() {
    return api("/api/roadmap/token", { method: "DELETE" });
  }

  function pull() {
    return api("/api/roadmap/pull");
  }

  function mark(questId, statusName) {
    return api("/api/roadmap/mark", {
      method: "POST",
      body: JSON.stringify({ questId, status: statusName || "done" })
    });
  }

  function markRemote(resourceId, topicId, statusName, resourceType) {
    return api("/api/roadmap/mark", {
      method: "POST",
      body: JSON.stringify({
        resourceId,
        topicId,
        resourceType: resourceType || "roadmap",
        status: statusName || "done"
      })
    });
  }

  function catalog() {
    return api("/api/roadmap/catalog");
  }

  function tree(slug) {
    return api("/api/roadmap/tree?slug=" + encodeURIComponent(slug));
  }

  function pullResource(resourceId, resourceType) {
    return api("/api/roadmap/pull-resource", {
      method: "POST",
      body: JSON.stringify({
        resourceId,
        resourceType: resourceType || "roadmap"
      })
    });
  }

  global.SQRoadmapSync = {
    status,
    doctor,
    saveToken,
    clearToken,
    pull,
    mark,
    markRemote,
    catalog,
    tree,
    pullResource
  };
})(window);
