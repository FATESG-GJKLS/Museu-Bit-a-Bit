/**
 * @fileoverview Controlador principal das telas do Museu Bit a Bit.
 * Orquestra o estado reativo (MuseumStore), chamadas HTTP (MuseumApi),
 * acessibilidade por teclado/toque/gamepad e animações das oficinas.
 */

const exhibit = document.querySelector("#exhibit");
const notice = document.querySelector("#notice");
const selected = document.querySelector("#selection");
const gear = document.querySelector("#gear");
const brandHome = document.querySelector("#brand-home");
const loadingBar = document.querySelector("#loading-bar");

/** @type {HTMLElement[]} */
let items = [];
let index = 0;
/** @type {number|null} */
let loadingTimer = null;

const hasVoice = "speechSynthesis" in window;
let initialSpeech = false;

try {
  initialSpeech = localStorage.getItem("museu-voz") === "sim";
} catch {}

// Estado reativo centralizado: toda mudança de tela, carregamento e erro flui pelo store imutável.
const store = MuseumStore.createStore({
  page: "",
  era: "",
  busy: false,
  loading: false,
  error: "",
  lastCommand: null,
  large: false,
  contrast: false,
  quiet: false,
  speechOn: initialSpeech,
  selection: "",
  notice: "",
});

store.subscribeKey("page", currentPage => {
  document.documentElement.dataset.page = currentPage;
  gear.hidden = !["home", "map", "intro", "learn", "complete"].includes(currentPage);
});

store.subscribeKey("era", currentEra => {
  document.documentElement.dataset.era = currentEra;
});

store.subscribeKey("busy", isBusy => {
  exhibit.setAttribute("aria-busy", isBusy ? "true" : "false");
});

store.subscribeKey("loading", isLoading => {
  if (!loadingBar) return;
  clearTimeout(loadingTimer);
  if (isLoading) {
    // Só exibe a barra se a requisição ultrapassar 180 ms, evitando piscadas em uso local rápido.
    loadingTimer = setTimeout(() => {
      if (store.getState().loading) {
        loadingBar.hidden = false;
      }
    }, 180);
  } else {
    loadingBar.hidden = true;
  }
});

for (const pref of ["large", "contrast", "quiet"]) {
  store.subscribeKey(pref, enabled => {
    document.documentElement.classList.toggle(pref, Boolean(enabled));
  });
}

store.subscribeKey("selection", label => {
  selected.textContent = label;
});

function renderStatusBanner() {
  const { error, notice: infoText, lastCommand } = store.getState();
  notice.replaceChildren();

  if (error) {
    notice.classList.add("has-error");
    const msg = document.createElement("span");
    msg.textContent = error;
    notice.append(msg);

    if (lastCommand !== null) {
      const retryBtn = document.createElement("button");
      retryBtn.type = "button";
      retryBtn.className = "retry-btn";
      retryBtn.dataset.retry = "true";
      retryBtn.textContent = "Tentar novamente";
      notice.append(retryBtn);
    }
    return;
  }

  notice.classList.remove("has-error");
  if (infoText) {
    notice.textContent = infoText;
  }
}

store.subscribeKey("error", renderStatusBanner);
store.subscribeKey("notice", renderStatusBanner);

store.subscribeKey("speechOn", enabled => {
  const voiceButton = exhibit.querySelector("[data-voice]");
  if (voiceButton && hasVoice) {
    voiceButton.textContent = (enabled ? "✓ " : "") + "Narração · " + (enabled ? "ligada" : "desligada");
    voiceButton.setAttribute("aria-pressed", enabled ? "true" : "false");
    voiceButton.classList.toggle("toggle-on", Boolean(enabled));
  }
});

notice.addEventListener("click", event => {
  const retryBtn = event.target.closest("[data-retry]");
  if (!retryBtn) return;
  const { lastCommand, busy } = store.getState();
  if (!busy && lastCommand !== null) {
    visit(lastCommand);
  }
});

