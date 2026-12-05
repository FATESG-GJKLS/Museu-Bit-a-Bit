"""Inicie com: python main.py"""
import os
import sys

# O Python embutido pode iniciar sem incluir a pasta do script em sys.path.
# Use sempre a localização deste arquivo, independentemente da pasta atual.
GAME_DIRECTORY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, GAME_DIRECTORY)


if __name__ == "__main__":
    from game.infrastructure.server import run

    try:
        run()
    except OSError as error:
        sys.exit(f"Não foi possível iniciar o museu: {error}")
