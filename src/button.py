import math
from typing import Callable

import pygame

from ui_style import ACCENT_COLOR, TEXT_COLOR, Fonts, draw_panel

FOCUS_PULSE_HZ = 1.2  # slow, friendly breathing pulse - not an alarm
FOCUS_SCALE_AMOUNT = 0.07  # icon grows/shrinks by up to 7% while focused
LABEL_CHIP_PADDING_X = 14
LABEL_CHIP_PADDING_Y = 8
LABEL_GAP = 10  # space between the icon and its label chip


class Button:
    """A labeled house icon on the main menu. Some icons (SpongeBob's tall
    pineapple especially) are scaled up far enough to spill past the edges
    of the window just to cover their background marker, so focus is shown
    by a gentle scale pulse on the icon itself and a brighter label chip
    border - never a ring around the icon, which would run off-screen and
    look like stray lines instead of a focus highlight."""

    def __init__(
        self,
        label: str,
        image: pygame.Surface,
        center: tuple[int, int],
        action: Callable[[], None],
        fonts: Fonts,
    ) -> None:
        self.label = label
        self.image = image
        self.rect = image.get_rect(center=center)
        self.action = action
        self._fonts = fonts

    def draw_icon(self, surface: pygame.Surface, focused: bool, elapsed: float = 0.0) -> None:
        image, rect = self._focused_image(elapsed) if focused else (self.image, self.rect)
        surface.blit(image, rect)

    def draw_label(self, surface: pygame.Surface, focused: bool) -> None:
        # A wide building can reach into a neighboring button's label space
        # (the Krusty Krab's building is wide enough to reach under
        # SpongeBob's), so every label is drawn in its own pass, after every
        # icon, instead of icon-then-label per button - a label must never
        # end up underneath another button's icon regardless of draw order.
        label_surface = self._fonts.small.render(self.label, False, TEXT_COLOR)
        chip = label_surface.get_rect().inflate(LABEL_CHIP_PADDING_X * 2, LABEL_CHIP_PADDING_Y * 2)
        chip.midtop = (self.rect.centerx, self.rect.bottom + LABEL_GAP)
        if chip.bottom > surface.get_height():
            chip.midbottom = (self.rect.centerx, self.rect.top - LABEL_GAP)
        draw_panel(surface, chip, TEXT_COLOR if focused else ACCENT_COLOR)
        surface.blit(label_surface, label_surface.get_rect(center=chip.center))

    def _focused_image(self, elapsed: float) -> tuple[pygame.Surface, pygame.Rect]:
        pulse = 0.5 + 0.5 * math.sin(elapsed * FOCUS_PULSE_HZ * 2 * math.pi)
        scale = 1.0 + FOCUS_SCALE_AMOUNT * pulse
        size = (round(self.rect.width * scale), round(self.rect.height * scale))
        image = pygame.transform.smoothscale(self.image, size)
        return image, image.get_rect(center=self.rect.center)