/**
 * Seleciona e destaca o item interativo na posição informada.
 * @param {number} position Índice desejado na lista de alvos.
 * @param {boolean} [focus=true] Move o foco de teclado para o elemento.
 * @param {boolean} [snap=true] Atualiza a posição visual do visitante.
 */
function choose(position, focus = true, snap = true) {
  if (!items.length) return;

  items[index]?.classList.remove("chosen");
  index = (position + items.length) % items.length;

  const item = items[index];
  item.classList.add("chosen");

  if (snap) {
    hallway.snap(item);
    eniacWalker.snap(item);
  }
  drawCables();

  store.setState({
    selection: item.getAttribute("aria-label") || item.textContent,
  });

  if (focus) {
    item.focus({ preventScroll: true });

    const rect = item.getBoundingClientRect();
    if (rect.top < 0 || rect.bottom > innerHeight - 75) {
      item.scrollIntoView({ block: "center", behavior: "instant" });
    }
  }
}

/**
 * Lê em voz alta o conteúdo relevante da tela atual (pt-BR).
 * @param {boolean} [changed=true] Indica se houve mudança de tela.
 */
function narrate(changed = true) {
  if (!hasVoice) return;

  const { speechOn, page } = store.getState();
  speechSynthesis.cancel();
  if (!speechOn) return;

  let text = exhibit.innerText;
  if (page === "game") {
    const parts = [];
    if (changed) {
      const title = exhibit.querySelector("h1")?.innerText;
      const mission = exhibit.querySelector(":scope > p:not(.hint)")?.innerText;
      const readout = exhibit.querySelector(".readout")?.innerText;
      if (title) parts.push(title);
      if (mission) parts.push(mission);
      if (readout) parts.push(readout);
    }
    const hint = exhibit.querySelector(".hint")?.innerText;
    if (hint) parts.push(hint);
    const benchText = [...exhibit.querySelectorAll(".bench section h2, .bench section p")]
      .map(el => el.innerText.trim())
      .filter(Boolean)
      .join(". ");
    if (benchText) parts.push(benchText);
    if (!parts.length) {
      const readout = exhibit.querySelector(".readout")?.innerText;
      if (readout) parts.push(readout);
    }
    text = parts.join(". ");
  }

  if (!text.trim()) return;

  const voice = new SpeechSynthesisUtterance(text);
  voice.lang = "pt-BR";
  voice.rate = 0.95;
  voice.onerror = event => {
    if (!["interrupted", "canceled"].includes(event.error)) {
      store.setState({
        notice: "Voz indisponível neste navegador. O texto completo está na tela.",
      });
    }
  };
  speechSynthesis.speak(voice);
}

const reducedMotion = () =>
  store.getState().quiet ||
  matchMedia("(prefers-reduced-motion: reduce)").matches;

function triggerClass(el, cls, duration = 700) {
  if (!el) return;
  el.classList.remove(cls);
  void el.offsetWidth;
  el.classList.add(cls);
  setTimeout(() => el.classList.remove(cls), duration);
}

