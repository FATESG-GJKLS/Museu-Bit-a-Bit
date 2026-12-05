/**
 * @fileoverview Controlador do Painel de Analytics em tempo real (/analytics).
 * Consome MuseumApi (/api/analytics/summary, /api/sessions, /api/interactions)
 * e assina o stream SSE (/api/analytics/stream) para atualizar a tela ao vivo.
 */

(function initAnalyticsDashboard() {
  "use strict";

  const ssePill = document.querySelector("#sse-status");
  const errorBox = document.querySelector("#an-error");
  const btnRefresh = document.querySelector("#btn-refresh");
  const filterEvent = document.querySelector("#filter-event");
  const filterRoom = document.querySelector("#filter-room");

  const kpiSessions = document.querySelector("#kpi-sessions");
  const kpiDevices = document.querySelector("#kpi-devices");
  const kpiInteractions = document.querySelector("#kpi-interactions");
  const kpiAxis = document.querySelector("#kpi-axis");
  const kpiAccuracy = document.querySelector("#kpi-accuracy");
  const kpiAttempts = document.querySelector("#kpi-attempts");
  const kpiComplete = document.querySelector("#kpi-complete");
  const kpiFunnelRate = document.querySelector("#kpi-funnel-rate");

  const funnelBars = document.querySelector("#funnel-bars");
  const subthemeBars = document.querySelector("#subtheme-bars");
  const roomsTbody = document.querySelector("#rooms-tbody");
  const sessionsTbody = document.querySelector("#sessions-tbody");
  const liveFeed = document.querySelector("#live-feed");

  const dashboardStore = MuseumStore.createStore({
    summary: null,
    sessions: [],
    interactions: [],
    eventFilter: "",
    roomFilter: "",
    sseState: "connecting",
    error: "",
  });

  /** @type {number|null} */
  let refreshTimer = null;

  function escapeHtml(text) {
    return String(text ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  function formatTime(isoString) {
    if (!isoString) return "";
    const date = new Date(isoString);
    if (Number.isNaN(date.getTime())) return isoString;
    return date.toLocaleTimeString("pt-BR", {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    });
  }

  function renderBars(container, items, maxVal) {
    if (!items.length) {
      container.innerHTML = '<p class="empty">Ainda sem dados registrados.</p>';
      return;
    }
    const denom = Math.max(1, maxVal);
    container.innerHTML = items
      .map(({ label, value, hint }) => {
        const pct = Math.min(100, Math.round((100 * value) / denom));
        return (
          '<div class="bar-row">' +
          `<div class="bar-meta"><span>${escapeHtml(label)}</span><strong>${escapeHtml(hint)}</strong></div>` +
          `<div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>` +
          "</div>"
        );
      })
      .join("");
  }

  function renderSummary(summary) {
    if (!summary) return;
    const totalSessions = summary.totals?.sessions ?? 0;
    const totalInteractions = summary.totals?.interactions ?? 0;
    const devices = summary.devices || {};
    const funnel = summary.progress_funnel || {};
    const rooms = summary.by_room || [];
    const subthemes = summary.by_subtheme || [];

    kpiSessions.textContent = String(totalSessions);
    const devSummary = Object.entries(devices)
      .map(([dev, count]) => `${dev}: ${count}`)
      .join(" · ");
    kpiDevices.textContent = devSummary || "Sem dispositivos ainda";

    kpiInteractions.textContent = String(totalInteractions);
    kpiAxis.textContent = `Eixo: ${summary.theme_axis || "Hardware"}`;

    const totalAttempts = rooms.reduce((acc, r) => acc + (r.attempts || 0), 0);
    const totalHits = rooms.reduce((acc, r) => acc + (r.hits || 0), 0);
    kpiAccuracy.textContent = totalAttempts
      ? `${((100 * totalHits) / totalAttempts).toFixed(1)}%`
      : "—";
    kpiAttempts.textContent = `${totalHits} acertos de ${totalAttempts} tentativas`;

    const completedAll = funnel.completed_all_10 ?? 0;
    kpiComplete.textContent = String(completedAll);
    const completionPct = totalSessions
      ? `${((100 * completedAll) / totalSessions).toFixed(1)}% das sessões`
      : "10/10 salas concluídas";
    kpiFunnelRate.textContent = completionPct;

    renderBars(
      funnelBars,
      [
        { label: "Sessões iniciadas", value: funnel.sessions_started || 0, hint: String(funnel.sessions_started || 0) },
        { label: "Pelo menos 1 selo", value: funnel.at_least_1_stamp || 0, hint: String(funnel.at_least_1_stamp || 0) },
        { label: "Metade do museu (5+ selos)", value: funnel.at_least_5_stamps || 0, hint: String(funnel.at_least_5_stamps || 0) },
        { label: "Passaporte completo (10/10)", value: completedAll, hint: String(completedAll) },
      ],
      funnel.sessions_started || 1,
    );

    const maxSub = subthemes.reduce((m, s) => Math.max(m, s.interactions || 0), 1);
    renderBars(
      subthemeBars,
      subthemes.map(item => ({
        label: item.subtheme,
        value: item.interactions,
        hint: `${item.interactions} eventos (${item.unique_sessions} sessões)`,
      })),
      maxSub,
    );

    if (!rooms.length) {
      roomsTbody.innerHTML = '<tr><td colspan="8" class="empty">Nenhuma sala acessada ainda.</td></tr>';
      return;
    }

    roomsTbody.innerHTML = rooms
      .map(room => {
        const acc = room.accuracy_pct;
        let accHtml = "—";
        if (acc !== null && acc !== undefined) {
          const cls = acc >= 75 ? "" : acc >= 50 ? " mid" : " low";
          accHtml = `<span class="acc-pill${cls}">${acc}%</span>`;
        }
        return (
          "<tr>" +
          `<td><strong>${String(room.room_id).padStart(2, "0")}</strong> · ${escapeHtml(room.game)}</td>` +
          `<td>${escapeHtml(room.period)}</td>` +
          `<td>${escapeHtml(room.subtheme || "—")}</td>` +
          `<td>${room.enters}</td>` +
          `<td>${room.attempts}</td>` +
          `<td>${accHtml}</td>` +
          `<td>${room.completions}</td>` +
          `<td>${room.stamps}</td>` +
          "</tr>"
        );
      })
      .join("");
  }

  function renderSessions(sessions) {
    if (!sessions.length) {
      sessionsTbody.innerHTML = '<tr><td colspan="4" class="empty">Nenhuma sessão registrada ainda.</td></tr>';
      return;
    }
    sessionsTbody.innerHTML = sessions
      .map(sess => {
        const shortId = String(sess.session_id || "").slice(0, 10);
        return (
          "<tr>" +
          `<td><code>${escapeHtml(shortId)}…</code></td>` +
          `<td><span class="dev-tag">${escapeHtml(sess.device_type)}</span></td>` +
          `<td>${sess.total_interactions}</td>` +
          `<td><strong>${sess.stamps_count}/10</strong> (${sess.progress_pct}%)</td>` +
          "</tr>"
        );
      })
      .join("");
  }

  function formatFeedItem(ev) {
    const cls = ev.success === true ? " ok" : ev.success === false ? " fail" : "";
    const parts = [];
    if (ev.room_id) parts.push(`Sala ${String(ev.room_id).padStart(2, "0")} (${ev.period || ""})`);
    if (ev.subtheme) parts.push(ev.subtheme);
    parts.push(`tela: ${ev.screen}`);
    if (ev.metadata?.choice_label) parts.push(`resposta: "${ev.metadata.choice_label}"`);
    parts.push(`selos: ${ev.stamps_count}/10`);

    return (
      `<li class="feed-item${cls}">` +
      `<div class="feed-top"><span class="feed-type">${escapeHtml(ev.event_type)}</span>` +
      `<span class="feed-time">${escapeHtml(formatTime(ev.occurred_at))}</span></div>` +
      `<div class="feed-detail">${escapeHtml(parts.join(" · "))}</div>` +
      "</li>"
    );
  }

  function renderFeed(interactions) {
    if (!interactions.length) {
      liveFeed.innerHTML = '<li class="empty">Nenhuma interação para o filtro atual.</li>';
      return;
    }
    liveFeed.innerHTML = interactions.map(formatFeedItem).join("");
  }

  dashboardStore.subscribeKey("summary", renderSummary);
  dashboardStore.subscribeKey("sessions", renderSessions);
  dashboardStore.subscribeKey("interactions", renderFeed);

  dashboardStore.subscribeKey("error", msg => {
    errorBox.hidden = !msg;
    errorBox.textContent = msg;
  });

  dashboardStore.subscribeKey("sseState", state => {
    ssePill.className = "sse-pill " + state;
    const labels = {
      live: "<i></i> Ao vivo (SSE)",
      connecting: "<i></i> Conectando stream…",
      offline: "<i></i> Stream desconectado",
    };
    ssePill.innerHTML = labels[state] || labels.connecting;
  });

  async function refreshAll() {
    const { eventFilter, roomFilter } = dashboardStore.getState();
    try {
      const [summary, sessionsResp, interactionsResp] = await Promise.all([
        MuseumApi.fetchAnalyticsSummary(),
        MuseumApi.fetchSessions(25),
        MuseumApi.fetchInteractions({
          event_type: eventFilter,
          room_id: roomFilter,
          limit: 40,
        }),
      ]);
      dashboardStore.setState({
        summary,
        sessions: sessionsResp.sessions || [],
        interactions: interactionsResp.interactions || [],
        error: "",
      });
    } catch (err) {
      dashboardStore.setState({
        error: err.message || "Erro ao carregar dados do Analytics.",
      });
    }
  }

  function connectStream() {
    if (typeof EventSource === "undefined") {
      dashboardStore.setState({ sseState: "offline" });
      return;
    }
    const source = new EventSource("/api/analytics/stream");

    source.addEventListener("connected", () => {
      dashboardStore.setState({ sseState: "live" });
    });

    source.addEventListener("interaction", event => {
      try {
        const incoming = JSON.parse(event.data);
        const { eventFilter, roomFilter, interactions } = dashboardStore.getState();
        const matchesEvent = !eventFilter || incoming.event_type === eventFilter;
        const matchesRoom = !roomFilter || String(incoming.room_id) === String(roomFilter);

        if (matchesEvent && matchesRoom) {
          dashboardStore.setState({
            interactions: [incoming, ...interactions].slice(0, 40),
          });
        }

        // Atualiza KPIs e tabelas agregadas com leve debounce para não sobrecarregar.
        clearTimeout(refreshTimer);
        refreshTimer = setTimeout(() => {
          Promise.all([MuseumApi.fetchAnalyticsSummary(), MuseumApi.fetchSessions(25)])
            .then(([summary, sessionsResp]) => {
              dashboardStore.setState({
                summary,
                sessions: sessionsResp.sessions || [],
              });
            })
            .catch(() => {});
        }, 250);
      } catch {}
    });

    source.onerror = () => {
      dashboardStore.setState({ sseState: "connecting" });
    };
  }

  btnRefresh.addEventListener("click", refreshAll);
  filterEvent.addEventListener("change", () => {
    dashboardStore.setState({ eventFilter: filterEvent.value });
    refreshAll();
  });
  filterRoom.addEventListener("change", () => {
    dashboardStore.setState({ roomFilter: filterRoom.value });
    refreshAll();
  });

  refreshAll();
  connectStream();
})();
