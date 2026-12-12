"""Tests for match completion and restart behavior."""

from __future__ import annotations

import os
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from tanksgame.config import GRID_HEIGHT, GRID_WIDTH, TILE_SIZE, WINNING_SCORE
from tanksgame.game import TanksGame
from tanksgame.level import cell_center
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
				self.game.flag_carrier = winner
				winner.x, winner.y = winner.spawn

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

	def test_tank_collision_respawns_both_players_without_losing_score(self) -> None:
		first, second = self.game.players
		first.score, second.score = 1, 2
		first.x, first.y = 500, 400
		second.x, second.y = 525, 400

		self.game.update(0)

		self.assertEqual((first.x, first.y), first.spawn)
		self.assertEqual((second.x, second.y), second.spawn)
		self.assertEqual((first.score, second.score), (1, 2))
		self.assertIn("collided", self.game.notice)

	def test_reaching_the_flag_picks_it_up_without_scoring(self) -> None:
		player = self.game.players[0]
		player.x, player.y = self.game.flag

		self.game.update(1 / 60)

		self.assertIs(self.game.flag_carrier, player)
		self.assertEqual(player.score, 0)
		self.assertEqual(self.game.flag_position(), (player.x, player.y))

	def test_carried_flag_scores_at_own_base_and_relocates(self) -> None:
		player = self.game.players[0]
		self.game.flag = cell_center(5, 5)
		self.game.flag_carrier = player
		player.x, player.y = player.spawn

		with patch.object(self.game, "relocate_flag", wraps=self.game.relocate_flag) as relocate:
			self.game.update(1 / 60)

		relocate.assert_called_once_with()
		self.assertEqual(player.score, 1)
		self.assertIsNone(self.game.flag_carrier)
		self.assertNotIn(self.game.flag, {tank.spawn for tank in self.game.players})
		self.assertFalse(self.game.game_over)

	def test_carrier_does_not_score_at_rival_base(self) -> None:
		player, rival = self.game.players
		self.game.flag_carrier = player
		rival.x, rival.y = cell_center(7, 5)
		player.x, player.y = rival.spawn

		self.game.update(1 / 60)

		self.assertEqual(player.score, 0)
		self.assertIs(self.game.flag_carrier, player)

	def test_hit_carrier_drops_flag_where_it_was_hit(self) -> None:
		player, rival = self.game.players
		self.game.walls = set()
		drop_cell = (6, 5)
		player.x, player.y = cell_center(*drop_cell)
		rival.x, rival.y = cell_center(9, 5)
		self.game.flag_carrier = player
		rival.facing = (-1.0, 0.0)
		self.game.fire(rival)

		for _ in range(30):
			self.game.update(1 / 60)
			if self.game.flag_carrier is None:
				break

		self.assertIsNone(self.game.flag_carrier)
		self.assertEqual(self.game.flag, cell_center(*drop_cell))
		self.assertEqual((player.x, player.y), player.spawn)
		self.assertIn("dropped the flag", self.game.notice)

	def test_flag_dropped_on_a_base_is_relocated(self) -> None:
		player, rival = self.game.players
		player.x, player.y = rival.spawn
		self.game.flag_carrier = player

		self.game.drop_flag()

		self.assertIsNone(self.game.flag_carrier)
		self.assertNotIn(self.game.flag, {player.spawn, rival.spawn})

	def test_collision_makes_carrier_drop_flag(self) -> None:
		first, second = self.game.players
		self.game.flag_carrier = first
		first.x, first.y = cell_center(7, 5)
		second.x, second.y = first.x + 20, first.y

		self.game.update(0)

		self.assertIsNone(self.game.flag_carrier)
		self.assertEqual(self.game.flag, cell_center(7, 5))
		self.assertEqual(first.score, 0)

	def test_restart_clears_carried_flag(self) -> None:
		self.game.flag_carrier = self.game.players[0]

		self.game.reset()

		self.assertIsNone(self.game.flag_carrier)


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
		self.assertLess(start_x - computer.x, 170 * 0.05)
		self.assertEqual(computer.y, computer.spawn[1])

	def test_computer_navigates_square_by_square_around_walls(self) -> None:
		computer = self.game.players[1]
		self.game.walls = {
			(column, row)
			for column in range(GRID_WIDTH)
			for row in range(GRID_HEIGHT)
			if column in (0, GRID_WIDTH - 1) or row in (0, GRID_HEIGHT - 1)
		}
		self.game.walls.add((13, 10))
		computer.x, computer.y = cell_center(14, 10)
		goal = cell_center(12, 10)
		self.game.flag = goal

		for _ in range(160):
			self.game.update(1 / 60)
			if self.game.flag_carrier is computer:
				break

		self.assertIs(self.game.flag_carrier, computer)
		self.assertEqual(computer.score, 0)
		self.assertEqual((computer.x, computer.y), goal)

	def test_computer_carries_flag_home_to_score(self) -> None:
		computer, player = self.game.players[1], self.game.players[0]
		self.game.walls = {
			(column, row)
			for column in range(GRID_WIDTH)
			for row in range(GRID_HEIGHT)
			if column in (0, GRID_WIDTH - 1) or row in (0, GRID_HEIGHT - 1)
		}
		player.x, player.y = cell_center(2, 2)
		computer.x, computer.y = cell_center(11, 10)
		self.game.flag = cell_center(11, 10)

		for _ in range(240):
			self.game.update(1 / 60)
			if computer.score:
				break

		self.assertEqual(computer.score, 1)
		self.assertIsNone(self.game.flag_carrier)

	def test_computer_keeps_moving_to_flag_inside_same_square(self) -> None:
		computer = self.game.players[1]
		self.game.walls = set()
		self.game.flag = computer.spawn
		computer.x = computer.spawn[0] + 20
		computer.y = computer.spawn[1] + 18

		for _ in range(10):
			self.game.update(0.05)
			if computer.score:
				break

		self.assertEqual(computer.score, 1)

	def test_tanks_choose_one_axis_instead_of_moving_diagonally(self) -> None:
		self.game.walls = set()
		tank = self.game.players[0]
		start_x, start_y = tank.x, tank.y

		self.game.move_tank_direction(tank, 1, 1, 0.05)

		self.assertNotEqual(tank.x, start_x)
		self.assertEqual(tank.y, start_y)
		self.assertEqual(tank.facing, (1.0, 0.0))
		self.assertEqual(tank.movement_target, (2, 1))

	def test_human_finishes_current_square_before_turning(self) -> None:
		self.game.walls = set()
		tank = self.game.players[0]
		start_x, start_y = tank.x, tank.y

		self.game.move_tank_direction(tank, 1, 0, 0.1)
		self.game.move_tank_direction(tank, 0, 1, 0.1)
		self.assertEqual(tank.y, start_y)
		self.assertEqual(tank.x, start_x + 34)

		self.game.move_tank_direction(tank, 0, 1, 0.1)
		self.assertEqual((tank.x, tank.y), cell_center(2, 1))
		self.assertIsNone(tank.movement_target)

		self.game.move_tank_direction(tank, 0, 1, 0.1)
		self.assertEqual(tank.x, cell_center(2, 1)[0])
		self.assertGreater(tank.y, start_y)

	def test_tank_cannot_start_a_move_into_a_wall_square(self) -> None:
		tank = self.game.players[0]
		self.game.walls = {(2, 1)}
		start = tank.x, tank.y

		self.game.move_tank_direction(tank, 1, 0, 1)

		self.assertEqual((tank.x, tank.y), start)
		self.assertIsNone(tank.movement_target)

	def test_computer_can_fire_at_aligned_player(self) -> None:
		computer, player = self.game.players[1], self.game.players[0]
		self.game.walls = set()
		computer.x, computer.y = 300, 300
		player.x, player.y = 300, 200
		self.game.flag = computer.x, computer.y

		self.game.update(1 / 60)

		self.assertTrue(any(bullet.owner is computer for bullet in self.game.bullets))
		self.assertGreater(computer.cooldown, 0.42)

	def test_computer_wins_with_mode_specific_message(self) -> None:
		computer = self.game.players[1]
		computer.score = WINNING_SCORE - 1
		self.game.flag_carrier = computer
		computer.x, computer.y = computer.spawn

		self.game.update(1 / 60)

		self.assertTrue(self.game.game_over)
		self.assertEqual(self.game.winner_message, "Computer won")


if __name__ == "__main__":
	unittest.main()