function animateEniacAction(prev, board, command) {
  if (!prev || !board || reducedMotion()) return;
  const newStep = Number(board.dataset.step);
  const newKnob = Number(board.dataset.knob);
  const panelIdx = Number(command.split("/")[1]);
  const panelEl = board.querySelector(`.eniac-panel[data-panel="${panelIdx}"]`);
  const isMistake = Boolean(exhibit.querySelector(".hint.mistake"));

  if (isMistake) {
    triggerClass(panelEl, "anim-shake", 420);
    eniacWalker.shake();
    if (prev.step === 3 && newStep === 2) {
      triggerClass(board.querySelector('.eniac-panel[data-panel="2"]'), "anim-recoil", 520);
    } else if (prev.step === 5 && newStep === 4) {
      triggerClass(board.querySelector('.eniac-panel[data-panel="3"]'), "anim-recoil", 520);
    }
    return;
  }

  eniacWalker.hop();

  if (prev.step === 0 && newStep === 1) {
    triggerClass(board.querySelector('.eniac-panel[data-panel="0"]'), "anim-tube-swap", 780);
    triggerClass(board, "anim-power-surge", 820);
  } else if (newKnob !== prev.knob) {
    const p1 = board.querySelector('.eniac-panel[data-panel="1"]');
    const wheel = p1?.querySelector(".knob-wheel");
    if (wheel) {
      const fromDeg = prev.knob * 90;
      const toDeg = newKnob < prev.knob ? 360 : newKnob * 90;
      wheel.animate(
        [{ transform: `rotate(${fromDeg}deg)` }, { transform: `rotate(${toDeg}deg)` }],
        { duration: 240, easing: "ease-out" },
      );
    }
    if (newKnob === 3) {
      triggerClass(p1, "anim-knob-done", 600);
    }
  } else if (prev.step === 2 && newStep === 3) {
    triggerClass(board.querySelector('.eniac-panel[data-panel="2"]'), "anim-plug-grab", 540);
    triggerClass(board.querySelector(".cable-a"), "anim-cable-new", 520);
  } else if (prev.step === 3 && newStep === 4) {
    triggerClass(board.querySelector('.eniac-panel[data-panel="3"]'), "anim-plug-snap", 620);
    triggerClass(board.querySelector(".cable-a"), "anim-cable-snap", 620);
  } else if (prev.step === 4 && newStep === 5) {
    triggerClass(board.querySelector('.eniac-panel[data-panel="3"]'), "anim-plug-grab", 540);
    triggerClass(board.querySelector(".cable-b"), "anim-cable-new", 520);
  } else if (prev.step === 5 && newStep === 6) {
    triggerClass(board.querySelector('.eniac-panel[data-panel="4"]'), "anim-plug-snap", 620);
    triggerClass(board.querySelector(".cable-b"), "anim-cable-snap", 620);
  }
}

async function runEniac(button) {
  const board = button.closest(".patchbay");
  if (!board || reducedMotion()) {
    await visit(button.dataset.act);
    return;
  }

  store.setState({ busy: true });
  try {
    const pos = items.indexOf(button);
    if (pos >= 0 && pos !== index) {
      choose(pos, false, true);
      await pause(240);
    } else {
      eniacWalker.snap(button);
    }

    eniacWalker.hop();
    board.classList.add("executing", "exec-surge-a");
    await pause(280);

    board.classList.add("exec-calc");
    await pause(340);

    board.classList.add("exec-surge-b");
    await pause(280);

    board.classList.add("exec-print");
    await pause(1560);
  } finally {
    board.classList.remove("executing", "exec-surge-a", "exec-calc", "exec-surge-b", "exec-print");
    store.setState({ busy: false });
  }

  await visit(button.dataset.act);
}

async function runShrinkFuse(button) {
  const lab = button.closest(".shrink-lab");
  if (!lab || reducedMotion()) {
    await visit(button.dataset.act);
    return;
  }

  store.setState({ busy: true });
  try {
    lab.classList.add("fusing");
    await pause(440);

    lab.classList.add("fused");
    const updates = [
      ["espaço", "1/12", "8%"],
      ["energia", "1/16", "6%"],
      ["calor", "28°C", "28%"],
    ];
    for (const [key, label, width] of updates) {
      const m = lab.querySelector(`.sh-meter[data-meter="${key}"]`);
      if (!m) continue;
      const b = m.querySelector("b");
      const bar = m.querySelector(".sh-bar i");
      if (b) b.textContent = label;
      if (bar) bar.style.width = width;
    }
    await pause(950);
  } finally {
    lab.classList.remove("fusing", "fused");
    store.setState({ busy: false });
  }

  await visit(button.dataset.act);
}

