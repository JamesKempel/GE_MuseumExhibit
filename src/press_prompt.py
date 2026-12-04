"""The "Press the Krabby Patty to ..." call to action shown on the welcome,
identity and habitat screens: a framed pill with a bobbing patty icon, so it
reads as a game prompt instead of loose caption text. While the reading
pause is still running it shows a dimmed "Get ready... N" instead."""

import math

import pygame

from krabby_patty import make_patty_surface
from ui_style import (
    ACCENT_COLOR,
    MUTED_TEXT_COLOR,
    TEXT_COLOR,
    Fonts,
    draw_panel,
)

ICON_SCALE = 0.7
ICON_GAP = 12
PADDING_X = 20
PADDING_Y = 12
BOB_PIXELS = 3
BOB_HZ = 1.4
PULSE_HZ = 1.0
WAITING_BORDER = (110, 130, 150)
WAITING_ICON_ALPHA = 90
PULSE_PEAK = (255, 236, 160)  # border glow at the top of the pulse

_icon_cache: pygame.Surface | None = None


def _icon() -> pygame.Surface:
    global _icon_cache
    if _icon_cache is None:
        patty = make_patty_surface()
        size = (round(patty.get_width() * ICON_SCALE), round(patty.get_height() * ICON_SCALE))
        _icon_cache = pygame.transform.smoothscale(patty, size)
    return _icon_cache


def _lerp_color(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def draw_press_prompt(
    surface: pygame.Surface,
    fonts: Fonts,
    action: str,
    midtop: tuple[int, int],
    elapsed: float,
    read_seconds_left: float = 0.0,
) -> pygame.Rect:
    """Draws "Press the Krabby Patty to <action>" (or a "Get ready... N"
    countdown while read_seconds_left > 0) and returns its rect."""
    waiting = read_seconds_left > 0
    text = f"Get ready... {math.ceil(read_seconds_left)}" if waiting else f"Press the Krabby Patty to {action}"
    text_color = MUTED_TEXT_COLOR if waiting else TEXT_COLOR
    rendered = fonts.small.render(text, False, text_color)

    icon = _icon().copy()
    if waiting:
        icon.set_alpha(WAITING_ICON_ALPHA)
        border = WAITING_BORDER
        bob = 0
    else:
        pulse = 0.5 + 0.5 * math.sin(elapsed * PULSE_HZ * 2 * math.pi)
        border = _lerp_color(ACCENT_COLOR, PULSE_PEAK, pulse)
        bob = round(BOB_PIXELS * math.sin(elapsed * BOB_HZ * 2 * math.pi))

    content_width = icon.get_width() + ICON_GAP + rendered.get_width()
    content_height = max(icon.get_height(), rendered.get_height())
    rect = pygame.Rect(0, 0, content_width + PADDING_X * 2, content_height + PADDING_Y * 2)
    rect.midtop = midtop
    draw_panel(surface, rect, border)

    left = rect.left + PADDING_X
    surface.blit(icon, icon.get_rect(midleft=(left, rect.centery + bob)))
    surface.blit(rendered, rendered.get_rect(midleft=(left + icon.get_width() + ICON_GAP, rect.centery)))
    return rect
