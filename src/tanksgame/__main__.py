"""Allow launching the game with ``python -m tanksgame``."""

import pygame

from .game import TanksGame
from .menu import MainMenu


def main() -> None:
	"""Show the opening menu and start the selected game mode."""
	while True:
		mode = MainMenu().run()
		if mode is None:
			pygame.quit()
			return
		TanksGame(against_computer=mode == "computer").run()


if __name__ == "__main__":
	main()
