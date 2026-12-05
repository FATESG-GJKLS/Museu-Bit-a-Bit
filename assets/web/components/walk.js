/**
 * @fileoverview Componentes visuais de movimentação do visitante (corredor e ENIAC)
 * e desenho dinâmico dos cabos curvos em SVG.
 */

/** Controlador do visitante no corredor principal das 10 portas. */
const hallway = {
  /** @type {Element|null} */
  lastMap: null,
  /** @type {number|null} */
  lastX: null,
  /** @type {number|null} */
  walkTimer: null,

  /**
   * Posiciona o sprite do visitante na porta selecionada.
   * @param {HTMLElement|null|undefined} door Botão da porta no corredor.
   * @param {{ instant?: boolean }} [options]
   */
  snap(door, { instant = false } = {}) {
    const map = door?.closest(".walkmap");
    if (!map) return;

    const runner = map.querySelector(".runner");
    const x = door.offsetLeft + door.offsetWidth / 2;
    const leftPx = x - (runner.offsetWidth || 48) / 2 + "px";
    const isFreshMap = this.lastMap !== map || this.lastX === null;

    if (instant || isFreshMap) {
      runner.classList.add("no-slide");
      runner.style.left = leftPx;
      void runner.offsetWidth;
      runner.classList.remove("no-slide");
    } else {
      if (Math.abs(x - this.lastX) > 2) {
        runner.classList.toggle("facing-left", x < this.lastX);
        runner.classList.remove("walking");
        void runner.offsetWidth;
        runner.classList.add("walking");
        window.MuseumAudio?.playStep();
        clearTimeout(this.walkTimer);
        this.walkTimer = setTimeout(() => runner.classList.remove("walking"), 260);
      }
      runner.style.left = leftPx;
    }

    this.lastMap = map;
    this.lastX = x;

    if (x < map.scrollLeft + 50 || x > map.scrollLeft + map.clientWidth - 50) {
      map.scrollLeft = x - map.clientWidth / 2;
    }
  },
};

/** Visitante na bancada do ENIAC: caminha entre os painéis olhando na direção do passo. */
const eniacWalker = {
  /** @type {number|null} */
  lastX: null,
  /** @type {number|null} */
  lastY: null,
  facingLeft: false,
  /** @type {number|null} */
  walkTimer: null,
  /** @type {number|null} */
  hopTimer: null,

  reset() {
    this.lastX = null;
    this.lastY = null;
    this.facingLeft = false;
    clearTimeout(this.walkTimer);
    clearTimeout(this.hopTimer);
  },

  /**
   * Calcula coordenadas relativas do visitante abaixo de um painel.
   * @param {Element} board Container .patchbay.
   * @param {Element} panel Painel alvo.
   */
  coords(board, panel) {
    const runner = board.querySelector(".eniac-runner");
    if (!runner) return null;
    const bRect = board.getBoundingClientRect();
    const pRect = panel.getBoundingClientRect();
    const rw = runner.offsetWidth || 46;
    const x = pRect.left - bRect.left + pRect.width / 2 - rw / 2;
    const y = pRect.bottom - bRect.top + 4;
    return { runner, x, y };
  },

  /**
   * Move o visitante até o painel selecionado.
   * @param {Element|null|undefined} panel Painel alvo.
   * @param {{ instant?: boolean }} [options]
   */
  snap(panel, { instant = false } = {}) {
    const board = panel?.closest(".patchbay");
    if (!board) return;
    const pos = this.coords(board, panel);
    if (!pos) return;
    const { runner, x, y } = pos;

    const dx = this.lastX === null ? 0 : x - this.lastX;
    const dy = this.lastY === null ? 0 : y - this.lastY;
    if (Math.abs(dx) > 2) {
      this.facingLeft = dx < 0;
    }
    runner.classList.toggle("facing-left", this.facingLeft);

    if (instant || this.lastX === null) {
      runner.classList.add("no-slide");
      runner.style.left = x + "px";
      runner.style.top = y + "px";
      void runner.offsetWidth;
      runner.classList.remove("no-slide");
    } else {
      if (Math.abs(dx) > 2 || Math.abs(dy) > 2) {
        runner.classList.remove("walking");
        void runner.offsetWidth;
        runner.classList.add("walking");
        window.MuseumAudio?.playStep();
        clearTimeout(this.walkTimer);
        this.walkTimer = setTimeout(() => runner.classList.remove("walking"), 280);
      }
      runner.style.left = x + "px";
      runner.style.top = y + "px";
    }
    this.lastX = x;
    this.lastY = y;
  },

  /**
   * Restaura a posição anterior após re-render e caminha suavemente ao novo painel.
   * @param {Element|null|undefined} panel Painel alvo.
   */
  restore(panel) {
    const board = panel?.closest(".patchbay");
    if (!board) {
      this.reset();
      return;
    }
    const pos = this.coords(board, panel);
    if (!pos) return;
    const { runner } = pos;
    if (this.lastX !== null && this.lastY !== null) {
      runner.classList.add("no-slide");
      runner.classList.toggle("facing-left", this.facingLeft);
      runner.style.left = this.lastX + "px";
      runner.style.top = this.lastY + "px";
      void runner.offsetWidth;
      runner.classList.remove("no-slide");
      this.snap(panel, { instant: false });
    } else {
      this.snap(panel, { instant: true });
    }
  },

  hop() {
    const runner = document.querySelector(".patchbay .eniac-runner");
    if (!runner) return;
    runner.classList.remove("acting", "oops");
    void runner.offsetWidth;
    runner.classList.add("acting");
    clearTimeout(this.hopTimer);
    this.hopTimer = setTimeout(() => runner.classList.remove("acting"), 360);
  },

  shake() {
    const runner = document.querySelector(".patchbay .eniac-runner");
    if (!runner) return;
    runner.classList.remove("acting", "oops");
    void runner.offsetWidth;
    runner.classList.add("oops");
    clearTimeout(this.hopTimer);
    this.hopTimer = setTimeout(() => runner.classList.remove("oops"), 380);
  },
};

