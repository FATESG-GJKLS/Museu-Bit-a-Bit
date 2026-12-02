"""Testes das regras, persistência e entradas reais do event loop (sem tela)."""
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import json
from pathlib import Path
import tempfile
import unittest
import pygame

from game.model import Loom, Eniac, Storage, PATTERN, ROWS, COLS, TABLE
from game.controls import Controls, LEFT, RIGHT, ACT, ACTIONS
from game.app import App


class RulesTests(unittest.TestCase):
    def test_loom_mistake_can_be_corrected_without_losing_other_holes(self):
        loom = Loom()
        loom.cursor = 2
        self.assertEqual(loom.interact()[0], "ok")
        loom.cursor = 0
        self.assertEqual(loom.interact()[0], "hint")
        loom.interact()
        self.assertEqual(loom.cells[0], [0, 0, 1, 0, 0, 0])
        loom.cursor = 3
        self.assertEqual(loom.interact()[0], "row")
        self.assertTrue(loom.woven[0])
        self.assertEqual(loom.cursor, COLS)

    def test_loom_all_rows_and_return_to_museum(self):
        loom = Loom()
        code = ""
        for r in range(ROWS):
            for c in range(COLS):
                if PATTERN[r][c]:
                    loom.cursor = r*COLS+c
                    code = loom.interact()[0]
        self.assertEqual(code, "complete")
        self.assertTrue(loom.complete)
        loom.cursor = ROWS*COLS
        self.assertEqual(loom.interact()[0], "back")
        loom.move(1)
        self.assertEqual(loom.cursor, 0)
        loom.move(-1)
        self.assertEqual(loom.cursor, ROWS*COLS)

    def test_loom_can_complete_in_any_row_order(self):
        loom = Loom()
        for r in (3, 1, 4, 2, 0):
            for c in range(COLS):
                if PATTERN[r][c]:
                    loom.cursor = r*COLS+c
                    loom.interact()
        self.assertTrue(loom.complete)
        self.assertTrue(Loom.restore(loom.export()).complete)

    def test_eniac_wrong_cable_returns_without_erasing_completed_work(self):
        machine = Eniac()
        machine.interact()
        machine.station = 1
        for _ in range(3):
            machine.interact()
        machine.station = 2
        machine.interact()
        self.assertTrue(machine.carrying)
        machine.station = 0
        self.assertEqual(machine.interact()[0], "hint")
        self.assertEqual(machine.step, 2)
        self.assertEqual(machine.knob, 3)
        machine.station = 2
        machine.interact()
        machine.station = 3
        machine.interact()
        machine.interact()
        machine.station = 2
        machine.interact()
        self.assertEqual(machine.step, 4)
        machine.station = 3
        machine.interact()
        machine.station = 4
        machine.interact()
        self.assertEqual(machine.interact()[0], "complete")
        self.assertEqual(TABLE, ((1, 3), (2, 5), (3, 7), (4, 9)))

    def test_roundtrip_every_eniac_checkpoint(self):
        machine = Eniac()
        while not machine.complete:
            machine.station = machine.task[0]
            machine.interact()
            restored = Eniac.restore(machine.export())
            self.assertEqual(restored, machine)

    def test_corrupt_progress_resets_safely(self):
        for data in (None, [], {"cells": [[8]]}, {"cursor": "x"}):
            self.assertEqual(Loom.restore(data), Loom())
        for data in (None, [], {"step": -1}, {"step": 7, "knob": 0}, {"station": "a"}):
            self.assertEqual(Eniac.restore(data), Eniac())

    def test_save_roundtrip_and_invalid_json(self):
        with tempfile.TemporaryDirectory() as directory:
            store = Storage(directory)
            payload = {"loom": Loom().export(), "stamps": [1], "name": "Válvula"}
            self.assertTrue(store.save(payload))
            self.assertEqual(store.load(), payload)
            self.assertFalse(store.path.with_suffix(".tmp").exists())
            store.path.write_text("invalid", encoding="utf8")
            self.assertEqual(store.load(), {})
            # Uma pasta com o nome do arquivo simula um destino impossível de substituir.
            store.path.unlink()
            store.path.mkdir()
            self.assertFalse(store.save(payload))
            self.assertTrue(store.error)


class InputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.display.set_mode((640, 400))

    def setUp(self):
        self.controls = Controls()

    def event(self, kind, **kwargs):
        return self.controls.event(pygame.event.Event(kind, kwargs))

    def test_keyboard_three_actions_and_no_auto_interact(self):
        for key, action in ((pygame.K_LEFT, LEFT), (pygame.K_RIGHT, RIGHT), (pygame.K_SPACE, ACT)):
            self.assertEqual(self.event(pygame.KEYDOWN, key=key), [action])
            self.assertEqual(self.event(pygame.KEYDOWN, key=key, repeat=True), [])
            self.event(pygame.KEYUP, key=key)
        self.event(pygame.KEYDOWN, key=pygame.K_SPACE)
        self.assertEqual(self.controls.repeat(3), [])

    def test_axis_deadzone_release_and_direction_repeat(self):
        self.assertEqual(self.event(pygame.JOYAXISMOTION, instance_id=7, axis=0, value=0.3), [])
        self.assertEqual(self.event(pygame.JOYAXISMOTION, instance_id=7, axis=0, value=-0.9), [LEFT])
        self.assertEqual(self.controls.repeat(0.6), [LEFT])
        self.event(pygame.JOYAXISMOTION, instance_id=7, axis=0, value=0.1)
        self.assertEqual(self.controls.repeat(2), [])
        self.assertEqual(self.event(pygame.JOYAXISMOTION, instance_id=7, axis=1, value=0.9), [])

    def test_hat_button_and_disconnect_release(self):
        self.assertEqual(self.event(pygame.JOYHATMOTION, instance_id=7, hat=0, value=(1, 0)), [RIGHT])
        self.assertEqual(self.event(pygame.JOYBUTTONDOWN, instance_id=7, button=0), [ACT])
        self.assertEqual(self.controls.repeat(1), [RIGHT])
        self.event(pygame.JOYDEVICEREMOVED, instance_id=7)
        self.assertEqual(self.controls.repeat(4), [])

    def test_remap_any_three_external_buttons(self):
        self.controls.begin_capture("pad")
        for index in (5, 7, 9):
            result = self.controls.capture_event(pygame.event.Event(
                pygame.JOYBUTTONDOWN, instance_id=7, button=index))
        self.assertEqual(result, "saved")
        for index, action in zip((5, 7, 9), ACTIONS):
            self.assertEqual(self.event(pygame.JOYBUTTONDOWN, instance_id=7, button=index), [action])
            self.event(pygame.JOYBUTTONUP, instance_id=7, button=index)
        restored = Controls(self.controls.export())
        self.assertEqual(restored.pad, self.controls.pad)

    def test_keyboard_remap_rejects_duplicate_and_is_atomic(self):
        old = self.controls.keys.copy()
        self.controls.begin_capture("keys")
        for key in (pygame.K_a, pygame.K_a):
            self.controls.capture_event(pygame.event.Event(pygame.KEYDOWN, key=key))
        self.assertEqual(len(self.controls.capture["bindings"]), 1)
        self.assertTrue(self.controls.capture["message"])
        self.assertEqual(self.controls.keys, old)
        self.controls.cancel_capture()
        self.controls.begin_capture("keys")
        for key in (pygame.K_a, pygame.K_d, pygame.K_f):
            self.controls.capture_event(pygame.event.Event(pygame.KEYDOWN, key=key))
        self.assertEqual(self.controls.keys, {LEFT: pygame.K_a, RIGHT: pygame.K_d, ACT: pygame.K_f})

    def test_focus_loss_never_leaves_stuck_direction(self):
        self.event(pygame.KEYDOWN, key=pygame.K_LEFT)
        self.event(pygame.WINDOWFOCUSLOST)
        self.assertEqual(self.controls.repeat(2), [])


class VisitTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.app = App(Storage(self.directory.name), (960, 600))
        self.external = False

    def tearDown(self):
        self.directory.cleanup()

    def press(self, action):
        if self.external:
            index = {LEFT: 5, RIGHT: 7, ACT: 9}[action]
            self.app.process_event(pygame.event.Event(pygame.JOYBUTTONDOWN, instance_id=7, button=index))
            self.app.process_event(pygame.event.Event(pygame.JOYBUTTONUP, instance_id=7, button=index))
        else:
            key = {LEFT: pygame.K_LEFT, RIGHT: pygame.K_RIGHT, ACT: pygame.K_SPACE}[action]
            self.app.process_event(pygame.event.Event(pygame.KEYDOWN, key=key))
            self.app.process_event(pygame.event.Event(pygame.KEYUP, key=key))
        for _ in range(45):
            self.app.update(0.05)

    def test_entire_visit_only_three_keys_and_persisted_stamps(self):
        self.complete_visit()

    def test_entire_visit_with_three_remapped_gamepad_buttons(self):
        self.app.controls.begin_capture("pad")
        for index in (5, 7, 9):
            self.app.process_event(pygame.event.Event(pygame.JOYBUTTONDOWN, instance_id=7, button=index))
        self.external = True
        self.complete_visit()

    def complete_visit(self):
        self.press(ACT)  # Sala 1.
        self.assertEqual(self.app.mode, "intro")
        self.press(ACT)
        while not self.app.loom.complete:
            r, c = divmod(self.app.loom.cursor, COLS)
            if PATTERN[r][c] and not self.app.loom.cells[r][c]:
                self.press(ACT)
            else:
                self.press(RIGHT)
        self.press(ACT)  # Observar o resultado pelo tempo desejado e receber o selo.
        self.assertEqual(self.app.mode, "learn")
        self.press(ACT)  # Visitar sala 2.
        self.press(ACT)
        while not self.app.eniac.complete:
            expected = self.app.eniac.task[0]
            while self.app.eniac.station != expected:
                self.press(RIGHT)
            self.press(ACT)
        self.press(ACT)
        self.assertEqual(self.app.mode, "learn")
        self.press(ACT)
        self.assertEqual(self.app.mode, "passport")
        self.assertEqual(self.app.stamps, {1, 2})
        restored = App(Storage(self.directory.name), (960, 600))
        self.assertEqual(restored.stamps, {1, 2})
        self.assertTrue(restored.loom.complete)
        self.assertTrue(restored.eniac.complete)

    def test_partial_visit_can_leave_and_resume(self):
        self.press(ACT)
        self.press(ACT)
        self.press(RIGHT)
        self.press(RIGHT)
        self.press(ACT)
        for _ in range(3):
            self.press(LEFT)
        self.assertEqual(self.app.loom.cursor, ROWS*COLS)
        self.press(ACT)
        self.assertEqual(self.app.mode, "menu")
        restored = App(Storage(self.directory.name), (960, 600))
        self.assertEqual(restored.loom.cells[0][2], 1)

    def test_all_screens_fit_canvas_with_large_text(self):
        for large in (False, True):
            self.app.ui.large = large
            for mode in ("menu", "intro", "loom", "eniac", "learn", "passport", "settings"):
                for room in (1, 2):
                    self.app.mode, self.app.room = mode, room
                    self.app.draw()
                    self.assertFalse(self.app.ui.issues, (mode, room, large, self.app.ui.issues))
            self.app.mode = "settings"
            self.app.controls.begin_capture("pad")
            self.app.draw()
            self.assertFalse(self.app.ui.issues)
            self.app.controls.cancel_capture()

    def test_mouse_and_touch_use_only_the_three_footer_actions(self):
        self.app.draw()
        self.app.present()
        self.assertEqual(self.app.pointer_action((400, 760)), None)  # Fora da janela reduzida.
        self.assertEqual(self.app.pointer_action((700, 565)), ACT)
        self.assertIsNone(self.app.pointer_action((100, 200)))


if __name__ == "__main__":
    unittest.main()
