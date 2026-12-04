"""The passive start page the exhibit rests on between visitors: SpongeBob
bobbing under the game's title with a pulsing "Press the Krabby Patty to
play" prompt. Nothing happens until someone presses Enter/the button, which
starts the intro video - so the video (and its sound) only plays for an
actual visitor, not to an empty room."""

import math
from typing import Callable

import pygame

import audio
import sprites
from constants import BUTTON_ENTER_EVENT, WINDOW_SIZE
from press_prompt import draw_press_prompt
from ui_style import (
    ACCENT_COLOR,
    SCREEN_BG_COLOR,
    TEXT_COLOR,
    Fonts,
    draw_background_flowers,
)

START_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)
TITLE = "Rewild Bikini Bottom"
CENTER_X = WINDOW_SIZE[0] // 2

TITLE_TOP = 38
TITLE_SCALE = 1.6  # of the title font, via a crisp pixel scale
TITLE_SHADOW_OFFSET = 5
TITLE_SHADOW_COLOR = (14, 30, 58)
TITLE_OUTLINE_OFFSET = 2  # thin navy outline all around every glyph, for
# contrast against the light sky background and the flowers drifting
# behind it - the one-sided drop shadow above left the top/left edges of
# each gold glyph with nothing dark behind them

PORTRAIT_PATH = str(sprites.CHARACTER_DIR / "intro_sponge.png")
PORTRAIT_HEIGHT = 300
PORTRAIT_BOTTOM_MARGIN = 78  # leaves room for the prompt under his feet
BOB_PIXELS = 6
BOB_HZ = 0.45
PROMPT_BOTTOM_MARGIN = 14
PROMPT_HEIGHT = 44


def _load_portrait() -> pygame.Surface:
    raw = pygame.image.load(PORTRAIT_PATH).convert_alpha()
    scale = PORTRAIT_HEIGHT / raw.get_height()
    return pygame.transform.smoothscale(raw, (round(raw.get_width() * scale), PORTRAIT_HEIGHT))


class TitleScene:
    def __init__(self, start_game: Callable[[], None]) -> None:
        self._start_game = start_game
        self._elapsed = 0.0
        self._fonts = Fonts.create()
        self._portrait = _load_portrait()
        self._title = self._render_title()
        audio.play_music()  # the start page's theme; stops when the intro video starts

    def _render_title(self) -> pygame.Surface:
        """Gold title over a hard navy drop shadow, scaled up crisply - plus
        a thin outline all around every glyph (not just the one-sided drop
        shadow) so it stays legible against the light background."""
        font = self._fonts.title
        text = font.render(TITLE, False, ACCENT_COLOR)
        shadow = font.render(TITLE, False, TITLE_SHADOW_COLOR)
        pad = TITLE_OUTLINE_OFFSET
        layer = pygame.Surface(
            (
                text.get_width() + pad * 2 + TITLE_SHADOW_OFFSET,
                text.get_height() + pad * 2 + TITLE_SHADOW_OFFSET,
            ),
            pygame.SRCALPHA,
        )
        for dx in (-pad, 0, pad):
            for dy in (-pad, 0, pad):
                if dx or dy:
                    layer.blit(shadow, (pad + dx, pad + dy))
        layer.blit(shadow, (pad + TITLE_SHADOW_OFFSET, pad + TITLE_SHADOW_OFFSET))
        layer.blit(text, (pad, pad))
        size = (round(layer.get_width() * TITLE_SCALE), round(layer.get_height() * TITLE_SCALE))
        return pygame.transform.scale(layer, size)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == BUTTON_ENTER_EVENT or (
            event.type == pygame.KEYDOWN and event.key in START_KEYS
        ):
            audio.stop_music()  # the intro video brings its own soundtrack
            self._start_game()

    def update(self, dt: float) -> None:
        self._elapsed += dt

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(SCREEN_BG_COLOR)
        draw_background_flowers(surface, self._elapsed)
        surface.blit(self._title, self._title.get_rect(midtop=(CENTER_X, TITLE_TOP)))
        bob = round(BOB_PIXELS * math.sin(self._elapsed * BOB_HZ * 2 * math.pi))
        feet_y = WINDOW_SIZE[1] - PORTRAIT_BOTTOM_MARGIN + bob
        surface.blit(self._portrait, self._portrait.get_rect(midbottom=(CENTER_X, feet_y)))
        prompt_top = WINDOW_SIZE[1] - PROMPT_BOTTOM_MARGIN - PROMPT_HEIGHT
        draw_press_prompt(surface, self._fonts, "play!", (CENTER_X, prompt_top), self._elapsed)