function animateShrinkAction(prev, lab, command) {
  if (!prev || !lab || reducedMotion()) return;
  const newSwapped = Number(lab.dataset.swapped);
  const idx = Number(command.split("/")[1]);
  const isMistake = Boolean(exhibit.querySelector(".hint.mistake"));

  if (isMistake) {
    const target =
      lab.querySelector(`.sh-bay[data-bay="${idx}"]`) ||
      lab.querySelector(`.wf-block[data-block="${idx}"]`);
    triggerClass(target, "anim-shake", 360);
    return;
  }

  if (newSwapped > prev.swapped) {
    triggerClass(lab.querySelector(`.sh-bay[data-bay="${idx}"]`), "anim-swap", 360);
  }
}

/**
 * Envia um comando à API do museu, atualiza o estado reativo e renderiza a tela resultante.
 * @param {string} command Comando de navegação ou jogada.
 * @param {{ silent?: boolean }} [options]
 * @returns {Promise<boolean|undefined>}
 */
async function visit(command, { silent = false } = {}) {
  if (store.getState().busy) return;

  const oldPatchbay = exhibit.querySelector(".patchbay");
  const prevEniac =
    oldPatchbay && command.startsWith("pick/")
      ? {
          step: Number(oldPatchbay.dataset.step),
          knob: Number(oldPatchbay.dataset.knob),
        }
      : null;

  const oldShrink = exhibit.querySelector(".shrink-lab");
  const prevShrink =
    oldShrink && command.startsWith("pick/")
      ? {
          stage: Number(oldShrink.dataset.stage),
          swapped: Number(oldShrink.dataset.swapped),
          etched: Number(oldShrink.dataset.etched),
        }
      : null;

  store.setState({ busy: true, loading: true, error: "", lastCommand: command });

  try {
    const data = await MuseumApi.sendVisitCommand(command);
    const changed = store.getState().page !== data.page;

    const resetSpeech = command === "erase" && data.page === "home";
    if (resetSpeech) {
      try {
        localStorage.removeItem("museu-voz");
        localStorage.removeItem("museu-nome");
      } catch {}
    }

    store.setState({
      page: data.page,
      era: data.era,
      large: Boolean(data.large),
      contrast: Boolean(data.contrast),
      quiet: Boolean(data.quiet),
      error: "",
      notice: "",
      ...(resetSpeech ? { speechOn: false } : {}),
    });

    const currentPage = store.getState().page;
    exhibit.innerHTML = data.html;

    if (currentPage === "complete") {
      const input = exhibit.querySelector("#visitor-name");
      const display = exhibit.querySelector("#cert-name-display");
      const dateEl = exhibit.querySelector("#cert-date");
      if (dateEl) {
        dateEl.textContent =
          "Emitido em " +
          new Intl.DateTimeFormat("pt-BR", {
            day: "2-digit",
            month: "long",
            year: "numeric",
          }).format(new Date());
      }
      if (input && display) {
        let savedName = "";
        try {
          savedName = localStorage.getItem("museu-nome") || "";
        } catch {}
        input.value = savedName;
        display.textContent = savedName.trim() || "Visitante do Museu";
        input.addEventListener("input", () => {
          const clean = input.value.trim();
          display.textContent = clean || "Visitante do Museu";
          try {
            if (clean) localStorage.setItem("museu-nome", input.value);
            else localStorage.removeItem("museu-nome");
          } catch {}
        });
      }
    }

    if (command.startsWith("pick/") && !data.quiet) {
      const stage = exhibit.querySelector(".lcd");
      if (
        stage &&
        !stage.classList.contains("room2") &&
        !stage.classList.contains("room3") &&
        !matchMedia("(prefers-reduced-motion: reduce)").matches
      ) {
        stage.animate(
          [{ transform: "translateY(2px)" }, { transform: "none" }],
          { duration: 220 },
        );
      }
    }

    const voiceOn = store.getState().speechOn;
    const voice = document.createElement("button");
    voice.dataset.voice = "true";
    voice.className = voiceOn ? "toggle-btn toggle-on" : "toggle-btn";
    voice.setAttribute("aria-pressed", voiceOn ? "true" : "false");
    voice.textContent = hasVoice
      ? (voiceOn ? "✓ " : "") + "Narração · " + (voiceOn ? "ligada" : "desligada")
      : "Narração indisponível";
    voice.disabled = !hasVoice;

    if (currentPage === "settings") {
      exhibit.querySelector(".accessbox .choices").append(voice);
    }

    items = [...exhibit.querySelectorAll("button:not(:disabled),a[href]")];
    index = 0;

    let target = items.findIndex(item => item.dataset.act === data.focus);
    if (currentPage === "learn" && changed) {
      target = items.findIndex(item => item.dataset.act === "stamp");
    }

    const hasPatchbay = Boolean(exhibit.querySelector(".patchbay"));
    choose(Math.max(0, target), false, !hasPatchbay);
    if (hasPatchbay) {
      eniacWalker.restore(items[index]);
      drawCables();
      animateEniacAction(prevEniac, exhibit.querySelector(".patchbay"), command);
    } else {
      eniacWalker.reset();
    }
    const newShrink = exhibit.querySelector(".shrink-lab");
    if (newShrink && prevShrink) {
      animateShrinkAction(prevShrink, newShrink, command);
    }
    if (changed) window.scrollTo(0, 0);
    if (command) items[index]?.focus({ preventScroll: true });

    if (!silent) narrate(changed);
    return true;
  } catch (err) {
    const message =
      err instanceof MuseumApi.ApiError
        ? err.message
        : "Conexão interrompida. Reabra o iniciador e tente novamente.";
    store.setState({ error: message });
  } finally {
    store.setState({ busy: false, loading: false });
  }
}

