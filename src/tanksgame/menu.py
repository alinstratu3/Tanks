"""Opening menu for choosing a match or quitting."""

from __future__ import annotations

import pygame

from .config import BACKGROUND, INK, MUTED, PANEL, SCREEN_HEIGHT, SCREEN_WIDTH


class MainMenu:
	"""Display the opening screen and return the selected game mode."""

	def __init__(self) -> None:
		pygame.init()
		self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
		pygame.display.set_caption("Tanks")
		self.title_font = pygame.font.SysFont("segoeui", 48, bold=True)
		self.option_font = pygame.font.SysFont("segoeui", 24, bold=True)
		self.hint_font = pygame.font.SysFont("segoeui", 15)

	def run(self) -> str | None:
		"""Return ``two_player`` or ``computer``, or ``None`` to quit."""
		page = "main"
		selected = 0
		while True:
			options = self._options(page)
			for event in pygame.event.get():
				if event.type == pygame.QUIT:
					return None
				if event.type == pygame.KEYDOWN:
					if event.key in (pygame.K_UP, pygame.K_w):
						selected = (selected - 1) % len(options)
					elif event.key in (pygame.K_DOWN, pygame.K_s):
						selected = (selected + 1) % len(options)
					elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
						result = self._select(page, selected)
						if result == "back":
							page, selected = "main", 0
							options = self._options(page)
						elif result is None:
							return None
						elif result != "new_game":
							return result
						else:
							page, selected = "mode", 0
							options = self._options(page)
					elif event.key == pygame.K_ESCAPE:
						if page == "mode":
							page, selected = "main", 0
						else:
							return None
				if event.type == pygame.MOUSEMOTION:
					for index, rectangle in enumerate(self._option_rectangles(len(options))):
						if rectangle.collidepoint(event.pos):
							selected = index
				if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
					for index, rectangle in enumerate(self._option_rectangles(len(options))):
						if rectangle.collidepoint(event.pos):
							result = self._select(page, index)
							if result == "back":
								page, selected = "main", 0
								options = self._options(page)
							elif result is None:
								return None
							elif result != "new_game":
								return result
							else:
								page, selected = "mode", 0
								options = self._options(page)

			self._draw(page, options, selected)

	def _options(self, page: str) -> tuple[str, ...]:
		if page == "main":
			return ("New game", "Quit")
		return ("Player vs Player", "Player vs Computer", "Back")

	def _select(self, page: str, selected: int) -> str | None:
		if page == "main":
			return "new_game" if selected == 0 else None
		return ("two_player", "computer", "back")[selected]

	def _option_rectangles(self, count: int) -> list[pygame.Rect]:
		return [
			pygame.Rect(SCREEN_WIDTH // 2 - 180, 340 + index * 72, 360, 54)
			for index in range(count)
		]

	def _draw(self, page: str, options: tuple[str, ...], selected: int) -> None:
		self.screen.fill(BACKGROUND)
		pygame.draw.rect(self.screen, PANEL, (0, 0, SCREEN_WIDTH, 112))
		title = self.title_font.render("TANKS", True, INK)
		self.screen.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 68)))
		prompt = "Choose an option" if page == "main" else "Choose your opponent"
		prompt_label = self.option_font.render(prompt, True, MUTED)
		self.screen.blit(prompt_label, prompt_label.get_rect(center=(SCREEN_WIDTH // 2, 264)))

		for index, (option, rectangle) in enumerate(zip(options, self._option_rectangles(len(options)))):
			color = INK if index == selected else MUTED
			if index == selected:
				pygame.draw.rect(self.screen, PANEL, rectangle, border_radius=8)
			label = self.option_font.render(option, True, color)
			self.screen.blit(label, label.get_rect(center=rectangle.center))

		hint = self.hint_font.render("Use ↑/↓ and Enter, or click an option. Esc goes back or quits.", True, MUTED)
		self.screen.blit(hint, hint.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 42)))
		pygame.display.flip()
