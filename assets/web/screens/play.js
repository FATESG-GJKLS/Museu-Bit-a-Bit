/**
 * @fileoverview Controlador principal das telas do Museu Bit a Bit.
 * Orquestra o estado reativo (MuseumStore), chamadas HTTP (MuseumApi),
 * acessibilidade por teclado/toque/gamepad e animações das oficinas.
 */

const exhibit = document.querySelector("#exhibit");
const notice = document.querySelector("#notice");
const selected = document.querySelector("#selection");
const backBtn = document.querySelector("#back");
const soundToggle = document.querySelector("#sound-toggle");
const gear = document.querySelector("#gear");

const BACK_MAP = Object.freeze({
  settings: "return",
  guide: "resume",
  reset: "cancel",
  intro: "map",
  game: "map",
  result: "map",
  learn: "map",
  complete: "map",
});
const brandHome = document.querySelector("#brand-home");
const loadingBar = document.querySelector("#loading-bar");

/** @type {HTMLElement[]} */
let items = [];
let index = 0;
/** @type {number|null} */
let loadingTimer = null;

const hasVoice = "speechSynthesis" in window;
const audio = window.MuseumAudio;
let initialSpeech = false;
let initialMusic = true;
let initialSfx = true;

try {
  initialSpeech = localStorage.getItem("museu-voz") === "sim";
  initialMusic = localStorage.getItem("museu-musica") !== "não";
  initialSfx = localStorage.getItem("museu-sons") !== "não";
} catch {}

audio?.setMusicEnabled(initialMusic);
audio?.setSfxEnabled(initialSfx);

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
  musicOn: initialMusic,
  sfxOn: initialSfx,
  selection: "",
  notice: "",
});