let draggedPart = null;
let dragHoverSlot = null;

function setDragTargets(active) {
  for (const zone of exhibit.querySelectorAll(".room4 .socket.dropzone")) {
    zone.classList.toggle("drop-active", active);
    if (!active) zone.classList.remove("drag-over");
  }
}

async function dropOnTarget(partCmd, targetEl) {
  if (!partCmd || !targetEl || store.getState().busy) return;
  const targetCmd = targetEl.dataset.act;
  if (!targetCmd) return;
  if (await visit(partCmd, { silent: true })) {
    await visit(targetCmd);
  }
}

exhibit.addEventListener("dragstart", event => {
  const part = event.target.closest(".room4 .micro-part[draggable=true]");
  if (!part) return;

  draggedPart = part.dataset.act;
  part.classList.add("dragging");
  setDragTargets(true);
  event.dataTransfer.setData("text/plain", draggedPart);
  event.dataTransfer.effectAllowed = "move";
});

exhibit.addEventListener("dragover", event => {
  const slot = event.target.closest(".room4 .socket.dropzone");
  if (!draggedPart || !slot) return;
  event.preventDefault();
  if (dragHoverSlot && dragHoverSlot !== slot) {
    dragHoverSlot.classList.remove("drag-over");
  }
  dragHoverSlot = slot;
  slot.classList.add("drag-over");
});

exhibit.addEventListener("dragleave", event => {
  const slot = event.target.closest(".room4 .socket.dropzone");
  if (slot && !slot.contains(event.relatedTarget)) {
    slot.classList.remove("drag-over");
    if (dragHoverSlot === slot) dragHoverSlot = null;
  }
});

exhibit.addEventListener("drop", async event => {
  const slot = event.target.closest(".room4 .socket.dropzone");
  if (!slot || !draggedPart || store.getState().busy) return;

  event.preventDefault();
  const piece = draggedPart;
  draggedPart = null;
  dragHoverSlot = null;
  setDragTargets(false);
  await dropOnTarget(piece, slot);
});

exhibit.addEventListener("dragend", () => {
  draggedPart = null;
  dragHoverSlot = null;
  exhibit.querySelector(".dragging")?.classList.remove("dragging");
  setDragTargets(false);
});

let touchPart = null;
let touchGhost = null;
let touchMoved = false;

exhibit.addEventListener(
  "touchstart",
  event => {
    const part = event.target.closest(".room4 .micro-part[draggable=true]");
    if (!part || event.touches.length !== 1) return;
    touchPart = part;
    touchMoved = false;
  },
  { passive: true },
);