/** Desenha os cabos A e B em SVG usando as coordenadas reais dos painéis do ENIAC. */
function drawCables() {
  const board = document.querySelector(".patchbay");
  if (!board) return;

  const svg = board.querySelector(".cables");
  const panels = [...board.querySelectorAll(".station")];
  const step = Number(board.dataset.step);
  const rect = board.getBoundingClientRect();
  const chosen = panels.findIndex(panel => panel.classList.contains("chosen"));

  function socket(index) {
    const box = panels[index].getBoundingClientRect();
    return [box.left - rect.left + box.width / 2, box.bottom - rect.top - 2];
  }

  const paths = [];

  for (const [start, end, held, letter, color, glow] of [
    [2, 3, 3, "A", "#b94e12", "#ffd29d"],
    [3, 4, 5, "B", "#006c91", "#9fe8ff"],
  ]) {
    if (step < held) continue;

    const loose = step === held;
    const [x, y] = socket(start);
    let [tx, ty] = socket(loose ? (chosen < 0 ? start : chosen) : end);

    if (loose) {
      tx += eniacWalker.facingLeft ? -10 : 10;
      ty += 18;
    }

    const bend = Math.max(y, ty) + (loose ? 18 : 24);
    const d = `M${x} ${y} C${x} ${bend} ${tx} ${bend} ${tx} ${ty}`;
    const cls = `cable-group cable-${letter.toLowerCase()} ${loose ? "loose" : "connected"}`;
    const flow = loose
      ? ""
      : `<path class="cable-flow" d="${d}" stroke="${glow}"/>`;

    paths.push(
      `<g class="${cls}">` +
        `<path class="cable-wire" d="${d}" stroke="${color}"/>` +
        flow +
        `<circle class="cable-pin" cx="${x}" cy="${y}" r="3.5" fill="${color}"/>` +
        `<circle class="cable-pin cable-tip" cx="${tx}" cy="${ty}" r="3.5" fill="${color}"/>` +
        `<text x="${(x + tx) / 2}" y="${bend + 5}">${letter}</text>` +
        "</g>",
    );
  }

  svg.innerHTML = paths.join("");
}

window.addEventListener("resize", () => {
  drawCables();
  hallway.snap(document.querySelector(".corridor .chosen"), { instant: true });
  eniacWalker.snap(document.querySelector(".patchbay .chosen"), { instant: true });
});
