"""Testes unitários das 10 oficinas (Exhibit) e da entidade VisitSession."""

import unittest

from game.domain.exhibits import (
    LOOM_PATTERN,
    MICRO_SLOT_ORDER,
    PATINHO_ORDER,
    PHONE_CHECKS,
    WAFER_ORDER,
    ZEZINHO_TARGETS,
    ZEZINHO_WEIGHTS,
    create_default_registry,
)
from game.domain.visit import VisitSession


class ExhibitsDomainTestCase(unittest.TestCase):
    """Valida regras puras, erros e normalização defensiva das 10 oficinas."""

    def setUp(self) -> None:
        self.registry = create_default_registry()

    def test_all_ten_exhibits_normalize_corrupted_state_safely(self) -> None:
        """Restaura estado válido mesmo diante de dicionários vazios ou corrompidos."""
        for room_number in range(1, 11):
            exhibit = self.registry.for_room(room_number)
            with self.subTest(room_number=room_number):
                self.assertEqual(exhibit.normalize_state({}), exhibit.initial_state())
                self.assertEqual(exhibit.normalize_state({"bad": "data"}), exhibit.initial_state())
                self.assertEqual(exhibit.normalize_state(None), exhibit.initial_state())  # type: ignore[arg-type]

    def test_loom_completes_pattern_and_flags_mistakes(self) -> None:
        """Sala 01: detecta furo incorreto e conclui quando todas as 5 linhas batem."""
        loom = self.registry.for_room(1)
        state = loom.initial_state()

        wrong = loom.apply_move(state, 0)
        self.assertTrue(wrong.is_mistake)
        self.assertFalse(wrong.completed)

        state = loom.initial_state()
        completed = False
        for r, row in enumerate(LOOM_PATTERN):
            for c, bit in enumerate(row):
                if bit:
                    outcome = loom.apply_move(state, r * 6 + c)
                    self.assertFalse(outcome.is_mistake)
                    state = outcome.state
                    completed = outcome.completed
        self.assertTrue(completed)

    def test_eniac_enforces_sequence_and_completes(self) -> None:
        """Sala 02: rejeita painel fora de ordem e conclui na sequência das 7 etapas."""
        eniac = self.registry.for_room(2)
        state = eniac.initial_state()

        wrong = eniac.apply_move(state, 2)
        self.assertTrue(wrong.is_mistake)

        for move in (0, 1, 1, 1, 2, 3, 3, 4, 4):
            outcome = eniac.apply_move(state, move)
            self.assertFalse(outcome.is_mistake)
            state = outcome.state
        self.assertTrue(outcome.completed)

    def test_shrink_requires_hottest_tube_and_wafer_order(self) -> None:
        """Sala 03: exige trocar a válvula mais quente e gravar o silício em ordem."""
        shrink = self.registry.for_room(3)
        state = shrink.initial_state()

        self.assertTrue(shrink.apply_move(state, 2).is_mistake)
        for hottest in (1, 3, 0, 2):
            outcome = shrink.apply_move(state, hottest)
            self.assertFalse(outcome.is_mistake)
            state = outcome.state

        self.assertTrue(shrink.apply_move(state, 0).is_mistake)
        for block in WAFER_ORDER:
            outcome = shrink.apply_move(state, block)
            self.assertFalse(outcome.is_mistake)
            state = outcome.state

        final = shrink.apply_move(state, 0)
        self.assertTrue(final.completed)
        self.assertTrue(final.state["chip"])

    def test_zezinho_resets_switches_between_stages_and_completes(self) -> None:
        """Sala 04: desliga as 8 chaves a cada rodada e valida as três metas binárias."""
        zezinho = self.registry.for_room(4)
        state = zezinho.initial_state()

        self.assertTrue(zezinho.apply_move(state, 8).is_mistake)
        for stage_idx, target in enumerate(ZEZINHO_TARGETS):
            for bit_idx, weight in enumerate(ZEZINHO_WEIGHTS):
                if target & weight:
                    state = zezinho.apply_move(state, bit_idx).state
            outcome = zezinho.apply_move(state, 8)
            self.assertFalse(outcome.is_mistake)
            state = outcome.state
            if stage_idx < 2:
                self.assertEqual(state["bits"], [0] * 8)
        self.assertTrue(outcome.completed)

    def test_patinho_feio_loads_tapes_and_executes_program(self) -> None:
        """Sala 05: exige ordem correta das fitas e executa 5 + 3 = 8."""
        patinho = self.registry.for_room(5)
        state = patinho.initial_state()

        self.assertTrue(patinho.apply_move(state, 0).is_mistake)
        for tape_idx in PATINHO_ORDER:
            outcome = patinho.apply_move(state, tape_idx)
            self.assertFalse(outcome.is_mistake)
            state = outcome.state
        for _ in range(3):
            outcome = patinho.apply_move(state, 0)
            self.assertFalse(outcome.is_mistake)
            state = outcome.state
        self.assertTrue(outcome.completed)
        self.assertEqual(state["out"], 8)

    def test_micro_installs_all_parts_and_powers_on(self) -> None:
        """Sala 06: rejeita encaixe errado, instala as 4 peças e liga o micro."""
        micro = self.registry.for_room(6)
        state = micro.initial_state()

        self.assertTrue(micro.apply_move(state, 4).is_mistake)
        for pos, part in enumerate(MICRO_SLOT_ORDER):
            state = micro.apply_move(state, part).state
            outcome = micro.apply_move(state, 4 + pos)
            self.assertFalse(outcome.is_mistake)
            state = outcome.state
        final = micro.apply_move(state, 0)
        self.assertTrue(final.completed)
        self.assertTrue(final.state["on"])

    def test_network_urna_smartphone_and_robot_complete(self) -> None:
        """Salas 07 a 10: validam rotas, boletim, diagnóstico e programação do robô."""
        net = self.registry.for_room(7)
        state = net.initial_state()
        self.assertTrue(net.apply_move(state, 8).is_mistake)
        for idx, rotations in ((0, 1), (2, 3), (3, 1), (4, 1), (5, 2), (6, 1), (7, 1)):
            for _ in range(rotations):
                state = net.apply_move(state, idx).state
        self.assertTrue(net.apply_move(state, 8).completed)

        urna = self.registry.for_room(8)
        state = urna.initial_state()
        for move in (8, 8, 11, 8, 7, 11, 12, 11):
            outcome = urna.apply_move(state, move)
            self.assertFalse(outcome.is_mistake)
            state = outcome.state
        self.assertTrue(urna.apply_move(state, 0).is_mistake)
        self.assertTrue(urna.apply_move(state, 2).completed)

        phone = self.registry.for_room(9)
        state = phone.initial_state()
        self.assertTrue(phone.apply_move(state, 0).is_mistake)
        for _, _, expected_part, _ in PHONE_CHECKS:
            outcome = phone.apply_move(state, expected_part)
            self.assertFalse(outcome.is_mistake)
            state = outcome.state
        self.assertTrue(outcome.completed)

        robot = self.registry.for_room(10)
        state = robot.initial_state()
        self.assertTrue(robot.apply_move(state, 6).is_mistake)
        routes = (
            (3, 3, 0, 0),
            (0, 3, 3, 0, 0, 3),
            (0, 3, 3, 0, 0, 1, 1),
        )
        for route in routes:
            for d in route:
                state = robot.apply_move(state, d).state
            outcome = robot.apply_move(state, 6)
            self.assertFalse(outcome.is_mistake)
            state = outcome.state
        self.assertTrue(outcome.completed)


class VisitSessionTestCase(unittest.TestCase):
    """Testa imutabilidade, desbloqueio progressivo e migrações de VisitSession."""

    def test_apply_is_immutable_and_locks_future_rooms(self) -> None:
        """Transições retornam nova sessão sem mutar a anterior e bloqueiam salas trancadas."""
        initial = VisitSession.create()
        on_map = initial.apply("map")
        self.assertEqual(initial.page, "home")
        self.assertEqual(on_map.page, "map")

        locked = on_map.apply("room/1")
        self.assertEqual(locked.page, "map")
        self.assertIn("carimbe", locked.hint.lower())

        opened = on_map.apply("room/0")
        self.assertEqual(opened.page, "intro")
        self.assertEqual(opened.room, 1)

    def test_from_dict_migrates_legacy_room10_state(self) -> None:
        """Migra saves antigos da Sala 10 sem fila de comandos para o estado do robô."""
        data = VisitSession.create().to_dict()
        data["states"][9] = {"assign": {}}
        migrated = VisitSession.from_dict(data)
        self.assertIn("queue", migrated.room_state(10))


if __name__ == "__main__":
    unittest.main()
