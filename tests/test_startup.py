"""Inicialização real em processo isolado, sem o diretório do jogo em sys.path."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import pygame


ROOT = Path(__file__).resolve().parent.parent
PYGAME_PARENT = str(Path(pygame.__file__).resolve().parent.parent)
RUN_ISOLATED = """
import os
import runpy
import sys
package_parent, entry = sys.argv[1:3]
app_directory = os.path.normcase(os.path.dirname(os.path.abspath(entry)))
sys.path = [p for p in sys.path if p and os.path.normcase(os.path.abspath(p)) != app_directory]
sys.path.insert(0, package_parent)
sys.argv = [entry] + sys.argv[3:]
runpy.run_path(entry, run_name="__main__")
"""


class StartupTests(unittest.TestCase):
    def launch(self, entry, directory):
        env = os.environ.copy()
        env.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
                   MUSEU_BIT_A_BIT_DATA=str(Path(directory)/"save"),
                   PYGAME_HIDE_SUPPORT_PROMPT="1")
        return subprocess.run(
            [sys.executable, "-I", "-c", RUN_ISOLATED, PYGAME_PARENT,
             str(entry), "--smoke-test"],
            cwd=directory, env=env, capture_output=True, text=True, timeout=30,
        )

    def test_isolated_start_renders_from_another_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.launch(ROOT/"main.py", directory)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)

    def test_moved_game_with_spaces_and_accents_starts(self):
        with tempfile.TemporaryDirectory() as directory:
            moved = Path(directory)/"Museu jogável com espaços"
            moved.mkdir()
            shutil.copy2(ROOT/"main.py", moved/"main.py")
            for folder in ("game", "assets"):
                shutil.copytree(ROOT/folder, moved/folder,
                                ignore=shutil.ignore_patterns("__pycache__"))
            result = self.launch(moved/"main.py", directory)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)

    def test_incomplete_package_explains_how_to_fix_it(self):
        with tempfile.TemporaryDirectory() as directory:
            entry = Path(directory)/"main.py"
            shutil.copy2(ROOT/"main.py", entry)
            result = self.launch(entry, directory)
            self.assertEqual(result.returncode, 1)
            self.assertIn("pasta game", result.stdout)
            self.assertIn("Extraia todo o ZIP", result.stdout)
            self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
