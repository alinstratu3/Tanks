"""Tests for match completion and restart behavior."""

from __future__ import annotations

import os
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from tanksgame.config import TILE_SIZE, WINNING_SCORE
from tanksgame.game import TanksGame
from tanksgame.theme import make_random_theme


class MatchRuleTests(unittest.TestCase):
	def setUp(self) -> None:
		pygame.init()
		self.game = TanksGame()

	def tearDown(self) -> None:
		pygame.quit()

	def test_each_player_wins_at_three_captures(self) -> None:
		for player_number, winner in enumerate(self.game.players, start=1):
			with self.subTest(player_number=player_number):
				self.game.reset()
				winner.score = WINNING_SCORE - 1
				winner.x, winner.y = self.game.flag

				self.game.update(1 / 60)

				self.assertTrue(self.game.game_over)
				self.assertEqual(self.game.winner_message, f"Player {player_number} won")
				self.assertEqual(winner.score, WINNING_SCORE)

	def test_restart_generates_a_new_maze_and_clears_winner(self) -> None:
		fresh_maze = {(0, 0), (1, 0), (2, 0)}
		previous_theme = self.game.theme
		fresh_theme = make_random_theme(self.game.theme)
		with patch("tanksgame.game.make_random_walls", return_value=fresh_maze) as generator:
			with patch("tanksgame.game.make_random_theme", return_value=fresh_theme) as theme_generator:
				self.game.game_over = True
				self.game.winner_message = "Player 1 won"
				self.game.reset()

		generator.assert_called_once_with()
		theme_generator.assert_called_once_with(previous_theme)
		self.assertEqual(self.game.walls, fresh_maze)
		self.assertEqual(self.game.theme, fresh_theme)
		self.assertFalse(self.game.game_over)
		self.assertEqual(self.game.winner_message, "")
		self.assertTrue(all(player.score == 0 for player in self.game.players))
		self.assertEqual(
			[player.color for player in self.game.players],
			[fresh_theme.player_one, fresh_theme.player_two],
		)


class ComputerOpponentTests(unittest.TestCase):
	def setUp(self) -> None:
		pygame.init()
		self.game = TanksGame(against_computer=True)

	def tearDown(self) -> None:
		pygame.quit()

	def test_computer_moves_toward_flag_without_keyboard_input(self) -> None:
		computer = self.game.players[1]
		self.game.walls = set()
		self.game.flag = computer.spawn[0] - TILE_SIZE, computer.y
		start_x = computer.x

		self.game.update(0.05)

		self.assertLess(computer.x, start_x)
		self.assertEqual(computer.y, computer.spawn[1])

	def test_computer_can_fire_at_aligned_player(self) -> None:
		computer, player = self.game.players[1], self.game.players[0]
		self.game.walls = set()
		computer.x, computer.y = 300, 300
		player.x, player.y = 300, 200
		self.game.flag = computer.x, computer.y

		self.game.update(1 / 60)

		self.assertTrue(any(bullet.owner is computer for bullet in self.game.bullets))

	def test_computer_wins_with_mode_specific_message(self) -> None:
		computer = self.game.players[1]
		computer.score = WINNING_SCORE - 1
		computer.x, computer.y = self.game.flag

		self.game.update(1 / 60)

		self.assertTrue(self.game.game_over)
		self.assertEqual(self.game.winner_message, "Computer won")


if __name__ == "__main__":
	unittest.main()
