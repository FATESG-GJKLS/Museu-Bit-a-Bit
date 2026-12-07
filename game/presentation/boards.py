"""Renderizadores polimórficos das 10 oficinas (palco jogável + tela de resultado)."""

from abc import ABC, abstractmethod
from html import escape
import json

from game.domain.base import Exhibit
from game.domain.exhibits import (
    ENIAC_PANELS,
    ENIAC_TABLE,
    ENIAC_TASKS,
    LOOM_PATTERN,
    MICRO_PARTS,
    MICRO_SLOT_ORDER,
    MICRO_SLOTS,
    NET_CABLES,
    NET_DEVICES,
    NET_DIRECTIONS,
    NET_WIDTH,
    PATINHO_ORDER,
    PATINHO_TAPE,
    PHONE_CHECKS,
    PHONE_PARTS,
    ROBOT_DIRS,
    ROBOT_GRID,
    ROBOT_LEVELS,
    ROBOT_MAX_STEPS,
    TUBE_TEMPS,
    URNA_BALLOTS,
    WAFER_BLOCKS,
    WAFER_ORDER,
    ZEZINHO_TARGETS,
    ZEZINHO_WEIGHTS,
    binary_value,
    network_ports,
    network_trace,
)
from .widgets import Sprite, StationCard


WAFER_ICONS: dict[str, str] = {
    "energia": (
        '<svg class="wafer-ico" viewBox="0 0 12 12" shape-rendering="crispEdges" aria-hidden="true">'
        '<rect x="6" y="1" width="2" height="4"/>'
        '<rect x="4" y="4" width="6" height="2"/>'
        '<rect x="4" y="6" width="2" height="5"/>'
        '<rect x="2" y="6" width="4" height="2"/>'
        "</svg>"
    ),
    "entrada": (
        '<svg class="wafer-ico" viewBox="0 0 12 12" shape-rendering="crispEdges" aria-hidden="true">'
        '<rect x="1" y="5" width="7" height="2"/>'
        '<rect x="6" y="3" width="2" height="6"/>'
        '<rect x="8" y="4" width="2" height="4"/>'
        '<rect x="10" y="5" width="1" height="2"/>'
        "</svg>"
    ),
    "chave": (
        '<svg class="wafer-ico" viewBox="0 0 12 12" shape-rendering="crispEdges" aria-hidden="true">'
        '<rect x="2" y="2" width="2" height="8"/>'
        '<rect x="4" y="5" width="3" height="2"/>'
        '<rect x="7" y="3" width="2" height="2"/>'
        '<rect x="9" y="1" width="2" height="2"/>'
        '<rect x="7" y="7" width="2" height="2"/>'
        '<rect x="9" y="9" width="2" height="2"/>'
        "</svg>"
    ),
    "saida": (
        '<svg class="wafer-ico" viewBox="0 0 12 12" shape-rendering="crispEdges" aria-hidden="true">'
        '<rect x="1" y="2" width="4" height="8"/>'
        '<rect x="2" y="3" width="2" height="6" class="ico-hole"/>'
        '<rect x="6" y="5" width="4" height="2"/>'
        '<rect x="8" y="3" width="2" height="6"/>'
        '<rect x="10" y="4" width="1" height="4"/>'
        "</svg>"
    ),
}

ROBOT_DOCK_ICON = (
    '<svg class="rb-dock-ico" viewBox="0 0 16 16" aria-hidden="true">'
    '<rect x="2" y="4" width="10" height="8" rx="1.5"/>'
    '<rect x="12" y="6.2" width="2" height="3.6" rx="0.6"/>'
    '<rect class="rb-dock-bar" x="4" y="6" width="6" height="4" rx="0.6"/>'
    "</svg>"
)


def _holes_markup(bits: tuple[int, ...] | list[int]) -> str:
    dots = "".join(f'<i class="{"on" if bit else ""}"></i>' for bit in bits)
    return f'<span class="pf-holes" aria-hidden="true">{dots}</span>'


class ExhibitBoardRenderer(ABC):
    """Contrato polimórfico para renderizar o palco jogável e o resultado de uma oficina."""

    kind: int = 0

    @abstractmethod
    def render_stage(self, state: dict, exhibit: Exhibit) -> str:
        """Retorna a marcação interna da área jogável (dentro de .lcd)."""

    @abstractmethod
    def render_result(self, state: dict, exhibit: Exhibit) -> str:
        """Retorna a marcação da tela de resultado da oficina."""


class LoomBoardRenderer(ExhibitBoardRenderer):
    """Sala 01 (1804): Tear de Cartões."""

    kind = 1

    def render_stage(self, state: dict, exhibit: Exhibit) -> str:
        state = exhibit.normalize_state(state)
        rows: list[str] = []
        targets: list[str] = []
        for row_idx, pattern in enumerate(LOOM_PATTERN):
            done = tuple(state["cells"][row_idx]) == pattern
            rows.append(
                '<div class="swatch">'
                + "".join(
                    f'<i class="thread {"ink" if bit else ""} {"woven" if done else ""}"></i>'
                    for bit in pattern
                )
                + "</div>"
            )
            for col_idx, value in enumerate(state["cells"][row_idx]):
                label = f"Linha {row_idx + 1}, coluna {col_idx + 1}, " + ("perfurada" if value else "fechada")
                targets.append(
                    f'<button data-act="pick/{row_idx * 6 + col_idx}" aria-label="{label}" '
                    f'class="punch {"punched" if value else ""}">{"●" if value else "·"}</button>'
                )
        return (
            f'<div class="loomfield"><section>{Sprite("tecido").render()}'
            f'<b>Molde do tecido</b>{"".join(rows)}</section>'
            f'<section><b>Cartão de comando</b><div class="cardholes">{"".join(targets)}</div></section></div>'
        )

    def render_result(self, state: dict, exhibit: Exhibit) -> str:
        state = exhibit.normalize_state(state)
        def render_grid(grid_rows: tuple[tuple[int, ...], ...] | list[list[int]]) -> str:
            cells: list[str] = []
            for row_idx, row in enumerate(grid_rows):
                for col_idx, value in enumerate(row):
                    symbol = "●" if value else "·"
                    css = "hole" if value else "blank"
                    label = f"Linha {row_idx + 1}, coluna {col_idx + 1}: " + ("furada" if value else "fechada")
                    cells.append(f'<span class="{css}" aria-label="{label}">{symbol}</span>')
            return '<div class="grid6">' + "".join(cells) + "</div>"

        woven_rows = sum(tuple(row) == target for row, target in zip(state["cells"], LOOM_PATTERN))
        return (
            f"<b>{woven_rows} / 5 linhas tecidas</b>"
            '<div class="looms"><section><h3>Modelo</h3>'
            f"{render_grid(LOOM_PATTERN)}</section><section><h3>Seu cartão</h3>"
            f'{render_grid(state["cells"])}</section></div>'
        )