exhibit.addEventListener(
  "touchmove",
  event => {
    if (!touchPart || event.touches.length !== 1) return;
    const touch = event.touches[0];
    if (!touchMoved) {
      touchMoved = true;
      setDragTargets(true);
      touchPart.classList.add("dragging");
      touchGhost = touchPart.cloneNode(true);
      touchGhost.className = "touch-ghost";
      document.body.append(touchGhost);
    }
    event.preventDefault();
    touchGhost.style.left = touch.clientX + "px";
    touchGhost.style.top = touch.clientY + "px";
    const under = document.elementFromPoint(touch.clientX, touch.clientY);
    const slot = under?.closest(".room4 .socket.dropzone");
    if (dragHoverSlot && dragHoverSlot !== slot) {
      dragHoverSlot.classList.remove("drag-over");
    }
    dragHoverSlot = slot || null;
    slot?.classList.add("drag-over");
  },
  { passive: false },
);

exhibit.addEventListener("touchend", async event => {
  if (!touchPart) return;
  const partCmd = touchPart.dataset.act;
  const wasDrag = touchMoved;
  const slot = dragHoverSlot;
  touchPart.classList.remove("dragging");
  touchGhost?.remove();
  touchPart = null;
  touchGhost = null;
  touchMoved = false;
  dragHoverSlot = null;
  setDragTargets(false);
  if (wasDrag && slot) {
    event.preventDefault();
    await dropOnTarget(partCmd, slot);
  }
});

exhibit.addEventListener(
  "error",
  event => {
    const img = event.target;
    if (img.dataset?.fallback) {
      const fallback = img.dataset.fallback;
      delete img.dataset.fallback;
      img.src = fallback;
      const captionEl = img.nextElementSibling;
      const original = captionEl?.textContent?.trim();
      if (!img.alt) img.alt = "Ilustração do equipamento";
      if (captionEl) {
        captionEl.textContent = original
          ? `${original} (ilustração local)`
          : "Ilustração do equipamento · fotografia indisponível";
      }
    }
  },
  true,
);

exhibit.addEventListener("focusin", event => {
  const position = items.indexOf(event.target);
  if (position >= 0 && position !== index) choose(position, false);
});

const ROBOT_DIRS = [
  [-1, 0],
  [0, -1],
  [1, 0],
  [0, 1],
];

const pause = ms => new Promise(resolve => setTimeout(resolve, ms));

