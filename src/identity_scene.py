import math
from typing import Callable

import pygame

from avatars import AvatarStyle, draw_avatar_surface, random_avatar_style
from constants import BUTTON_ENTER_EVENT, WINDOW_SIZE
from name_generator import random_display_name
from ui_style import ACCENT_COLOR, MUTED_TEXT_COLOR, TEXT_COLOR, Fonts, draw_card

START_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)
CARD_WIDTH = 700

# Same read-before-you-can-advance guard as WelcomeScene and HabitatScene's
# intro cards, so this can't be button-mashed past unread either.
MIN_READ_SECONDS = 2.5


class IdentityScene:
    """Shown once, before a habitat loads: reveals this playthrough's
    generated name and avatar, then continues on to the habitat."""

    def __init__(self, go_to_habitat: Callable[[str, AvatarStyle], None]) -> None:
        self._go_to_habitat = go_to_habitat
        self._name = random_display_name()
        self._avatar_style = random_avatar_style()
        self._avatar_surface = draw_avatar_surface(self._avatar_style, size=128)
        self._fonts = Fonts.create()
        self._elapsed = 0.0

    def handle_event(self, event: pygame.event.Event) -> None:
        pressed = event.type == BUTTON_ENTER_EVENT or (
            event.type == pygame.KEYDOWN and event.key in START_KEYS
        )
        if pressed and self._read_seconds_left <= 0:
            self._go_to_habitat(self._name, self._avatar_style)

    @property
    def _read_seconds_left(self) -> float:
        return max(0.0, MIN_READ_SECONDS - self._elapsed)

    def update(self, dt: float) -> None:
        self._elapsed += dt

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill((20, 40, 70))
        read_seconds_left = self._read_seconds_left
        if read_seconds_left > 0:
            prompt = (self._fonts.small, f"Get ready... {math.ceil(read_seconds_left)}", MUTED_TEXT_COLOR)
        else:
            prompt = (self._fonts.small, "Press Enter or the button to continue", ACCENT_COLOR)
        label = [
            (self._fonts.title, f"You are: {self._name}!", TEXT_COLOR),
            (self._fonts.small, "", TEXT_COLOR),
            prompt,
        ]
        card_rect = draw_card(
            surface, label, CARD_WIDTH, ACCENT_COLOR, scrim=False,
            center=(WINDOW_SIZE[0] // 2, WINDOW_SIZE[1] // 2 + 20),
        )
        # The avatar sits just above the card, dipping slightly over its top
        # border like a badge - not centered on the edge, which would have
        # its bottom half cover the name text inside.
        avatar_rect = self._avatar_surface.get_rect(midbottom=(card_rect.centerx, card_rect.top + 20))
        surface.blit(self._avatar_surface, avatar_rect)
