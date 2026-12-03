"""The welcome sequence shown before every exhibit run: SpongeBob stands at
the bottom middle of the screen, and one text bubble at a time explains that
Bikini Bottom's habitats got mixed up, asks for help, and gives a quick
rundown of how to play - each advanced with Enter/the button, not all
stacked together. This plays every single time someone reaches the main
menu, not just once per kiosk boot - a visitor who walks away mid-sequence
shouldn't leave the next one without ever seeing it."""

import math
from typing import Callable

import pygame

import sprites
from constants import BUTTON_ENTER_EVENT, WINDOW_SIZE
from ui_style import (
    BUBBLE_NEUTRAL_BORDER,
    BUBBLE_PADDING_X,
    MUTED_TEXT_COLOR,
    REEF_ACCENT_COLOR,
    SCREEN_BG_COLOR,
    TEXT_COLOR,
    BubblePart,
    Fonts,
    draw_background_flowers,
    draw_bubble_stack,
    wrap_text,
)

START_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)

# Each bubble stays up at least this long before Enter/the button can
# advance it, so it can't be mashed past unread - same guard HabitatScene's
# intro cards use.
MIN_READ_SECONDS = 2.5

INTRO_SPONGE_PATH = str(sprites.CHARACTER_DIR / "intro_sponge.png")
PORTRAIT_HEIGHT = 330
PORTRAIT_BOTTOM_MARGIN = 10
CENTER_X = WINDOW_SIZE[0] // 2

MAX_BUBBLE_WIDTH = 820
BUBBLE_CENTER_Y = 110

# The 4 statements SpongeBob makes, one bubble each: explaining the problem
# (with the welcome greeting folded in), asking for help, what rewilding
# means, then the rundown.
MESSAGES = (
    "Welcome to Bikini Bottom! Oh no - pollution has taken over and ruined "
    "our homes!",
    "I can't rebuild it alone. Will you help me rewild Bikini Bottom and "
    "restore its biodiversity?",
    "Rewilding means restoring a habitat so nature can take back over - "
    "bringing back the plants, coral, and critters that let an ecosystem "
    "thrive again.",
    "Pick a friend's house, scan the right pieces, then answer one quiz "
    "question for bonus points!",
)


def _load_portrait() -> pygame.Surface:
    """Scaled to a fixed height, keeping its aspect ratio - intro_sponge.png
    is a much bigger source image than the in-habitat character frames, so
    a flat multiplier isn't the right fit."""
    raw = pygame.image.load(INTRO_SPONGE_PATH).convert_alpha()
    scale = PORTRAIT_HEIGHT / raw.get_height()
    size = (round(raw.get_width() * scale), PORTRAIT_HEIGHT)
    return pygame.transform.smoothscale(raw, size)


class WelcomeScene:
    """Plays every time the game returns to the main menu - see game.py's
    go_to_menu(), which shows this scene first and hands it the function
    that actually shows MainMenuScene, to call once the last bubble
    advances."""

    def __init__(self, go_to_main_menu: Callable[[], None]) -> None:
        self._go_to_main_menu = go_to_main_menu
        self._portrait = _load_portrait()
        self._page = 0
        self._elapsed = 0.0
        self._page_entered_at = 0.0
        self._fonts = Fonts.create()

    def handle_event(self, event: pygame.event.Event) -> None:
        pressed = event.type == BUTTON_ENTER_EVENT or (
            event.type == pygame.KEYDOWN and event.key in START_KEYS
        )
        if pressed and self._read_seconds_left <= 0:
            self._advance()

    def _advance(self) -> None:
        if self._page + 1 < len(MESSAGES):
            self._page += 1
            self._page_entered_at = self._elapsed
        else:
            self._go_to_main_menu()

    @property
    def _read_seconds_left(self) -> float:
        return max(0.0, MIN_READ_SECONDS - (self._elapsed - self._page_entered_at))

    def update(self, dt: float) -> None:
        self._elapsed += dt

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(SCREEN_BG_COLOR)
        draw_background_flowers(surface, self._elapsed)
        surface.blit(
            self._portrait,
            self._portrait.get_rect(midbottom=(CENTER_X, WINDOW_SIZE[1] - PORTRAIT_BOTTOM_MARGIN)),
        )

        max_text_width = MAX_BUBBLE_WIDTH - BUBBLE_PADDING_X * 2
        lines = wrap_text(self._fonts.body, MESSAGES[self._page], max_text_width)
        parts = [BubblePart(lines, self._fonts.body, TEXT_COLOR, BUBBLE_NEUTRAL_BORDER)]
        bubble_rect = draw_bubble_stack(
            surface, parts, center=(CENTER_X, BUBBLE_CENTER_Y), elapsed=self._elapsed
        )

        read_seconds_left = self._read_seconds_left
        if read_seconds_left > 0:
            hint_text = f"Get ready... {math.ceil(read_seconds_left)}"
            hint_color = MUTED_TEXT_COLOR
        elif self._page + 1 < len(MESSAGES):
            hint_text = "Press Enter or the button to continue"
            hint_color = REEF_ACCENT_COLOR
        else:
            hint_text = "Press Enter or the button to start!"
            hint_color = REEF_ACCENT_COLOR
        hint = self._fonts.small.render(hint_text, False, hint_color)
        surface.blit(hint, hint.get_rect(midtop=(CENTER_X, bubble_rect.bottom + 12)))