async function runRobot(button) {
  const stage = button.closest(".rb-stage");
  const raw = stage?.dataset.plan;
  if (!raw) {
    await visit(button.dataset.act);
    return;
  }

  let plan;
  try {
    plan = JSON.parse(raw);
  } catch {
    await visit(button.dataset.act);
    return;
  }

  if (!plan.queue?.length || reducedMotion()) {
    await visit(button.dataset.act);
    return;
  }

  store.setState({ busy: true });
  stage.classList.add("running");

  try {
    const cellAt = (r, c) =>
      stage.querySelector(`.rb-cell[data-row="${r}"][data-col="${c}"]`);
    const walls = new Set(plan.walls.map(([r, c]) => `${r},${c}`));
    const [goalR, goalC] = plan.goal;

    const bot =
      stage.querySelector(".rb-bot") ||
      Object.assign(document.createElement("img"), {
        className: "rb-bot",
        src: "/assets/web/images/room10.png",
        alt: "",
      });

    for (const cell of stage.querySelectorAll(".rb-cell")) {
      cell.classList.remove("path", "has-bot", "bumped", "crash", "reached");
      cell.querySelector(".rb-dot")?.remove();
      cell.querySelector(".rb-goal-tag")?.remove();
    }

    const goalCell = cellAt(goalR, goalC);
    if (goalCell && !goalCell.querySelector(".rb-dock")) {
      const dock = document.createElement("span");
      dock.className = "rb-dock";
      dock.setAttribute("aria-hidden", "true");
      dock.innerHTML =
        '<svg class="rb-dock-ico" viewBox="0 0 16 16" aria-hidden="true">' +
        '<rect x="2" y="4" width="10" height="8" rx="1.5"/>' +
        '<rect x="12" y="6.2" width="2" height="3.6" rx="0.6"/>' +
        '<rect class="rb-dock-bar" x="4" y="6" width="6" height="4" rx="0.6"/>' +
        "</svg><small>BASE</small>";
      goalCell.append(dock);
    }

    const chips = [...stage.querySelectorAll(".rb-step")];
    for (const chip of chips) chip.classList.remove("active", "done", "fail");

    let [r, c] = plan.start;
    let current = cellAt(r, c);
    if (current) {
      current.classList.add("has-bot");
      current.append(bot);
    }

    await pause(200);

    let stoppedEarly = false;
    for (let i = 0; i < plan.queue.length; i++) {
      const chip = chips[i];
      if (i > 0) {
        chips[i - 1]?.classList.remove("active");
        chips[i - 1]?.classList.add("done");
      }
      chip?.classList.add("active");

      const [dr, dc] = ROBOT_DIRS[plan.queue[i]];
      const nr = r + dr;
      const nc = c + dc;

      if (nr < 0 || nr >= 4 || nc < 0 || nc >= 4) {
        current?.classList.add("bumped");
        chip?.classList.remove("active");
        chip?.classList.add("fail");
        stoppedEarly = true;
        await pause(480);
        break;
      }

      if (walls.has(`${nr},${nc}`)) {
        current?.classList.add("bumped");
        cellAt(nr, nc)?.classList.add("crash");
        chip?.classList.remove("active");
        chip?.classList.add("fail");
        stoppedEarly = true;
        await pause(480);
        break;
      }

      if (current) {
        current.classList.remove("has-bot");
        if (!(r === goalR && c === goalC)) {
          current.classList.add("path");
          if (!current.querySelector(".rb-dot")) {
            const dot = document.createElement("span");
            dot.className = "rb-dot";
            dot.setAttribute("aria-hidden", "true");
            current.append(dot);
          }
        }
      }

      r = nr;
      c = nc;
      current = cellAt(r, c);
      if (current) {
        current.querySelector(".rb-dot")?.remove();
        current.classList.remove("path");
        current.classList.add("has-bot");
        current.append(bot);
      }

      if (r === goalR && c === goalC) {
        current?.querySelector(".rb-dock")?.remove();
        if (current && !current.querySelector(".rb-goal-tag")) {
          const tag = document.createElement("span");
          tag.className = "rb-goal-tag";
          tag.setAttribute("aria-hidden", "true");
          current.append(tag);
        }
        current?.classList.add("reached");
        chip?.classList.remove("active");
        chip?.classList.add("done");
        stoppedEarly = true;
        await pause(620);
        break;
      }

      await pause(300);
    }

    if (!stoppedEarly) {
      chips.at(-1)?.classList.remove("active");
      chips.at(-1)?.classList.add("done");
      await pause(420);
    }
  } finally {
    stage.classList.remove("running");
    store.setState({ busy: false });
  }

  await visit(button.dataset.act);
}

/**
 * Envia um evento analítico avulso usando a camada MuseumApi.
 * @param {string} eventType Categoria padronizada do evento.
 * @param {Record<string, unknown>} [metadata={}] Dados extras do evento.
 */
function trackEvent(eventType, metadata = {}) {
  const { page } = store.getState();
  if (!page) return;
  MuseumApi.trackInteraction({
    event_type: eventType,
    screen: page,
    action_command: eventType,
    metadata,
  });
}

