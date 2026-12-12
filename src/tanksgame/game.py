"""Game state, input handling, and simulation loop."""

from __future__ import annotations

import math
import random
import sys
from collections import deque

import pygame

from .config import (
	ARENA_X,
	ARENA_Y,
	COMPUTER_AIM_TOLERANCE,
	COMPUTER_FIRE_COOLDOWN,
	COMPUTER_SPEED,
	FPS,
	GRID_HEIGHT,
	GRID_WIDTH,
	PLAYER_ONE,
	PLAYER_TWO,
	TILE_SIZE,
	WINNING_SCORE,
)
from .entities import Bullet, Tank
from .level import cell_center, make_random_walls
from .renderer import GameRenderer
from .theme import make_random_theme


class TanksGame:
	"""Own the match state and coordinate input, simulation, and rendering."""

	def __init__(self, against_computer: bool = False) -> None:
		pygame.init()
		self.against_computer = against_computer
		self.renderer = GameRenderer()
		self.screen = self.renderer.screen
		self.clock = pygame.time.Clock()
		self.walls = make_random_walls()
		self.theme = make_random_theme()
		self.players = [
			Tank(
				"PLAYER 1",
				PLAYER_ONE,
				cell_center(1, 1),
				(pygame.K_w, pygame.K_s, pygame.K_a, pygame.K_d),
				pygame.K_SPACE,
			),
			Tank(
				"COMPUTER" if against_computer else "PLAYER 2",
				PLAYER_TWO,
				cell_center(14, 10),
				(pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT),
				pygame.K_RETURN,
			),
		]
		self._apply_tank_colors()
		self.flag = (-1, -1)
		self.flag_carrier: Tank | None = None
		self.relocate_flag()
		self.bullets: list[Bullet] = []
		self.game_over = False
		self.winner_message = ""
		self.notice = self._initial_notice()
		self.notice_timer = 4.0

	def relocate_flag(self) -> None:
		"""Choose an open tile away from the bases and, when possible, both tanks."""
		self.flag_carrier = None
		previous_flag = self.flag
		spawn_points = {tank.spawn for tank in self.players}
		candidates = [
			cell_center(column, row)
			for row in range(1, GRID_HEIGHT - 1)
			for column in range(1, GRID_WIDTH - 1)
			if (column, row) not in self.walls
			and cell_center(column, row) not in spawn_points
			and cell_center(column, row) != previous_flag
			and all(
				math.hypot(cell_center(column, row)[0] - tank.x, cell_center(column, row)[1] - tank.y)
				>= TILE_SIZE * 2
				for tank in self.players
			)
		]
		if not candidates:
			candidates = [
				cell_center(column, row)
				for row in range(1, GRID_HEIGHT - 1)
				for column in range(1, GRID_WIDTH - 1)
				if (column, row) not in self.walls
				and cell_center(column, row) not in spawn_points
				and cell_center(column, row) != previous_flag
			]
		self.flag = random.choice(candidates)

	def flag_position(self) -> tuple[float, float]:
		"""Return where the flag is: on its carrier, or on the ground."""
		if self.flag_carrier is not None:
			return self.flag_carrier.x, self.flag_carrier.y
		return self.flag

	def drop_flag(self) -> None:
		"""Leave a carried flag on the tile its carrier currently occupies."""
		if self.flag_carrier is None:
			return
		drop_point = cell_center(*self._tank_cell(self.flag_carrier))
		self.flag_carrier = None
		if drop_point in {tank.spawn for tank in self.players}:
			# Never leave the flag on a base, where it would be a free point.
			self.relocate_flag()
		else:
			self.flag = drop_point

	@staticmethod
	def _resting_at(tank: Tank, point: tuple[float, float]) -> bool:
		return (
			tank.movement_target is None
			and math.hypot(tank.x - point[0], tank.y - point[1]) < 25
		)

	def wall_at(self, x: float, y: float, radius: int) -> bool:
		"""Return whether a circular collision body overlaps any wall tile."""
		left = math.floor((x - radius - ARENA_X) / TILE_SIZE)
		right = math.floor((x + radius - ARENA_X) / TILE_SIZE)
		top = math.floor((y - radius - ARENA_Y) / TILE_SIZE)
		bottom = math.floor((y + radius - ARENA_Y) / TILE_SIZE)
		for column in range(left, right + 1):
			for row in range(top, bottom + 1):
				if (column, row) not in self.walls:
					continue
				rectangle = pygame.Rect(
					ARENA_X + column * TILE_SIZE,
					ARENA_Y + row * TILE_SIZE,
					TILE_SIZE,
					TILE_SIZE,
				)
				closest_x = max(rectangle.left, min(x, rectangle.right))
				closest_y = max(rectangle.top, min(y, rectangle.bottom))
				if (x - closest_x) ** 2 + (y - closest_y) ** 2 < radius**2:
					return True
		return False

	def move_tank(self, tank: Tank, keys: pygame.key.ScancodeWrapper, dt: float) -> None:
		up, down, left, right = tank.controls
		dx = float(keys[right]) - float(keys[left])
		dy = float(keys[down]) - float(keys[up])
		self.move_tank_direction(tank, dx, dy, dt)

	def _tank_cell(self, tank: Tank) -> tuple[int, int]:
		return (
			math.floor((tank.x - ARENA_X) / TILE_SIZE),
			math.floor((tank.y - ARENA_Y) / TILE_SIZE),
		)

	def move_tank_direction(
		self,
		tank: Tank,
		dx: float,
		dy: float,
		dt: float,
		speed: float = 170,
	) -> None:
		"""Move between adjacent tile centers, completing a tile before turning."""
		if tank.movement_target is None:
			current_cell = self._tank_cell(tank)
			current_center = cell_center(*current_cell)
			if math.hypot(tank.x - current_center[0], tank.y - current_center[1]) > 0.1:
				tank.movement_target = current_cell
			else:
				if dx and dy:
					if abs(dx) >= abs(dy):
						dy = 0
					else:
						dx = 0
				length = math.hypot(dx, dy)
				if length == 0:
					return
				dx, dy = dx / length, dy / length
				tank.facing = (dx, dy)
				next_cell = (current_cell[0] + round(dx), current_cell[1] + round(dy))
				if (
					not 0 <= next_cell[0] < GRID_WIDTH
					or not 0 <= next_cell[1] < GRID_HEIGHT
					or next_cell in self.walls
				):
					return
				tank.movement_target = next_cell

		target_x, target_y = cell_center(*tank.movement_target)
		delta_x, delta_y = target_x - tank.x, target_y - tank.y
		if abs(delta_x) >= abs(delta_y):
			delta_y = 0
		else:
			delta_x = 0
		distance_to_center = math.hypot(delta_x, delta_y)
		if distance_to_center <= 0.1:
			tank.x, tank.y = target_x, target_y
			tank.movement_target = None
			return

		dx, dy = delta_x / distance_to_center, delta_y / distance_to_center
		tank.facing = (dx, dy)
		distance = min(speed * dt, distance_to_center)
		next_x = tank.x + dx * distance
		next_y = tank.y + dy * distance
		if self.wall_at(next_x, next_y, tank.radius):
			tank.movement_target = None
			return
		tank.x, tank.y = next_x, next_y
		if distance >= distance_to_center - 0.1:
			tank.x, tank.y = target_x, target_y
			tank.movement_target = None

	def _computer_goal(self, tank: Tank) -> tuple[float, float]:
		"""Head home while carrying the flag; otherwise go after the flag."""
		if self.flag_carrier is tank:
			return tank.spawn
		return self.flag_position()

	def _computer_direction(self, tank: Tank) -> tuple[float, float]:
		"""Return a direction toward the current goal along a shortest open-tile route."""
		target = self._computer_goal(tank)
		start = self._tank_cell(tank)
		goal = (
			math.floor((target[0] - ARENA_X) / TILE_SIZE),
			math.floor((target[1] - ARENA_Y) / TILE_SIZE),
		)
		if start == goal:
			dx, dy = target[0] - tank.x, target[1] - tank.y
			if abs(dx) >= abs(dy):
				dy = 0
			else:
				dx = 0
			distance = math.hypot(dx, dy)
			if distance == 0:
				return 0.0, 0.0
			return dx / distance, dy / distance

		frontier = deque([start])
		previous: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
		while frontier and goal not in previous:
			column, row = frontier.popleft()
			for neighbor in (
				(column - 1, row),
				(column + 1, row),
				(column, row - 1),
				(column, row + 1),
			):
				x, y = neighbor
				if (
					neighbor in previous
					or not 0 <= x < GRID_WIDTH
					or not 0 <= y < GRID_HEIGHT
					or neighbor in self.walls
				):
					continue
				previous[neighbor] = (column, row)
				frontier.append(neighbor)
		if goal not in previous:
			return 0.0, 0.0

		step = goal
		while previous[step] != start:
			parent = previous[step]
			if parent is None:
				return 0.0, 0.0
			step = parent
		target_x, target_y = cell_center(*step)
		if step == goal:
			target_x, target_y = target
		dx, dy = target_x - tank.x, target_y - tank.y
		if abs(dx) >= abs(dy):
			dy = 0
		else:
			dx = 0
		distance = math.hypot(dx, dy)
		if distance == 0:
			return 0.0, 0.0
		return dx / distance, dy / distance

	def _move_computer_tank(self, tank: Tank, dt: float) -> None:
		if tank.movement_target is None:
			dx, dy = self._computer_direction(tank)
		else:
			dx, dy = 0.0, 0.0
		self.move_tank_direction(tank, dx, dy, dt, speed=COMPUTER_SPEED)

	def _computer_try_fire(self, tank: Tank, target: Tank) -> None:
		"""Fire at the player when a clear horizontal or vertical shot is available."""
		delta_x, delta_y = target.x - tank.x, target.y - tank.y
		if abs(delta_x) <= COMPUTER_AIM_TOLERANCE:
			direction = (0.0, math.copysign(1.0, delta_y))
		elif abs(delta_y) <= COMPUTER_AIM_TOLERANCE:
			direction = (math.copysign(1.0, delta_x), 0.0)
		else:
			return
		distance = math.hypot(delta_x, delta_y)
		for traveled in range(22, math.ceil(distance), 8):
			if self.wall_at(
				tank.x + direction[0] * traveled,
				tank.y + direction[1] * traveled,
				5,
			):
				return
		tank.facing = direction
		self.fire(tank, cooldown=COMPUTER_FIRE_COOLDOWN)

	def fire(self, tank: Tank, cooldown: float = 0.42) -> None:
		if tank.cooldown > 0:
			return
		direction_x, direction_y = tank.facing
		self.bullets.append(
			Bullet(
				tank.x + direction_x * 22,
				tank.y + direction_y * 22,
				direction_x * 390,
				direction_y * 390,
				tank,
			)
		)
		tank.cooldown = cooldown

	def update(self, dt: float) -> None:
		"""Advance one simulation step; dt is capped by the outer game loop."""
		if self.game_over:
			return
		keys = pygame.key.get_pressed()
		for tank in self.players:
			tank.cooldown = max(0, tank.cooldown - dt)
			if self.against_computer and tank is self.players[1]:
				self._move_computer_tank(tank, dt)
				self._computer_try_fire(tank, self.players[0])
			else:
				self.move_tank(tank, keys, dt)

		self._handle_tank_collision()

		for bullet in self.bullets[:]:
			bullet.x += bullet.vx * dt
			bullet.y += bullet.vy * dt
			if self.wall_at(bullet.x, bullet.y, bullet.radius):
				self.bullets.remove(bullet)
				continue
			target = next(player for player in self.players if player is not bullet.owner)
			if math.hypot(bullet.x - target.x, bullet.y - target.y) < target.radius + bullet.radius:
				dropped = self.flag_carrier is target
				self.drop_flag()
				target.respawn()
				self.bullets.remove(bullet)
				self.notice = (
					f"{target.name} hit and dropped the flag!"
					if dropped
					else f"{target.name} hit! Back to base."
				)
				self.notice_timer = 2.0

		self._update_flag()
		self.notice_timer = max(0, self.notice_timer - dt)

	def _update_flag(self) -> None:
		"""Pick up a grounded flag, or score when its carrier reaches home base."""
		carrier = self.flag_carrier
		if carrier is None:
			for tank in self.players:
				if self._resting_at(tank, self.flag):
					self.flag_carrier = tank
					self.notice = f"{tank.name} has the flag! Bring it back to base."
					self.notice_timer = 2.0
					break
			return
		if not self._resting_at(carrier, carrier.spawn):
			return
		carrier.score += 1
		self.flag_carrier = None
		if carrier.score >= WINNING_SCORE:
			self.game_over = True
			self.bullets.clear()
			player_number = self.players.index(carrier) + 1
			self.winner_message = (
				"Computer won"
				if self.against_computer and carrier is self.players[1]
				else f"Player {player_number} won"
			)
			self.notice = self.winner_message
		else:
			self.relocate_flag()
			self.notice = f"{carrier.name} scored! Score: {carrier.score}."
		self.notice_timer = 2.0

	def handle_event(self, event: pygame.event.Event) -> None:
		if event.type == pygame.QUIT:
			pygame.quit()
			sys.exit()
		if event.type != pygame.KEYDOWN:
			return
		if event.key == pygame.K_ESCAPE:
			pygame.quit()
			sys.exit()
		if event.key == pygame.K_r:
			self.reset()
			return
		if self.game_over:
			return
		for tank in self.players:
			if event.key == tank.shoot_key:
				self.fire(tank)

	def reset(self) -> None:
		"""Start a fresh match and generate a new random maze."""
		for tank in self.players:
			tank.respawn()
			tank.score = 0
		self.walls = make_random_walls()
		self.theme = make_random_theme(self.theme)
		self._apply_tank_colors()
		self.bullets.clear()
		self.game_over = False
		self.winner_message = ""
		self.flag = (-1, -1)
		self.flag_carrier = None
		self.relocate_flag()
		self.notice = self._initial_notice()
		self.notice_timer = 3.0

	def _handle_tank_collision(self) -> bool:
		"""Respawn both tanks when their collision circles overlap."""
		first, second = self.players
		if math.hypot(first.x - second.x, first.y - second.y) >= first.radius + second.radius:
			return False
		dropped = self.flag_carrier is not None
		self.drop_flag()
		for tank in self.players:
			tank.respawn()
		self.notice = "Tanks collided! Both tanks returned to base." + (
			" The flag was dropped." if dropped else ""
		)
		self.notice_timer = 2.0
		return True

	def _initial_notice(self) -> str:
		if self.against_computer:
			return "Beat the computer: grab the flag and bring it home. Hits make the carrier drop it."
		return "Grab the flag and bring it back to your base. A hit makes the carrier drop it."

	def _apply_tank_colors(self) -> None:
		"""Match each tank's UI and sprite color to the active arena palette."""
		self.players[0].color = self.theme.player_one
		self.players[1].color = self.theme.player_two

	def draw(self) -> None:
		self.renderer.draw(
			self.players,
			self.walls,
			self.bullets,
			self.flag_position(),
			self.flag_carrier,
			self.notice,
			self.notice_timer,
			self.game_over,
			self.winner_message,
			self.theme,
		)

	def run(self) -> None:
		while True:
			dt = min(self.clock.tick(FPS) / 1000, 0.05)
			for event in pygame.event.get():
				self.handle_event(event)
			self.update(dt)
			self.draw()