store.subscribeKey("page", currentPage => {
  document.documentElement.dataset.page = currentPage;
  gear.hidden = !["home", "map", "intro", "learn", "complete"].includes(currentPage);
  if (backBtn) backBtn.disabled = !BACK_MAP[currentPage];
  if (currentPage === "guide") audio?.startGuideTalk();
  else audio?.stopGuideTalk();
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

function syncSoundControls() {
  const { musicOn, sfxOn } = store.getState();
  const anyOn = Boolean(musicOn || sfxOn);

  if (soundToggle) {
    soundToggle.hidden = !audio?.supported;
    soundToggle.classList.toggle("muted", !anyOn);
    soundToggle.setAttribute("aria-pressed", anyOn ? "true" : "false");
    soundToggle.setAttribute("aria-label", anyOn ? "Silenciar som" : "Ativar som");
    soundToggle.title = anyOn
      ? "Som ligado (clique para silenciar)"
      : "Som silenciado (clique para ativar)";
  }

  const musicButton = exhibit.querySelector("[data-music]");
  if (musicButton && audio?.supported) {
    musicButton.textContent = (musicOn ? "✓ " : "") + "Música de fundo · " + (musicOn ? "ligada" : "desligada");
    musicButton.setAttribute("aria-pressed", musicOn ? "true" : "false");
    musicButton.classList.toggle("toggle-on", Boolean(musicOn));
  }

  const sfxButton = exhibit.querySelector("[data-sfx]");
  if (sfxButton && audio?.supported) {
    sfxButton.textContent = (sfxOn ? "✓ " : "") + "Efeitos sonoros · " + (sfxOn ? "ligados" : "desligados");
    sfxButton.setAttribute("aria-pressed", sfxOn ? "true" : "false");
    sfxButton.classList.toggle("toggle-on", Boolean(sfxOn));
  }
}

store.subscribeKey("musicOn", enabled => {
  audio?.setMusicEnabled(Boolean(enabled));
  syncSoundControls();
});

store.subscribeKey("sfxOn", enabled => {
  audio?.setSfxEnabled(Boolean(enabled));
  syncSoundControls();
});

syncSoundControls();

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
  audio?.setDucking(false);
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
  voice.onstart = () => audio?.setDucking(true);
  voice.onend = () => audio?.setDucking(false);
  voice.onerror = event => {
    audio?.setDucking(false);
    if (!["interrupted", "canceled"].includes(event.error)) {
      store.setState({
        notice: "Voz indisponível neste navegador. O texto completo está na tela.",
      });
    }
  };
  audio?.setDucking(true);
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
    audio?.playEniacExecute();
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
    audio?.playChipFuse();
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

function playVisitSound(command, prev, data) {
  if (!audio || !command) return;

  if (command === "talk" && data.page === "guide") {
    return;
  }

  if (command === "stamp") {
    if (data.page === "complete") audio.playCompleteFanfare();
    else audio.playStamp();
    return;
  }

  if (command.startsWith("room/")) {
    if (data.page === "map") audio.playLocked();
    else audio.playDoorOpen();
    return;
  }

  if (prev.page === "game" && data.page === "result") {
    audio.playChallengeComplete();
    return;
  }

  if (command.startsWith("pick/") && data.page === "game") {
    if (exhibit.querySelector(".hint.mistake")) {
      audio.playMistake();
      return;
    }

    const pickIdx = Number(command.split("/")[1]);
    switch (prev.room) {
      case "room1":
        audio.playLoomPunch();
        return;
      case "room2": {
        const board = exhibit.querySelector(".patchbay");
        const newStep = Number(board?.dataset.step);
        const newKnob = Number(board?.dataset.knob);
        if (prev.eniac) {
          if (prev.eniac.step === 0 && newStep === 1) {
            audio.playEniacTube();
          } else if (newKnob !== prev.eniac.knob) {
            audio.playEniacKnob(newKnob);
          } else if (newStep === 3 || newStep === 5) {
            audio.playEniacCable(false);
          } else if (newStep === 4 || newStep === 6) {
            audio.playEniacCable(true);
          } else {
            audio.playClick();
          }
          return;
        }
        break;
      }
      case "room3": {
        const lab = exhibit.querySelector(".shrink-lab");
        const newSwapped = Number(lab?.dataset.swapped);
        const newEtched = Number(lab?.dataset.etched);
        if (prev.shrink && newSwapped > prev.shrink.swapped) {
          audio.playShrinkSwap();
        } else if (prev.shrink && newEtched > prev.shrink.etched) {
          audio.playWaferEtch();
        } else {
          audio.playSuccess();
        }
        return;
      }
      case "room8": {
        if (pickIdx === 8) {
          audio.playSuccess();
        } else {
          const isOn = Boolean(exhibit.querySelector(`[data-act="${command}"] .br-switch.on`));
          audio.playSwitchToggle(isOn);
        }
        return;
      }
      case "room9":
        if (prev.hadPfRun) audio.playCpuStep();
        else audio.playTapeLoad();
        return;
      case "room4":
        if (pickIdx >= 4) audio.playMicroSnap();
        else audio.playClick();
        return;
      case "room6":
        if (exhibit.querySelector(`.testlink[data-act="${command}"]`)) audio.playSuccess();
        else audio.playCableRotate();
        return;
      case "room5":
        if (!prev.hadUrnaKeypad) audio.playSuccess();
        else if (pickIdx === 10) audio.playUrnaKey("corrige");
        else if (pickIdx === 11) audio.playUrnaConfirm();
        else if (pickIdx === 12) audio.playUrnaKey("branco");
        else audio.playUrnaKey("digit");
        return;
      case "room7":
        audio.playPhoneCheck(prev.phoneTested);
        return;
      case "room10":
        audio.playRobotCmd();
        return;
      default:
        break;
    }
    audio.playClick();
    return;
  }

  audio.playClick();
}

let confettiRaf = null;
let confettiCleanup = null;

function clearConfetti() {
  if (confettiRaf !== null) {
    cancelAnimationFrame(confettiRaf);
    confettiRaf = null;
  }
  if (confettiCleanup) {
    confettiCleanup();
    confettiCleanup = null;
  }
  document.querySelector(".confetti-layer")?.remove();
}

function launchCertificateConfetti() {
  if (reducedMotion()) return;
  clearConfetti();

  const canvas = document.createElement("canvas");
  canvas.className = "confetti-layer";
  canvas.setAttribute("aria-hidden", "true");
  document.body.append(canvas);

  const ctx = canvas.getContext("2d");
  if (!ctx) {
    canvas.remove();
    return;
  }

  let vw = window.innerWidth;
  let vh = window.innerHeight;
  const resize = () => {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    vw = window.innerWidth;
    vh = window.innerHeight;
    canvas.width = Math.round(vw * dpr);
    canvas.height = Math.round(vh * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  };
  resize();
  window.addEventListener("resize", resize);
  confettiCleanup = () => window.removeEventListener("resize", resize);

  const colors = ["#f3ad66", "#18996e", "#e05a36", "#3a7bd5", "#f7d060", "#ff8fa3"];
  const particles = [];

  const addTopPiece = (yOffset = 0) => {
    const isCircle = Math.random() < 0.22;
    const w = 7 + Math.random() * 5;
    particles.push({
      x: Math.random() * vw,
      y: -14 - yOffset,
      vx: (Math.random() - 0.5) * 90,
      vy: 140 + Math.random() * 190,
      gravity: 270 + Math.random() * 130,
      drag: 0.992,
      w,
      h: isCircle ? w : 10 + Math.random() * 6,
      circle: isCircle,
      color: colors[Math.floor(Math.random() * colors.length)],
      angle: Math.random() * Math.PI * 2,
      spin: (Math.random() - 0.5) * 8,
      tilt: Math.random() * Math.PI * 2,
      tiltSpeed: 4 + Math.random() * 6,
      wobble: Math.random() * Math.PI * 2,
      wobbleSpeed: 3 + Math.random() * 3.5,
      wobbleAmp: 22 + Math.random() * 38,
    });
  };

  const addSideBurst = (side, count) => {
    // side: -1 = borda esquerda disparando para a direita; +1 = borda direita para a esquerda.
    const dir = -side;
    const baseSpeed = Math.max(480, Math.min(920, vw * 0.72));
    for (let i = 0; i < count; i++) {
      const spread = (Math.random() * 0.78 + 0.14); // ângulo entre ~8° e ~53° acima da horizontal
      const speed = baseSpeed * (0.58 + Math.random() * 0.55);
      const isCircle = Math.random() < 0.2;
      const w = 7 + Math.random() * 5;
      particles.push({
        x: side < 0 ? -8 : vw + 8,
        y: vh * (0.48 + Math.random() * 0.34),
        vx: dir * Math.cos(spread) * speed,
        vy: -Math.sin(spread) * speed - (110 + Math.random() * 140),
        gravity: 680 + Math.random() * 180,
        drag: 0.976,
        w,
        h: isCircle ? w : 10 + Math.random() * 7,
        circle: isCircle,
        color: colors[Math.floor(Math.random() * colors.length)],
        angle: Math.random() * Math.PI * 2,
        spin: (Math.random() - 0.5) * 11,
        tilt: Math.random() * Math.PI * 2,
        tiltSpeed: 5 + Math.random() * 7,
        wobble: Math.random() * Math.PI * 2,
        wobbleSpeed: 3.5 + Math.random() * 3.5,
        wobbleAmp: 18 + Math.random() * 32,
      });
    }
  };

  // Rajada inicial: topo + canhões laterais esquerdo e direito.
  for (let i = 0; i < 48; i++) addTopPiece(Math.random() * 140);
  addSideBurst(-1, 34);
  addSideBurst(1, 34);

  let secondBurstDone = false;
  let topEmitAcc = 0;
  const startTime = performance.now();
  let lastTime = startTime;
  const TOTAL_MS = 3200;
  const FADE_START_MS = 2350;

  const frame = now => {
    const elapsed = now - startTime;
    const dt = Math.min(0.05, (now - lastTime) / 1000);
    lastTime = now;

    if (elapsed >= TOTAL_MS) {
      clearConfetti();
      return;
    }

    // Segundo disparo lateral suave e queda contínua no 1º segundo para volume natural.
    if (!secondBurstDone && elapsed >= 300) {
      secondBurstDone = true;
      addSideBurst(-1, 18);
      addSideBurst(1, 18);
    }
    if (elapsed < 950) {
      topEmitAcc += dt * 36;
      while (topEmitAcc >= 1) {
        addTopPiece(0);
        topEmitAcc -= 1;
      }
    }

    ctx.clearRect(0, 0, vw, vh);
    const globalAlpha =
      elapsed <= FADE_START_MS
        ? 1
        : Math.max(0, 1 - (elapsed - FADE_START_MS) / (TOTAL_MS - FADE_START_MS));
    ctx.globalAlpha = globalAlpha;

    const dragFactor = dt * 60;
    for (const p of particles) {
      const damping = Math.pow(p.drag, dragFactor);
      p.vx *= damping;
      p.vy = Math.min(p.vy * damping + p.gravity * dt, 420);
      p.wobble += p.wobbleSpeed * dt;
      p.x += (p.vx + Math.sin(p.wobble) * p.wobbleAmp) * dt;
      p.y += p.vy * dt;
      p.angle += p.spin * dt;
      p.tilt += p.tiltSpeed * dt;

      if (p.y > vh + 30 || p.x < -60 || p.x > vw + 60) continue;

      ctx.save();
      ctx.translate(p.x, p.y);
      ctx.rotate(p.angle);
      ctx.scale(1, Math.max(0.18, Math.abs(Math.cos(p.tilt))));
      ctx.fillStyle = p.color;
      if (p.circle) {
        ctx.beginPath();
        ctx.arc(0, 0, p.w * 0.5, 0, Math.PI * 2);
        ctx.fill();
      } else {
        ctx.fillRect(-p.w * 0.5, -p.h * 0.5, p.w, p.h);
      }
      ctx.restore();
    }

    confettiRaf = requestAnimationFrame(frame);
  };

  confettiRaf = requestAnimationFrame(frame);
}

/**
 * Envia um comando à API do museu, atualiza o estado reativo e renderiza a tela resultante.
 * @param {string} command Comando de navegação ou jogada.
 * @param {{ silent?: boolean, soundHandled?: boolean }} [options]
 * @returns {Promise<boolean|undefined>}
 */
async function visit(command, { silent = false, soundHandled = false } = {}) {
  if (store.getState().busy) return;

  const prevPage = store.getState().page;
  const oldStage = exhibit.querySelector(".lcd");
  const prevRoom = oldStage
    ? [...oldStage.classList].find(cls => /^room\d+$/.test(cls)) || ""
    : "";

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

  const prevCtx = {
    page: prevPage,
    room: prevRoom,
    eniac: prevEniac,
    shrink: prevShrink,
    hadPfRun: Boolean(oldStage?.querySelector(".pf-run-btn")),
    hadUrnaKeypad: Boolean(oldStage?.querySelector(".keypad")),
    phoneTested: oldStage ? oldStage.querySelectorAll(".chip.tested").length : 0,
  };

  store.setState({ busy: true, loading: true, error: "", lastCommand: command });

  try {
    const data = await MuseumApi.sendVisitCommand(command);
    const changed = store.getState().page !== data.page;

    const resetSpeech = command === "erase" && data.page === "home";
    if (resetSpeech) {
      try {
        localStorage.removeItem("museu-voz");
        localStorage.removeItem("museu-nome");
        localStorage.removeItem("museu-musica");
        localStorage.removeItem("museu-sons");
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
      ...(resetSpeech ? { speechOn: false, musicOn: true, sfxOn: true } : {}),
    });

    const currentPage = store.getState().page;
    exhibit.innerHTML = data.html;

    if (!silent) {
      if (!soundHandled) {
        playVisitSound(command, prevCtx, data);
      } else if (prevCtx.page === "game" && data.page === "result") {
        audio?.playChallengeComplete();
      }
    }

    if (currentPage === "complete") {
      if (changed) launchCertificateConfetti();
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
    } else {
      clearConfetti();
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

    const { speechOn: voiceOn, musicOn, sfxOn } = store.getState();
    const voice = document.createElement("button");
    voice.dataset.voice = "true";
    voice.className = voiceOn ? "toggle-btn toggle-on" : "toggle-btn";
    voice.setAttribute("aria-pressed", voiceOn ? "true" : "false");
    voice.textContent = hasVoice
      ? (voiceOn ? "✓ " : "") + "Narração · " + (voiceOn ? "ligada" : "desligada")
      : "Narração indisponível";
    voice.disabled = !hasVoice;

    const musicBtn = document.createElement("button");
    musicBtn.dataset.music = "true";
    musicBtn.className = musicOn ? "toggle-btn toggle-on" : "toggle-btn";
    musicBtn.setAttribute("aria-pressed", musicOn ? "true" : "false");
    musicBtn.textContent = audio?.supported
      ? (musicOn ? "✓ " : "") + "Música de fundo · " + (musicOn ? "ligada" : "desligada")
      : "Música indisponível";
    musicBtn.disabled = !audio?.supported;

    const sfxBtn = document.createElement("button");
    sfxBtn.dataset.sfx = "true";
    sfxBtn.className = sfxOn ? "toggle-btn toggle-on" : "toggle-btn";
    sfxBtn.setAttribute("aria-pressed", sfxOn ? "true" : "false");
    sfxBtn.textContent = audio?.supported
      ? (sfxOn ? "✓ " : "") + "Efeitos sonoros · " + (sfxOn ? "ligados" : "desligados")
      : "Efeitos sonoros indisponíveis";
    sfxBtn.disabled = !audio?.supported;

    if (currentPage === "settings") {
      exhibit.querySelector(".accessbox .choices").append(voice, musicBtn, sfxBtn);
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

  if (!plan.queue?.length) {
    await visit(button.dataset.act);
    return;
  }

  store.setState({ busy: true });
  stage.classList.add("running");
  let robotSoundHandled = false;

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
        audio?.playRobotBump();
        stoppedEarly = true;
        robotSoundHandled = true;
        await pause(480);
        break;
      }

      if (walls.has(`${nr},${nc}`)) {
        current?.classList.add("bumped");
        cellAt(nr, nc)?.classList.add("crash");
        chip?.classList.remove("active");
        chip?.classList.add("fail");
        audio?.playRobotBump();
        stoppedEarly = true;
        robotSoundHandled = true;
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
        audio?.playRobotDock();
        stoppedEarly = true;
        robotSoundHandled = true;
        await pause(620);
        break;
      }

      audio?.playRobotStep(i);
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

  await visit(button.dataset.act, { soundHandled: robotSoundHandled });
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

async function runStampAnimation(button) {
  const roomNum = Number(button.dataset.stampRoom || 0);
  if (!roomNum || reducedMotion()) {
    await visit("stamp");
    return;
  }

  const era = button.dataset.stampEra || "";
  const gameTitle = button.dataset.stampGame || "Oficina concluída";
  const artUrl = button.dataset.stampArt || "";
  const alreadyStamped = button.dataset.stampAlready === "1";
  const nextTotal = Number(button.dataset.stampNextTotal || 0);
  const total = Number(button.dataset.stampTotal || 10);
  const isFinal = !alreadyStamped && nextTotal >= total;

  store.setState({ busy: true });

  const stage = document.createElement("div");
  stage.className = "stamp-stage";
  stage.setAttribute("role", "status");
  stage.setAttribute("aria-live", "polite");

  const card = document.createElement("div");
  card.className = "stamp-card";

  const head = document.createElement("div");
  head.className = "stamp-card-head";
  const roomLabel = document.createElement("span");
  roomLabel.textContent = `Sala ${String(roomNum).padStart(2, "0")}${era ? " · " + era : ""}`;
  const countPill = document.createElement("span");
  countPill.className = "stamp-card-count";
  countPill.textContent = `Selo ${nextTotal}/${total}`;
  head.append(roomLabel, countPill);

  const artWrap = document.createElement("div");
  artWrap.className = "stamp-card-art-wrap";
  const artBox = document.createElement("div");
  artBox.className = "stamp-card-art";
  const ring = document.createElement("span");
  ring.className = "stamp-ring";
  ring.setAttribute("aria-hidden", "true");
  const sparks = document.createElement("span");
  sparks.className = "stamp-sparks";
  sparks.setAttribute("aria-hidden", "true");
  for (let i = 0; i < 8; i++) {
    sparks.append(document.createElement("i"));
  }
  if (artUrl) {
    const img = document.createElement("img");
    img.src = artUrl;
    img.alt = "";
    artBox.append(img);
  }
  artWrap.append(artBox, ring, sparks);

  const heading = document.createElement("h2");
  heading.textContent = gameTitle;
  const sub = document.createElement("p");
  sub.className = "stamp-card-sub";
  sub.textContent = isFinal
    ? "Último selo conquistado! Passaporte completo."
    : alreadyStamped
      ? "Selo confirmado no seu passaporte."
      : "Selo registrado no seu passaporte.";

  const mark = document.createElement("div");
  mark.className = "stamp-ink-mark";
  mark.textContent = "✓ CARIMBADO";

  card.append(head, artWrap, heading, sub, mark);
  stage.append(card);
  document.body.append(stage);

  try {
    await pause(190);
    card.classList.add("stamped");
    await pause(110);
    card.classList.add("impact");
    if (isFinal) audio?.playCompleteFanfare();
    else audio?.playStamp();
    await pause(760);
    stage.classList.add("leaving");
    await pause(210);
  } finally {
    stage.remove();
    store.setState({ busy: false });
  }

  const ok = await visit("stamp", { soundHandled: true });
  if (ok && store.getState().page === "map") {
    const badgeEl = exhibit.querySelector(`.seallist li.badgeitem:nth-child(${roomNum})`);
    const doorEl = exhibit.querySelector(`.corridor [data-act="room/${roomNum - 1}"]`);
    triggerClass(badgeEl, "just-stamped", 1800);
    triggerClass(doorEl, "just-earned", 1200);
  }
}

/**
 * Anima a porta do corredor se abrindo com o som real de porta antes de entrar na sala.
 * @param {HTMLButtonElement} button
 */
async function runDoorOpenAnimation(button) {
  const cmd = button.dataset.act;
  if (!cmd) return;
  if (button.classList.contains("locked")) {
    await visit(cmd);
    return;
  }

  const doorIdx = items.indexOf(button);
  const prevDoor = exhibit.querySelector(".corridor .station.chosen");
  const needsWalk = prevDoor && prevDoor !== button;

  store.setState({ busy: true });
  if (doorIdx >= 0) choose(doorIdx, false);
  if (needsWalk && !reducedMotion()) {
    await pause(210);
  }

  const runner = exhibit.querySelector(".walkmap .runner");
  button.classList.add("door-opening");
  runner?.classList.add("entering");
  audio?.unlock();
  audio?.playDoorOpen();

  try {
    await pause(reducedMotion() ? 320 : 740);
  } finally {
    button.classList.remove("door-opening");
    runner?.classList.remove("entering");
    store.setState({ busy: false });
  }

  await visit(cmd, { soundHandled: true });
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
  } else if (button.dataset.music) {
    audio?.unlock();
    const nextMusic = !store.getState().musicOn;

    try {
      localStorage.setItem("museu-musica", nextMusic ? "sim" : "não");
    } catch {}

    store.setState({ musicOn: nextMusic });
    choose(items.indexOf(button), false);
    trackEvent("setting_toggle", { setting: "music", enabled: nextMusic });
    audio?.playClick();
  } else if (button.dataset.sfx) {
    audio?.unlock();
    const nextSfx = !store.getState().sfxOn;

    try {
      localStorage.setItem("museu-sons", nextSfx ? "sim" : "não");
    } catch {}

    store.setState({ sfxOn: nextSfx });
    choose(items.indexOf(button), false);
    trackEvent("setting_toggle", { setting: "sfx", enabled: nextSfx });
    if (nextSfx) audio?.playClick();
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
  } else if (button.matches('.corridor .station[data-act^="room/"]') && !isBusy) {
    runDoorOpenAnimation(button);
  } else if (button.dataset.act === "stamp" && !isBusy) {
    runStampAnimation(button);
  } else if (button.dataset.act !== undefined) {
    visit(button.dataset.act);
  }
});

soundToggle?.addEventListener("click", () => {
  audio?.unlock();
  const { musicOn, sfxOn } = store.getState();
  const next = !(musicOn || sfxOn);
  try {
    localStorage.setItem("museu-musica", next ? "sim" : "não");
    localStorage.setItem("museu-sons", next ? "sim" : "não");
  } catch {}
  store.setState({ musicOn: next, sfxOn: next });
  trackEvent("setting_toggle", { setting: "audio_master", enabled: next });
  if (next) audio?.playClick();
});

function goBack() {
  const { page, busy } = store.getState();
  if (busy) return false;
  const backCmd = BACK_MAP[page];
  if (!backCmd) return false;
  visit(backCmd);
  return true;
}

backBtn?.addEventListener("click", goBack);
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
    if (goBack()) event.preventDefault();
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
