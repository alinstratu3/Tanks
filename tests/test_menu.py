"""Tests for opening-menu keyboard navigation."""

from __future__ import annotations

import os
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from tanksgame.menu import MainMenu


class MainMenuTests(unittest.TestCase):
	def setUp(self) -> None:
		self.menu = MainMenu()

	def tearDown(self) -> None:
		pygame.quit()

	def test_new_game_can_start_computer_mode(self) -> None:
		events = [
			[pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)],
			[
				pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN),
				pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN),
			],
		]
		with patch("pygame.event.get", side_effect=events), patch.object(self.menu, "_draw"):
			mode = self.menu.run()

		self.assertEqual(mode, "computer")

	def test_quit_option_returns_no_game_mode(self) -> None:
		events = [
			[
				pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN),
				pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN),
			]
		]
		with patch("pygame.event.get", side_effect=events), patch.object(self.menu, "_draw"):
			mode = self.menu.run()

		self.assertIsNone(mode)


if __name__ == "__main__":
	unittest.main()
