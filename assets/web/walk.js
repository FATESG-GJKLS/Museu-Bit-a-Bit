// Uma escolha desloca o visitante diretamente para a porta correspondente.
const hallway = {
  lastMap: null,
  lastX: null,
  snap(door) {
    const map = door?.closest(".walkmap");
    if (!map) return;

    const runner = map.querySelector(".runner");
    const x = door.offsetLeft + door.offsetWidth / 2;
    if (this.lastMap === map && this.lastX !== null && Math.abs(x - this.lastX) > 2) {
      runner.classList.toggle("facing-left", x < this.lastX);
    }
    this.lastMap = map;
    this.lastX = x;
    runner.style.left = x - (runner.offsetWidth || 48) / 2 + "px";

    if (x < map.scrollLeft + 50 || x > map.scrollLeft + map.clientWidth - 50) {
      map.scrollLeft = x - map.clientWidth / 2;
    }
  },
};

// As tomadas usam as coordenadas reais dos painéis, inclusive quando quebram linha.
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

  for (const [start, end, held, letter, color] of [
    [2, 3, 3, "A", "#b94e12"],
    [3, 4, 5, "B", "#006c91"],
  ]) {
    if (step < held) continue;

    const loose = step === held;
    const [x, y] = socket(start);
    let [tx, ty] = socket(loose ? (chosen < 0 ? start : chosen) : end);

    if (loose) {
      tx += 9;
      ty += 14;
    }

    const bend = Math.max(y, ty) + 22;
    paths.push(
      '<g stroke="' +
        color +
        '" stroke-width="3.5" fill="none"><path d="M' +
        x +
        " " +
        y +
        " C" +
        x +
        " " +
        bend +
        " " +
        tx +
        " " +
        bend +
        " " +
        tx +
        " " +
        ty +
        '"/><circle cx="' +
        x +
        '" cy="' +
        y +
        '" r="3"/><circle cx="' +
        tx +
        '" cy="' +
        ty +
        '" r="3"/></g><text x="' +
        (x + tx) / 2 +
        '" y="' +
        (bend + 5) +
        '">' +
        letter +
        "</text>",
    );
  }

  svg.innerHTML = paths.join("");
}

window.addEventListener("resize", () => {
  drawCables();
  hallway.snap(document.querySelector(".corridor .chosen"));
});