class EniacBoardRenderer(ExhibitBoardRenderer):
    """Sala 02 (1945): Operador do ENIAC."""

    kind = 2

    def _render_panel_face(self, index: int, step: int, knob: int) -> str:
        if index == 0:
            powered = step >= 1
            state_cls = "on" if powered else "off"
            return (
                f'<span class="eniac-face eniac-power {state_cls}" aria-hidden="true">'
                '<span class="eniac-glow"></span>'
                '<img class="pixel eniac-tube-img" src="/assets/pocket/tube_on.png" alt="" draggable="false">'
                '<span class="eniac-socket-base"></span>'
                f'<span class="eniac-led {state_cls}"></span>'
                "</span>"
            )
        if index == 1:
            deg = (0, 90, 180, 270)[knob]
            ready_cls = " ready" if step >= 2 else ""
            marks = "".join(
                f'<i class="knob-mark m{i}{" active" if i == knob else ""}{" target" if i == 3 else ""}">{i}</i>'
                for i in range(4)
            )
            return (
                f'<span class="eniac-face eniac-knob{ready_cls}" aria-hidden="true">'
                f'<span class="knob-dial">{marks}'
                f'<span class="knob-wheel" style="transform:rotate({deg}deg)">'
                '<span class="knob-ptr"></span>'
                "</span></span></span>"
            )
        if index == 2:
            jack_cls = "held" if step == 3 else ("linked" if step >= 4 else "idle")
            pwr = " on" if step >= 1 else ""
            return (
                f'<span class="eniac-face eniac-input {jack_cls}" aria-hidden="true">'
                f'<span class="eniac-bars{pwr}"><i></i><i></i><i></i></span>'
                f'<span class="eniac-jack jack-a {jack_cls}">A</span>'
                "</span>"
            )
        if index == 3:
            a_cls = "linked" if step >= 4 else "idle"
            b_cls = "held" if step == 5 else ("linked" if step >= 6 else "idle")
            lamps_cls = " active" if step >= 4 else (" powered" if step >= 1 else "")
            return (
                f'<span class="eniac-face eniac-calc{lamps_cls}" aria-hidden="true">'
                '<span class="eniac-lamps"><i></i><i></i><i></i><i></i></span>'
                '<span class="eniac-jacks">'
                f'<span class="eniac-jack jack-a {a_cls}">A</span>'
                f'<span class="eniac-jack jack-b {b_cls}">B</span>'
                "</span></span>"
            )
        b_cls = "linked" if step >= 6 else "idle"
        ready = " ready" if step >= 6 else ""
        return (
            f'<span class="eniac-face eniac-output{ready}" aria-hidden="true">'
            '<span class="eniac-printer">'
            '<span class="eniac-slot"></span>'
            '<span class="eniac-paper">3·5·7·9</span>'
            "</span>"
            f'<span class="eniac-jack jack-b {b_cls}">B</span>'
            "</span>"
        )

    def render_stage(self, state: dict, exhibit: Exhibit) -> str:
        normalized = exhibit.normalize_state(state)
        step = normalized["step"]
        knob = normalized["knob"]
        expected_panel = ENIAC_TASKS[min(step, len(ENIAC_TASKS) - 1)][0]
        statuses = (
            "Acesa" if step else "Apagada",
            f"Chave {knob}",
            "Em mãos" if step == 3 else ("A ligado" if step >= 4 else "Cabo A"),
            "B em mãos" if step == 5 else ("A e B" if step >= 6 else ("A ligado" if step >= 4 else "Entrada A")),
            "Executar" if step == 6 else ("B ligado" if step >= 6 else "Entrada B"),
        )
        panels: list[str] = []
        for idx, name in enumerate(ENIAC_PANELS):
            classes = ["station", "eniac-panel"]
            if idx == expected_panel:
                classes.append("nextstop")
            if step >= 1:
                classes.append("is-powered")
            aria = f"Painel {idx + 1} · {name.title()}: {statuses[idx]}"
            panels.append(
                f'<button class="{" ".join(classes)}" data-act="pick/{idx}" data-panel="{idx}" '
                f'aria-label="{escape(aria, quote=True)}">'
                f'{self._render_panel_face(idx, step, knob)}<b>{escape(name.title())}</b>'
                f'<small>{escape(statuses[idx])}</small></button>'
            )
        powered = "1" if step >= 1 else "0"
        return (
            f'<div class="patchbay" data-step="{step}" data-knob="{knob}" data-powered="{powered}">'
            f'<div class="stationrow">{"".join(panels)}</div>'
            '<svg class="cables" aria-hidden="true"></svg>'
            f'<div class="eniac-runner" aria-hidden="true">{Sprite("visitante").render()}</div>'
            "</div>"
        )

    def render_result(self, state: dict, exhibit: Exhibit) -> str:
        rows = "".join(
            f"<tr><td>{input_value}</td>"
            f'<td class="eniac-formula">2 × {input_value} + 1</td>'
            f'<td><span class="eniac-out-val">{result}</span></td></tr>'
            for input_value, result in ENIAC_TABLE
        )
        return (
            '<section class="eniac-report">'
            '<div class="eniac-report-head">'
            '<div class="eniac-report-title"><i class="eniac-r-led" aria-hidden="true"></i>'
            "<b>ENIAC · SAÍDA DA IMPRESSORA</b></div>"
            '<div class="eniac-report-tags">'
            "<span>✓ Válvula</span><span>✓ Chave 3</span><span>✓ Cabos A + B</span>"
            "</div></div>"
            '<div class="eniac-printer-feed">'
            '<div class="eniac-feed-slot" aria-hidden="true"></div>'
            '<div class="eniac-sheet">'
            '<div class="eniac-sheet-meta">TABELA DE CÁLCULO · REGRA: 2 × ENTRADA + 1</div>'
            "<table><thead><tr><th>Entrada</th><th>Cálculo</th><th>Saída</th></tr></thead>"
            f"<tbody>{rows}</tbody></table>"
            '<div class="eniac-sheet-foot">FIM DA IMPRESSÃO · 4 LINHAS PROCESSADAS</div>'
            "</div></div></section>"
        )


