const exhibit = document.querySelector("#exhibit");
const notice = document.querySelector("#notice");
const selected = document.querySelector("#selection");

let items = [];
let index = 0;
let busy = false;
let page = "";
let speechOn = false;

const hasVoice = "speechSynthesis" in window;

try {
  speechOn = localStorage.getItem("museu-voz") === "sim";
} catch {}

function choose(position, focus = true, snap = true) {
  if (!items.length) return;

  items[index]?.classList.remove("chosen");
  index = (position + items.length) % items.length;

  const item = items[index];
  item.classList.add("chosen");

  if (snap) hallway.snap(item);
  drawCables();

  selected.textContent = item.getAttribute("aria-label") || item.textContent;

  if (focus) {
    item.focus({ preventScroll: true });

    const rect = item.getBoundingClientRect();
    if (rect.top < 0 || rect.bottom > innerHeight - 75) {
      item.scrollIntoView({ block: "center", behavior: "instant" });
    }
  }
}

function narrate(changed = true) {
  if (!hasVoice) return;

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
      notice.textContent =
        "Voz indisponível neste navegador. O texto completo está na tela.";
    }
  };
  speechSynthesis.speak(voice);
}

async function visit(command) {
  if (busy) return;

  busy = true;
  exhibit.setAttribute("aria-busy", "true");

  try {
    const response = await fetch("/visit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(command),
    });

    if (!response.ok) throw Error();

    const data = await response.json();
    const changed = page !== data.page;
    page = data.page;
    document.documentElement.dataset.page = data.page;
    document.documentElement.dataset.era = data.era;

    if (command === "erase" && data.page === "home") {
      speechOn = false;
      try {
        localStorage.removeItem("museu-voz");
        localStorage.removeItem("museu-nome");
      } catch {}
    }

    exhibit.innerHTML = data.html;

    if (page === "complete") {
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

    for (const key of ["large", "contrast", "quiet"]) {
      document.documentElement.classList.toggle(key, data[key]);
    }

    if (command.startsWith("pick/") && !data.quiet) {
      const stage = exhibit.querySelector(".lcd");
      if (stage && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
        stage.animate(
          [{ transform: "translateY(2px)" }, { transform: "none" }],
          { duration: 220 },
        );
      }
    }

    const voice = document.createElement("button");
    voice.dataset.voice = "true";
    voice.textContent = hasVoice
      ? "Narração · " + (speechOn ? "ligada" : "desligada")
      : "Narração indisponível";
    voice.disabled = !hasVoice;

    if (page === "settings") {
      exhibit.querySelector(".accessbox .choices").append(voice);
    }

    gear.hidden = !["home", "map", "intro", "learn", "complete"].includes(page);
    items = [...exhibit.querySelectorAll("button:not(:disabled),a[href]")];
    index = 0;

    let target = items.findIndex(item => item.dataset.act === data.focus);
    if (page === "learn" && changed) {
      target = items.findIndex(item => item.dataset.act === "stamp");
    }

    choose(Math.max(0, target), false);
    if (changed) window.scrollTo(0, 0);
    if (command) items[index]?.focus({ preventScroll: true });

    notice.textContent = "";
    narrate(changed);
    return true;
  } catch {
    notice.textContent =
      "Conexão interrompida. Reabra o iniciador e atualize a página para continuar.";
  } finally {
    busy = false;
    exhibit.setAttribute("aria-busy", "false");
  }
}

let draggedPart = null;
let dragHoverSlot = null;

function setDragTargets(active) {
  for (const zone of exhibit.querySelectorAll(".room4 .socket.dropzone, .room10 .ai-core")) {
    zone.classList.toggle("drop-active", active);
    if (!active) zone.classList.remove("drag-over");
  }
}

async function dropOnTarget(partCmd, targetEl) {
  if (!partCmd || !targetEl || busy) return;
  let targetCmd = targetEl.dataset.act;
  if (!targetCmd) {
    targetCmd = targetEl.querySelector(".ai-drop-btn")?.dataset.act;
  }
  if (!targetCmd) return;
  if (await visit(partCmd)) {
    await visit(targetCmd);
  }
}

exhibit.addEventListener("dragstart", event => {
  const part = event.target.closest(".room4 .micro-part[draggable=true], .room10 .ai-task[draggable=true]");
  if (!part) return;

  draggedPart = part.dataset.act;
  part.classList.add("dragging");
  setDragTargets(true);
  event.dataTransfer.setData("text/plain", draggedPart);
  event.dataTransfer.effectAllowed = "move";
});

exhibit.addEventListener("dragover", event => {
  const slot = event.target.closest(".room4 .socket.dropzone, .room10 .ai-core");
  if (!draggedPart || !slot) return;
  event.preventDefault();
  if (dragHoverSlot && dragHoverSlot !== slot) {
    dragHoverSlot.classList.remove("drag-over");
  }
  dragHoverSlot = slot;
  slot.classList.add("drag-over");
});

exhibit.addEventListener("dragleave", event => {
  const slot = event.target.closest(".room4 .socket.dropzone, .room10 .ai-core");
  if (slot && !slot.contains(event.relatedTarget)) {
    slot.classList.remove("drag-over");
    if (dragHoverSlot === slot) dragHoverSlot = null;
  }
});

exhibit.addEventListener("drop", async event => {
  const slot = event.target.closest(".room4 .socket.dropzone, .room10 .ai-core");
  if (!slot || !draggedPart || busy) return;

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
    const part = event.target.closest(".room4 .micro-part[draggable=true], .room10 .ai-task[draggable=true]");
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
    const slot = under?.closest(".room4 .socket.dropzone, .room10 .ai-core");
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
      img.alt = "Ilustração do equipamento";
      img.nextElementSibling.textContent =
        "Ilustração do equipamento · fotografia indisponível";
    }
  },
  true,
);

exhibit.addEventListener("focusin", event => {
  const position = items.indexOf(event.target);
  if (position >= 0 && position !== index) choose(position, false);
});

exhibit.addEventListener("click", event => {
  const button = event.target.closest("button");
  if (!button) return;

  if (button.dataset.print) {
    window.print();
  } else if (button.dataset.voice) {
    speechOn = !speechOn;

    try {
      localStorage.setItem("museu-voz", speechOn ? "sim" : "não");
    } catch {}

    button.textContent = "Narração · " + (speechOn ? "ligada" : "desligada");
    choose(items.indexOf(button), false);
    narrate();
  } else {
    visit(button.dataset.act);
  }
});

const gear = document.querySelector("#gear");
gear.onclick = () => visit("settings");

const move = delta => {
  if (!busy) choose(index + delta);
};

const use = () => {
  if (!busy) items[index]?.click();
};

document.querySelector("#prev").onclick = () => move(-1);
document.querySelector("#next").onclick = () => move(1);
document.querySelector("#use").onclick = use;

window.addEventListener("keydown", event => {
  if (event.altKey || event.metaKey || event.ctrlKey) return;
  if (event.target.matches("input, textarea")) return;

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

function scan() {
  try {
    const pad = Array.from(navigator.getGamepads?.() || []).find(Boolean);

    if (pad) {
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
    } else {
      held = [false, false, false];
    }
  } catch {
    return;
  }

  requestAnimationFrame(scan);
}

visit("");
scan();