exhibit.addEventListener("click", event => {
  const button = event.target.closest("button");
  if (!button) return;

  const isBusy = store.getState().busy;

  if (button.dataset.print) {
    const visitorName = exhibit.querySelector("#visitor-name")?.value?.trim() || "";
    trackEvent("certificate_print", { has_custom_name: Boolean(visitorName) });
    window.print();
  } else if (button.dataset.voice) {
    const nextSpeech = !store.getState().speechOn;

    try {
      localStorage.setItem("museu-voz", nextSpeech ? "sim" : "não");
    } catch {}

    store.setState({ speechOn: nextSpeech });
    choose(items.indexOf(button), false);
    trackEvent("voice_toggle", { enabled: nextSpeech });
    narrate();
  } else if (button.matches(".rb-run") && !isBusy) {
    runRobot(button);
  } else if (button.matches(".shrink-fuse-btn") && !isBusy) {
    runShrinkFuse(button);
  } else if (
    button.matches('.eniac-panel[data-panel="4"]') &&
    button.closest('.patchbay[data-step="6"]') &&
    !isBusy
  ) {
    runEniac(button);
  } else if (button.dataset.act !== undefined) {
    visit(button.dataset.act);
  }
});

gear.onclick = () => visit("settings");
brandHome?.addEventListener("click", () => {
  const { page, busy } = store.getState();
  if (!busy && page && !["home", "map", "reset"].includes(page)) {
    visit("map");
  }
});

const move = delta => {
  if (!store.getState().busy) choose(index + delta);
};

const use = () => {
  if (!store.getState().busy) items[index]?.click();
};

document.querySelector("#prev").onclick = () => move(-1);
document.querySelector("#next").onclick = () => move(1);
document.querySelector("#use").onclick = use;

window.addEventListener("keydown", event => {
  if (event.altKey || event.metaKey || event.ctrlKey) return;
  if (event.target.matches("input, textarea")) return;

  if (event.key === "Escape") {
    const { page, busy } = store.getState();
    if (busy) return;
    const backMap = {
      settings: "return",
      guide: "resume",
      reset: "cancel",
      intro: "map",
      game: "map",
      result: "map",
      learn: "map",
    };
    const backCmd = backMap[page];
    if (backCmd) {
      event.preventDefault();
      visit(backCmd);
    }
    return;
  }

  if (
    ["ArrowUp", "ArrowDown"].includes(event.key) &&
    items[index]?.matches(".punch")
  ) {
    event.preventDefault();

    const punches = items.filter(item => item.matches(".punch"));
    const rowStep = event.key === "ArrowUp" ? -6 : 6;
    const punchIndex = punches.indexOf(items[index]);
    choose(items.indexOf(punches[(punchIndex + rowStep + 30) % 30]));
    return;
  }

  if (!["ArrowLeft", "ArrowRight", " ", "a", "A"].includes(event.key)) return;
  if (event.key === " " && event.target.closest("header button")) return;

  event.preventDefault();
  if (event.repeat) return;

  if ([" ", "a", "A"].includes(event.key)) {
    use();
  } else {
    move(event.key === "ArrowLeft" ? -1 : 1);
  }
});

let held = [false, false, false];
let scanning = false;

function hasGamepad() {
  try {
    return Array.from(navigator.getGamepads?.() || []).some(Boolean);
  } catch {
    return false;
  }
}

function scan() {
  try {
    const pad = Array.from(navigator.getGamepads?.() || []).find(Boolean);

    if (!pad) {
      held = [false, false, false];
      scanning = false;
      return;
    }

    const down = [
      pad.buttons[14]?.pressed || pad.axes[0] < -0.65,
      pad.buttons[15]?.pressed || pad.axes[0] > 0.65,
      pad.buttons[0]?.pressed,
    ];

    down.forEach((on, i) => {
      if (on && !held[i]) {
        i === 2 ? use() : move(i === 0 ? -1 : 1);
      }
    });

    held = down;
  } catch {
    scanning = false;
    return;
  }

  requestAnimationFrame(scan);
}

function startScan() {
  if (scanning || !hasGamepad()) return;
  scanning = true;
  requestAnimationFrame(scan);
}

window.addEventListener("gamepadconnected", startScan);
window.addEventListener("gamepaddisconnected", () => {
  if (!hasGamepad()) {
    held = [false, false, false];
    scanning = false;
  }
});

visit("");
startScan();
