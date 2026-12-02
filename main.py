"""Inicie com: python main.py"""
import argparse
import os
import sys

# O Python embutido pode iniciar sem incluir a pasta do script em sys.path.
# Use sempre a localização deste arquivo, independentemente da pasta atual.
GAME_DIRECTORY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, GAME_DIRECTORY)

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS", "1")


def classic():
    parser = argparse.ArgumentParser(description="Museu Bit a Bit · MVP em Pygame")
    parser.add_argument("--smoke-test", action="store_true", help="Abre e renderiza 12 quadros, depois encerra.")
    args = parser.parse_args()
    if not os.path.isfile(os.path.join(GAME_DIRECTORY, "game", "app.py")):
        print("Pacote incompleto: a pasta game precisa ficar junto de main.py.")
        print("Extraia todo o ZIP antes de iniciar o jogo.")
        return 1
    try:
        import pygame
    except ImportError:
        print("Instale a dependência: python -m pip install -r requirements.txt")
        return 1
    from game.app import App
    try:
        app = App()
        app.run(frame_limit=12 if args.smoke_test else None)
    except pygame.error as error:
        print(f"Não foi possível abrir a janela do jogo: {error}")
        return 1
    finally:
        pygame.quit()
    return 0


if __name__ == "__main__":
    if "--classic" in sys.argv or "--smoke-test" in sys.argv:
        if "--classic" in sys.argv:
            sys.argv.remove("--classic")
        sys.exit(classic())
    from game.server import run
    try:
        run()
    except OSError as error:
        sys.exit(f"Não foi possível iniciar o museu: {error}")