class ShrinkBoardRenderer(ExhibitBoardRenderer):
    """Sala 03 (1947): Encolhe-Máquina."""

    kind = 3

    def render_stage(self, state: dict, exhibit: Exhibit) -> str:
        state = exhibit.normalize_state(state)
        modules = state["modules"]
        etched = state.get("etched", [])
        swapped = sum(modules)

        if swapped < 4:
            stage = 1
            space = 12 - 2 * swapped
            energy = 16 - 3 * swapped
            temp = max(TUBE_TEMPS[i] for i, bit in enumerate(modules) if not bit)
            subtitle = f"Fase 1/3 · 1947 Válvulas ({swapped}/4)"
        elif len(etched) < len(WAFER_ORDER):
            stage = 2
            etched_count = len(etched)
            space = max(2, 4 - (etched_count // 2))
            energy = max(2, 4 - (etched_count // 2))
            temp = 38 - 2 * etched_count
            subtitle = f"Fase 2/3 · 1958 Pastilha ({etched_count}/4)"
        else:
            stage = 3
            space = 2
            energy = 2
            temp = 30
            subtitle = "Fase 3/3 · 1959 Circuito Integrado"

        def meter(name: str, value: int, total: int, unit: str = "", extra: str = "") -> str:
            pct = max(6, round(100 * value / total))
            txt = f"{value}{unit}" if unit else f"{value}/{total}"
            return (
                f'<div class="sh-meter {extra}" data-meter="{name.lower()}">'
                f'<div class="sh-meter-top"><span>{name}</span><b>{txt}</b></div>'
                f'<div class="sh-bar"><i style="width:{pct}%"></i></div></div>'
            )

        hud = (
            f'<div class="sh-head"><b>ENCOLHE-MÁQUINA</b><span>{subtitle}</span></div>'
            '<div class="sh-meters">'
            + meter("Espaço", space, 12)
            + meter("Energia", energy, 16)
            + meter("Calor", temp, 100, "°C", "hot" if temp >= 70 else "cool")
            + "</div>"
        )

        if stage == 1:
            hottest_temp = max(TUBE_TEMPS[i] for i, bit in enumerate(modules) if not bit)
            bays: list[str] = []
            for idx, bit in enumerate(modules):
                temp_val = TUBE_TEMPS[idx]
                if bit:
                    aria = f"Módulo {idx + 1}: transistor instalado, 38 graus"
                    bays.append(
                        f'<button class="sh-bay cooled" data-act="pick/{idx}" data-bay="{idx}" aria-label="{aria}">'
                        '<span class="sh-temp-tag cool">38°C ✓</span>'
                        '<span class="sh-visual">'
                        '<span class="sh-mini-slot"><img class="spr" src="/assets/pocket/transistor.png" alt="" draggable="false"></span>'
                        "</span>"
                        f"<b>Módulo {idx + 1}</b><small>Transistor</small></button>"
                    )
                else:
                    is_max = temp_val == hottest_temp
                    pct = round((temp_val - 30) * 100 / 70)
                    hot_cls = " tube-hot" if temp_val >= 85 else " tube-warm"
                    aria = f"Módulo {idx + 1}: válvula a {temp_val} graus"
                    bays.append(
                        f'<button class="sh-bay tube{hot_cls}" data-act="pick/{idx}" data-bay="{idx}" '
                        f'data-hottest="{"1" if is_max else "0"}" aria-label="{aria}">'
                        f'<span class="sh-temp-tag hot">{temp_val}°C</span>'
                        '<span class="sh-visual">'
                        '<span class="sh-heat-aura" aria-hidden="true"></span>'
                        '<img class="pixel sh-tube-img" src="/assets/pocket/tube_on.png" alt="" draggable="false">'
                        f'<span class="sh-thermo" aria-hidden="true"><i style="height:{pct}%"></i></span>'
                        "</span>"
                        f"<b>Módulo {idx + 1}</b><small>Válvula</small></button>"
                    )
            body = f'<div class="sh-rack">{"".join(bays)}</div>'
        elif stage == 2:
            flow_steps = [
                f'<span class="wf-step {"done" if block_idx in etched else ("cur" if pos == len(etched) else "")}">'
                f"{pos + 1}. {WAFER_BLOCKS[block_idx][1]}</span>"
                for pos, block_idx in enumerate(WAFER_ORDER)
            ]
            blocks_html: list[str] = []
            for idx, (key, name, desc) in enumerate(WAFER_BLOCKS):
                done_blk = idx in etched
                cls = "wf-block etched" if done_blk else "wf-block"
                status = "Gravado ✓" if done_blk else desc
                aria = f"Bloco {name}: {status}"
                blocks_html.append(
                    f'<button class="{cls}" data-act="pick/{idx}" data-block="{idx}" aria-label="{escape(aria, quote=True)}">'
                    f'{WAFER_ICONS[key]}<b>{name}</b><small>{"✓ No silício" if done_blk else desc}</small></button>'
                )
            body = (
                f'<div class="wf-flow" aria-label="Ordem do circuito">{"".join(flow_steps)}</div>'
                f'<div class="wf-die"><div class="wf-grid">{"".join(blocks_html)}</div></div>'
            )
        else:
            pieces = "".join(
                f'<span class="fuse-piece p{pos}">{WAFER_ICONS[WAFER_BLOCKS[idx][0]]}<b>{WAFER_BLOCKS[idx][1]}</b></span>'
                for pos, idx in enumerate(WAFER_ORDER)
            )
            body = (
                '<div class="fuse-chamber">'
                f'<div class="fuse-pieces">{pieces}</div>'
                '<div class="fuse-chip" aria-hidden="true">'
                '<span class="chip-pins top"><i></i><i></i><i></i><i></i></span>'
                '<span class="chip-body"><b>CI</b><small>1959</small></span>'
                '<span class="chip-pins bottom"><i></i><i></i><i></i><i></i></span>'
                "</div></div>"
                '<button class="shrink-fuse-btn" data-act="pick/0">Integrar em 1 chip</button>'
            )

        return (
            f'<section class="shrink-lab" data-stage="{stage}" '
            f'data-swapped="{swapped}" data-etched="{len(etched)}">'
            f"{hud}{body}</section>"
        )

    def render_result(self, state: dict, exhibit: Exhibit) -> str:
        state = exhibit.normalize_state(state)
        module_count = sum(state["modules"])
        size = 1 if state["chip"] else 12 - 2 * module_count
        energy = 1 if state["chip"] else 16 - 3 * module_count

        def meter(label: str, value: int, total: int) -> str:
            return f'<label>{label} · {value}/{total}<meter value="{value}" max="{total}">{value}</meter></label>'

        def rack(modules: list[int], chip: bool = False) -> str:
            if chip:
                pieces = '<span class="ic">CI</span>'
            else:
                pieces = "".join(
                    '<span class="transistor" title="Transistor"></span>'
                    if transistor
                    else '<img src="/assets/pocket/tube_on.png" alt="Válvula">'
                    for transistor in modules
                )
            return f'<div class="rack">{pieces}</div>'

        initial = rack([0] * 4) + meter("Espaço", 12, 12) + meter("Energia", 16, 16)
        current = rack(state["modules"], state["chip"]) + meter("Espaço", size, 12) + meter("Energia", energy, 16)
        return (
            '<div class="compare"><section><h3>Antes · 4 válvulas</h3>'
            f"{initial}</section><section>"
            f'<h3>Agora · {"1 chip" if state["chip"] else str(module_count) + " transistores"}</h3>'
            f"{current}</section></div>"
        )


class ZezinhoBoardRenderer(ExhibitBoardRenderer):
    """Sala 04 (1961): Painel binário do Zezinho (ITA)."""

    kind = 8

    def _render_console(self, state: dict, done: bool) -> str:
        stage = min(state["stage"], 2)
        switches: list[str] = []
        for idx, bit in enumerate(state["bits"]):
            weight = str(ZEZINHO_WEIGHTS[idx]) if stage < 2 or done else f"Bit {7 - idx}"
            label = f"Chave {idx + 1}, {'ligada' if bit else 'desligada'}, {weight}"
            active = "on" if bit else ""
            content = (
                f'<span class="br-lamp {active}" aria-hidden="true"></span>'
                f'<span class="br-switch {active}" aria-hidden="true"><i></i></span>'
                f"<b>{bit}</b><small>{weight}</small>"
            )
            if done:
                switches.append(f'<div class="br-bit" aria-label="{label}">{content}</div>')
            else:
                switches.append(f'<button class="br-bit" data-act="pick/{idx}" aria-label="{label}">{content}</button>')
        goal = "93 + 110" if stage == 2 and not done else str(ZEZINHO_TARGETS[stage])
        submit = "" if done else '<button class="br-confirm" data-act="pick/8">Confirmar registrador</button>'
        heading = "3/3 concluídas" if done else f"Etapa {stage + 1}/3"
        return (
            f'<section class="br-console"><div class="br-heading"><b>ZEZINHO — ITA I</b>'
            f"<span>{heading}</span></div>"
            f'<div class="br-display"><small>REGISTRADOR DE SAÍDA</small><div><span>Objetivo<strong>{goal}</strong></span>'
            f'<span>Valor atual<strong>{binary_value(state["bits"])}</strong></span></div></div>'
            f'<div class="br-bits">{"".join(switches)}</div>{submit}</section>'
        )

    def render_stage(self, state: dict, exhibit: Exhibit) -> str:
        return self._render_console(exhibit.normalize_state(state), done=False)

    def render_result(self, state: dict, exhibit: Exhibit) -> str:
        return self._render_console(exhibit.normalize_state(state), done=True)


class PatinhoFeioBoardRenderer(ExhibitBoardRenderer):
    """Sala 05 (1972): Memória de ferrite do Patinho Feio (Poli-USP)."""

    kind = 9

    def _render_console(self, state: dict, done: bool) -> str:
        mem = list(PATINHO_ORDER) if done else state["mem"]
        pc = 3 if done else state["pc"]
        acc = 8 if done else state["acc"]
        out = 8 if done else state["out"]
        loading = not done and len(mem) < len(PATINHO_ORDER)

        cells: list[str] = []
        for addr in range(3):
            pos_num = addr + 1
            if addr < len(mem):
                op, bits, _ = PATINHO_TAPE[mem[addr]]
                cell_cls = "pf-cell loaded"
                marker = ""
                if not loading and not done and pc == addr:
                    cell_cls += " active"
                    marker = "▶ "
                elif not loading and (done or pc > addr):
                    cell_cls += " executed"
                cells.append(
                    f'<div class="{cell_cls}"><small>{marker}Pos. {pos_num}</small>'
                    f"<b>{escape(op)}</b>{_holes_markup(bits)}</div>"
                )
            else:
                is_next = loading and addr == len(mem)
                cell_cls = "pf-cell next" if is_next else "pf-cell"
                cells.append(f'<div class="{cell_cls}"><small>Pos. {pos_num}</small><b>···</b></div>')

        data_cls = "pf-cell data saved" if out is not None else "pf-cell data"
        data_val = str(out) if out is not None else "—"
        cells.append(f'<div class="{data_cls}"><small>Saída</small><strong>{data_val}</strong></div>')

        step_label = "Fim" if done or pc >= 3 else ("—" if loading else f"{pc + 1}/3")
        phase_badge = "Pronto" if done else (f"Fitas {len(mem)}/3" if loading else f"Passo {pc}/3")

        controls = ""
        if not done:
            if loading:
                slot = len(mem) + 1
                tapes: list[str] = []
                for idx, (op, bits, desc) in enumerate(PATINHO_TAPE):
                    used = idx in mem
                    cls = "pf-tape used" if used else "pf-tape"
                    status = "Na memória" if used else f"Colocar na posição {slot}"
                    aria = f"{op}: {desc}. {status}."
                    tapes.append(
                        f'<button class="{cls}" data-act="pick/{idx}" aria-label="{escape(aria, quote=True)}">'
                        f"{_holes_markup(bits)}<b>{escape(op)}</b><small>{escape(desc)}</small></button>"
                    )
                controls = (
                    '<div class="pf-tray">'
                    '<div class="pf-slot-bar" aria-hidden="true"><span></span></div>'
                    f'<span class="pf-tray-label">Fita → Pos. {slot}</span>'
                    f'<div class="pf-tapes">{"".join(tapes)}</div></div>'
                )
            elif pc < len(PATINHO_ORDER):
                next_op = PATINHO_TAPE[mem[pc]][0]
                controls = (
                    f'<button class="pf-run-btn" data-act="pick/0">'
                    f"▶ Executar Pos. {pc + 1} · {escape(next_op)}</button>"
                )

        return (
            '<section class="pf-console">'
            '<div class="pf-header">'
            '<div class="pf-brand">'
            '<span class="pf-leds" aria-hidden="true"><i class="on"></i><i class="amber"></i><i></i></span>'
            "<b>PATINHO FEIO</b></div>"
            '<div class="pf-header-right">'
            '<span class="pf-vents" aria-hidden="true"></span>'
            f'<span class="pf-phase">{phase_badge}</span></div></div>'
            '<div class="pf-faceplate">'
            '<div class="pf-registers">'
            '<div class="pf-reg"><small>Meta</small><strong>5 + 3</strong></div>'
            f'<div class="pf-reg acc"><small>Conta</small><strong>{acc}</strong></div>'
            f'<div class="pf-reg"><small>Passo</small><strong>{step_label}</strong></div>'
            "</div></div>"
            f'<div class="pf-mem" aria-label="Memória de núcleos de ferrite">{"".join(cells)}</div>'
            f"{controls}"
            '<div class="pf-feet" aria-hidden="true"><i></i><i></i></div>'
            "</section>"
        )

    def render_stage(self, state: dict, exhibit: Exhibit) -> str:
        return self._render_console(exhibit.normalize_state(state), done=False)

    def render_result(self, state: dict, exhibit: Exhibit) -> str:
        return self._render_console(exhibit.normalize_state(state), done=True)


class MicroBoardRenderer(ExhibitBoardRenderer):
    """Sala 06 (1977): Monte seu Micro."""

    kind = 4
    _ICONS = ("chip", "ram", "teclado", "monitor")

    def render_stage(self, state: dict, exhibit: Exhibit) -> str:
        state = exhibit.normalize_state(state)
        held = state["hand"]
        slots_html: list[str] = []
        for pos, part in enumerate(MICRO_SLOT_ORDER):
            if part in state["parts"]:
                slots_html.append(
                    f'<div data-slot="{pos}" class="socket filled">'
                    f'{Sprite(self._ICONS[part]).render()}<b>{MICRO_PARTS[part]}</b>'
                    f"<small>{MICRO_SLOTS[part]}</small></div>"
                )
            else:
                ready = " ready" if held is not None else ""
                aria = f"Encaixe {MICRO_SLOTS[part]}, vazio" + (
                    f". Soltar {MICRO_PARTS[held]} aqui" if held is not None else ""
                )
                slots_html.append(
                    f'<button data-slot="{pos}" data-act="pick/{4 + pos}" class="socket dropzone{ready}" '
                    f'aria-label="{escape(aria, quote=True)}">'
                    f'<span class="slot-mark" aria-hidden="true">+</span><b>{MICRO_SLOTS[part]}</b>'
                    f'<small>{"Soltar aqui" if held is not None else "Vazio"}</small></button>'
                )

        view = (
            '<div class="micro-board"><small class="micro-label">PLACA-MÃE · ENCAIXES</small>'
            f'<div class="sockets">{"".join(slots_html)}</div></div>'
        )
        if len(state["parts"]) == 4:
            return (
                view
                + f'<div class="micro-power-wrap"><button class="micro-power" data-act="pick/0">'
                f'{Sprite("terminal").render()}<span>Ligar o micro</span></button></div>'
            )

        cards: list[str] = []
        for idx, icon in enumerate(self._ICONS):
            if idx in state["parts"]:
                cards.append(
                    f'<div class="station micro-part installed">{Sprite(icon).render()}'
                    f"<b>{MICRO_PARTS[idx]}</b><small>✓ Instalado</small></div>"
                )
            else:
                cls = "micro-part holding" if held == idx else "micro-part"
                detail = "Selecionada" if held == idx else "Arrastar ✥"
                cards.append(
                    f'<button class="station {cls}" draggable="true" data-part="{idx}" data-act="pick/{idx}">'
                    f"{Sprite(icon).render()}<b>{MICRO_PARTS[idx]}</b><small>{detail}</small></button>"
                )
        return (
            view
            + '<div class="micro-shelf"><small class="micro-label">PRATELEIRA DE PEÇAS · ARRASTE ATÉ O ENCAIXE</small>'
            f'<div class="stationrow">{"".join(cards)}</div></div>'
        )

    def render_result(self, state: dict, exhibit: Exhibit) -> str:
        state = exhibit.normalize_state(state)
        cards = "".join(
            f'<li class="micro-res-card{" ok" if idx in state["parts"] else ""}">'
            f'{Sprite(self._ICONS[idx]).render()}<div><b>{part}</b>'
            f'<small>{"✓ Conectado" if idx in state["parts"] else "Pendente"}</small></div></li>'
            for idx, part in enumerate(MICRO_PARTS)
        )
        boot_lines = (
            "MICRO BIT-77 · PRONTO\n"
            "CPU ........ OK\n"
            "MEMÓRIA .... OK\n"
            "TECLADO .... OK\n"
            "\n"
            "&gt; BEM-VINDO AO MICRO!"
            if state["on"]
            else "AGUARDANDO ENERGIA..."
        )
        led_cls = " on" if state["on"] else ""
        return (
            '<section class="micro-result">'
            '<div class="micro-rig">'
            '<div class="micro-monitor">'
            '<div class="micro-bezel">'
            f'<div class="micro-crt"><pre>{boot_lines}<span class="micro-cursor" aria-hidden="true">_</span></pre></div>'
            "</div>"
            f'<div class="micro-chin"><span class="micro-brand">BIT-77</span>'
            f'<i class="micro-led{led_cls}" aria-hidden="true"></i></div>'
            "</div>"
            '<div class="micro-desk">'
            '<span class="micro-vents" aria-hidden="true"></span>'
            '<span class="micro-floppy" aria-hidden="true"><i></i></span>'
            "</div></div>"
            f'<ul class="micro-res-list">{cards}</ul>'
            "</section>"
        )


class NetworkBoardRenderer(ExhibitBoardRenderer):
    """Sala 07 (1990): Rota dos roteadores."""

    kind = 6

    def render_stage(self, state: dict, exhibit: Exhibit) -> str:
        state = exhibit.normalize_state(state)
        turns = state["turns"]
        connected = network_trace(turns)
        cells: list[str] = []
        ends = ((50, 0), (100, 50), (50, 100), (0, 50))
        device_icons = {0: "pc", 3: "router", 8: "server", 11: "pc"}

        for cell in range(12):
            sides = network_ports(cell, turns)
            points = [ends[sides[0]], (50, 50), ends[sides[-1]]] if len(sides) == 2 else [(50, 50), ends[sides[0]]]
            line = " ".join(f"{x},{y}" for x, y in points)
            drawing = (
                '<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">'
                f'<polyline class="sheath" points="{line}"/><polyline class="core" points="{line}"/></svg>'
            )
            cls = "tile powered" if cell in connected else "tile"
            if cell in NET_DEVICES:
                label = NET_DEVICES[cell][0]
                icon = device_icons[cell]
                cells.append(
                    f'<div class="{cls} device">{drawing}<img src="/assets/web/images/net-{icon}.svg" alt=""><b>{label}</b></div>'
                )
            else:
                cable_idx = NET_CABLES.index(cell)
                row, col = divmod(cell, NET_WIDTH)
                directions = " e ".join(NET_DIRECTIONS[d] for d in sides)
                signal = "Com sinal" if cell in connected else "Sem sinal"
                label = f"{signal}. Girar cabo na linha {row + 1}, coluna {col + 1}. Pontas para {directions}."
                cells.append(
                    f'<button class="{cls}" data-act="pick/{cable_idx}" aria-label="{label}">'
                    f'{drawing}<span aria-hidden="true">↻</span></button>'
                )

        return (
            f'<div class="pipegrid">{"".join(cells)}</div>'
            f'<button class="testlink" data-act="pick/{len(turns)}">Testar conexão</button>'
        )

    def render_result(self, state: dict, exhibit: Exhibit) -> str:
        nodes = (
            ("pc", "PC origem", "Enviou"),
            ("router", "Roteador", "Encaminhou"),
            ("server", "Servidor", "Armazenou"),
            ("pc", "PC destino", "Recebeu ✓"),
        )
        route_items: list[str] = []
        for idx, (icon, name, status) in enumerate(nodes):
            if idx > 0:
                route_items.append('<span class="net-link" aria-hidden="true"><i></i></span>')
            final_cls = " final" if idx == len(nodes) - 1 else ""
            route_items.append(
                f'<div class="net-node{final_cls}">'
                f'<img src="/assets/web/images/net-{icon}.svg" alt="">'
                f"<b>{name}</b><small>{status}</small></div>"
            )
        return (
            '<section class="net-result">'
            '<div class="net-res-head">'
            '<div class="net-res-title"><i class="net-res-led" aria-hidden="true"></i>'
            "<b>ARQUIVO ENTREGUE PELA REDE</b></div>"
            '<span class="net-res-badge">✓ Conexão ativa</span></div>'
            f'<div class="net-route" aria-label="Percurso: PC origem, Roteador, Servidor, PC destino">{"".join(route_items)}</div>'
            '<div class="net-receipt">'
            "<div><small>Arquivo</small><b>museu_1990.txt</b></div>"
            "<div><small>Saltos</small><b>3 enlaces</b></div>"
            "<div><small>Status</small><b>Entrega OK ✓</b></div>"
            "</div></section>"
        )


class UrnaBoardRenderer(ExhibitBoardRenderer):
    """Sala 08 (1996): Urna do Museu."""

    kind = 5

    def render_stage(self, state: dict, exhibit: Exhibit) -> str:
        state = exhibit.normalize_state(state)
        votes = state["votes"]
        labels = exhibit.choices(state)
        if len(votes) == len(URNA_BALLOTS):
            options = "".join(
                StationCard(f"pick/{idx}", "pacote", label).render()
                for idx, label in enumerate(labels)
            )
            return (
                '<div class="ballotscreen"><b>Conferência do boletim</b>'
                "<p>Os três votos do ensaio foram registrados. Escolha o boletim correto:</p></div>"
                f'<div class="ballot-options">{options}</div>'
            )

        digits = state["digits"]
        item = {"99": "Tear", "98": "Chip"}.get(digits, "")
        portrait = f'<img class="portrait" src="/assets/web/images/rosto-{digits}.svg" alt="Retrato de {item}">' if item else ""
        if state.get("blank"):
            item = "Voto em branco"
        keys = "".join(
            f'<button class="urnkey key{idx}" data-act="pick/{idx}">{labels[idx]}</button>'
            for idx in (*range(10), 12, 10, 11)
        )
        ballot_target = ("99 · Tear", "98 · Chip", "Voto em branco")[len(votes)]
        return (
            f'<div class="urn"><section class="ballotscreen"><small>FICHA {len(votes) + 1}/3 · {ballot_target}</small>'
            f'<strong>{"" if state.get("blank") else digits.ljust(2, "_")}</strong>{portrait}'
            f'<b>{item or "Aguardando conferência"}</b></section>'
            f'<div class="keypad">{keys}</div></div>'
        )

    def render_result(self, state: dict, exhibit: Exhibit) -> str:
        state = exhibit.normalize_state(state)
        has_blank = "branco" in state["votes"]
        blank_row = (
            '<li class="urn-res-row blank">'
            '<span class="urn-blank-ico" aria-hidden="true">—</span>'
            '<div class="urn-res-info"><b>Voto em branco</b><small>Registro sem candidato</small></div>'
            '<strong class="urn-res-count">1 voto</strong></li>'
            if has_blank
            else ""
        )
        return (
            '<section class="urn-result">'
            '<div class="urn-res-head">'
            '<div class="urn-res-title"><i class="urn-res-led" aria-hidden="true"></i>'
            "<b>URNA DO MUSEU · 1996</b></div>"
            '<span class="urn-res-badge">✓ Boletim conferido</span></div>'
            '<div class="urn-printer-slot" aria-hidden="true"></div>'
            '<div class="urn-receipt">'
            '<div class="urn-rec-top"><b>BOLETIM DE URNA · ENSAIO</b><span>SEÇÃO 08 · MUSEU BIT A BIT</span></div>'
            '<ul class="urn-res-rows">'
            '<li class="urn-res-row">'
            '<img class="portrait" src="/assets/web/images/rosto-99.svg" alt="">'
            '<div class="urn-res-info"><b>99 · Tear</b><small>Cartão perfurado</small></div>'
            '<strong class="urn-res-count">1 voto</strong></li>'
            '<li class="urn-res-row">'
            '<img class="portrait" src="/assets/web/images/rosto-98.svg" alt="">'
            '<div class="urn-res-info"><b>98 · Chip</b><small>Circuito integrado</small></div>'
            '<strong class="urn-res-count">1 voto</strong></li>'
            f"{blank_row}"
            "</ul>"
            '<div class="urn-rec-total">'
            f'<span>Total apurado</span><strong>{len(state["votes"])} votos</strong></div>'
            '<div class="urn-rec-seal">✓ MEMÓRIA CONFERIDA COM SUCESSO</div>'
            "</div></section>"
        )


class SmartphoneBoardRenderer(ExhibitBoardRenderer):
    """Sala 09 (2007): Por dentro do Smartphone."""

    kind = 7

    def render_stage(self, state: dict, exhibit: Exhibit) -> str:
        state = exhibit.normalize_state(state)
        tested = min(state["tested"], len(PHONE_CHECKS) - 1)
        title, prompt, _, _ = PHONE_CHECKS[tested]
        passed_parts = {check[2] for check in PHONE_CHECKS[:tested]}

        chips: list[str] = []
        for idx, label in enumerate(PHONE_PARTS):
            ok = idx in passed_parts
            cls = f"chip part{idx}" + (" tested" if ok else "")
            mark = " ✓" if ok else ""
            aria = f"{label}: testado com sucesso" if ok else label
            chips.append(
                f'<button class="{cls}" data-act="pick/{idx}" aria-label="{escape(aria, quote=True)}">{label}{mark}</button>'
            )

        steps_bar = "".join(
            f'<span class="ph-step{" done" if idx < tested else (" cur" if idx == tested else "")}">'
            f'{"✓ " if idx < tested else f"{idx + 1}. "}{check[0]}</span>'
            for idx, check in enumerate(PHONE_CHECKS)
        )

        if tested == 0:
            preview = '<div class="ph-preview off"><b>TELA APAGADA</b><small>Sem energia</small></div>'
        elif tested == 1:
            preview = '<div class="ph-preview powered"><span class="ph-stat">100%</span><b>LIGADO</b><small>Pronto para foto</small></div>'
        elif tested == 2:
            preview = (
                '<div class="ph-preview photo"><span class="ph-stat">100%</span>'
                '<img src="/assets/web/images/galeria.webp" alt=""><small>Foto capturada</small></div>'
            )
        else:
            preview = (
                '<div class="ph-preview landscape"><span class="ph-stat">90° · 100%</span>'
                '<img src="/assets/web/images/galeria.webp" alt=""><small>Modo paisagem · Salvar?</small></div>'
            )

        return (
            '<div class="phone-lab">'
            f'<div class="ph-steps" aria-label="Etapas do diagnóstico">{steps_bar}</div>'
            '<div class="bench">'
            f'<div class="handset">{"".join(chips)}</div>'
            '<section class="ph-console">'
            f"{preview}"
            f'<div class="ph-task"><small>TESTE {tested + 1} / {len(PHONE_CHECKS)}</small>'
            f"<h2>{title}</h2><p>{prompt}</p></div>"
            "</section></div></div>"
        )

    def render_result(self, state: dict, exhibit: Exhibit) -> str:
        state = exhibit.normalize_state(state)
        titles = ("Bateria", "Câmera", "Acelerômetro", "Memória flash")
        cards = "".join(
            f'<li class="phone-res-item">'
            f'<div class="phone-res-top"><b>{titles[idx]}</b><span>✓ OK</span></div>'
            f"<small>{check[3]}</small></li>"
            for idx, check in enumerate(PHONE_CHECKS[: state["tested"]])
        )
        return (
            '<section class="phone-result">'
            '<div class="phone-mockup">'
            '<div class="phone-topbar"><span>MUSEU</span><span>90° · 100%</span></div>'
            '<div class="phone-screen-body">'
            '<div class="phone-photo-frame">'
            '<img src="/assets/web/images/galeria.webp" alt="Foto salva da galeria do museu">'
            '<span class="phone-photo-tag">foto_museu.jpg · Salva ✓</span>'
            "</div></div>"
            '<div class="phone-home-btn" aria-hidden="true"></div>'
            "</div>"
            '<div class="phone-res-panel">'
            '<div class="phone-res-head"><b>SMARTPHONE · 2007</b><span>4/4 testes OK</span></div>'
            f'<ul class="phone-res-list">{cards}</ul>'
            "</div></section>"
        )


class RobotBoardRenderer(ExhibitBoardRenderer):
    """Sala 10 (2020): Rota do Robô autônomo."""

    kind = 10

    def _render_grid(self, state: dict, done: bool) -> tuple[str, dict, str]:
        lvl_idx = min(state["level"], len(ROBOT_LEVELS) - 1)
        lvl = ROBOT_LEVELS[lvl_idx]
        walls = set(lvl["walls"])
        goal = lvl["goal"]
        start = lvl["start"]

        if done:
            robot_pos = goal
            visited = {tuple(p) for p in state.get("trace", [])} or {start, goal}
            crash_cell = None
            heading = "3/3 concluídas"
        else:
            robot_pos = tuple(state["pos"]) if state.get("pos") else start
            visited = {tuple(p) for p in state.get("trace", [])}
            crash = state.get("crash")
            crash_cell = tuple(crash) if isinstance(crash, list) else None
            heading = f"Fase {lvl_idx + 1}/3 · {lvl['title']}"

        cells: list[str] = []
        for row in range(ROBOT_GRID):
            for col in range(ROBOT_GRID):
                pos = (row, col)
                classes = ["rb-cell"]
                content = ""
                label = f"Linha {row + 1}, coluna {col + 1}"

                if pos in walls:
                    classes.append("wall")
                    if pos == crash_cell:
                        classes.append("crash")
                    content = '<span class="rb-wall" aria-hidden="true">▪▪</span>'
                    label += ": obstáculo"
                else:
                    if pos in visited and pos != robot_pos:
                        classes.append("path")
                    if pos == goal:
                        classes.append("goal")
                        if done:
                            classes.append("reached")
                        label += ": base de recarga"
                    if pos == robot_pos:
                        classes.append("has-bot")
                        if state.get("crash") and not done:
                            classes.append("bumped")
                        content = '<img class="rb-bot" src="/assets/web/images/room10.png" alt="">' + (
                            '<span class="rb-goal-tag" aria-hidden="true"></span>' if pos == goal else ""
                        )
                        label += ": robô"
                    elif pos == goal:
                        content = f'<span class="rb-dock" aria-hidden="true">{ROBOT_DOCK_ICON}<small>BASE</small></span>'
                    elif pos in visited:
                        content = '<span class="rb-dot" aria-hidden="true"></span>'

                cells.append(
                    f'<div class="{" ".join(classes)}" data-row="{row}" data-col="{col}" aria-label="{label}">{content}</div>'
                )

        grid_html = f'<div class="rb-grid" role="group" aria-label="Tabuleiro 4 por 4">{"".join(cells)}</div>'
        return grid_html, lvl, heading

    def render_stage(self, state: dict, exhibit: Exhibit) -> str:
        state = exhibit.normalize_state(state)
        grid_html, lvl, heading = self._render_grid(state, done=False)
        queue = state["queue"]
        if queue:
            chips = "".join(
                f'<span class="rb-step" data-step="{idx - 1}"><small>{idx}</small>{ROBOT_DIRS[direction][0]}</span>'
                for idx, direction in enumerate(queue, 1)
            )
        else:
            chips = '<span class="rb-empty">Clique nas setas abaixo para montar a rota</span>'

        plan = escape(
            json.dumps(
                {
                    "start": list(lvl["start"]),
                    "goal": list(lvl["goal"]),
                    "walls": [list(wall) for wall in lvl["walls"]],
                    "queue": list(queue),
                },
                separators=(",", ":"),
            ),
            quote=True,
        )

        pad = (
            '<div class="rb-pad">'
            '<div class="rb-dpad">'
            '<span class="rb-spacer" aria-hidden="true"></span>'
            '<button class="rb-dir" data-act="pick/0" aria-label="Cima">↑</button>'
            '<span class="rb-spacer" aria-hidden="true"></span>'
            '<button class="rb-dir" data-act="pick/1" aria-label="Esquerda">←</button>'
            '<button class="rb-dir" data-act="pick/2" aria-label="Baixo">↓</button>'
            '<button class="rb-dir" data-act="pick/3" aria-label="Direita">→</button>'
            "</div>"
            '<div class="rb-actions">'
            '<button class="rb-run" data-act="pick/6">▶ Executar</button>'
            '<div class="rb-subactions">'
            '<button class="rb-tool" data-act="pick/4">⌫ Apagar</button>'
            '<button class="rb-tool" data-act="pick/5">Limpar</button>'
            "</div></div></div>"
        )

        return (
            f'<section class="rb-stage" data-plan="{plan}"><div class="rb-head"><b>ROTA DO ROBÔ</b>'
            f"<span>{heading}</span></div>"
            f'<div class="rb-layout">{grid_html}'
            '<div class="rb-panel">'
            f'<div class="rb-queue-box"><small>ROTA ({len(queue)}/{ROBOT_MAX_STEPS})</small>'
            f'<div class="rb-queue">{chips}</div></div>'
            f"{pad}</div></div></section>"
        )

    def render_result(self, state: dict, exhibit: Exhibit) -> str:
        state = exhibit.normalize_state(state)
        grid_html, _, heading = self._render_grid(state, done=True)
        medals = "".join(
            f'<span class="rb-medal">✓ {idx}. {lvl_item["title"]}</span>'
            for idx, lvl_item in enumerate(ROBOT_LEVELS, 1)
        )
        return (
            '<section class="rb-stage rb-done-stage">'
            f'<div class="rb-head"><b>ROTA DO ROBÔ</b><span>{heading}</span></div>'
            '<div class="rb-result-layout">'
            f"{grid_html}"
            '<div class="rb-victory">'
            '<div class="rb-scene">'
            '<div class="rb-bubbles">'
            '<span class="rb-bubble visitor">Mandou bem!</span>'
            '<span class="rb-bubble bot">BIP-BOP! 100%</span>'
            "</div>"
            '<div class="rb-actors">'
            '<img class="pixel rb-actor-visitor" src="/assets/pocket/visitante.png?v=3" alt="Visitante comemorando com o robô">'
            '<span class="rb-spark" aria-hidden="true">★</span>'
            '<img class="pixel rb-actor-bot" src="/assets/web/images/room10.png" alt="Robô recarregado na base">'
            "</div>"
            '<div class="rb-floor" aria-hidden="true"></div>'
            "</div>"
            '<div class="rb-charge-box">'
            '<div class="rb-charge-top"><span>BASE DE RECARGA</span><b>100%</b></div>'
            '<div class="rb-charge-bar"><i></i></div>'
            "</div>"
            f'<div class="rb-medals">{medals}</div>'
            "</div></div></section>"
        )


class BoardRendererRegistry:
    """Registro polimórfico que associa o identificador da oficina ao seu renderizador."""

    def __init__(self, renderers: tuple[ExhibitBoardRenderer, ...]):
        self._by_kind: dict[int, ExhibitBoardRenderer] = {renderer.kind: renderer for renderer in renderers}

    def for_kind(self, kind: int) -> ExhibitBoardRenderer:
        return self._by_kind[kind]


def create_default_board_registry() -> BoardRendererRegistry:
    """Fábrica com os 10 renderizadores polimórficos do Museu Bit a Bit."""
    return BoardRendererRegistry(
        (
            LoomBoardRenderer(),
            EniacBoardRenderer(),
            ShrinkBoardRenderer(),
            ZezinhoBoardRenderer(),
            PatinhoFeioBoardRenderer(),
            MicroBoardRenderer(),
            NetworkBoardRenderer(),
            UrnaBoardRenderer(),
            SmartphoneBoardRenderer(),
            RobotBoardRenderer(),
        )
    )
