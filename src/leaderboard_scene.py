from pathlib import Path
from typing import Callable

import pygame

import math

import leaderboard_db
from avatars import AvatarStyle, draw_avatar_surface
from constants import BUTTON_ENTER_EVENT
from ui_style import REEF_ACCENT_COLOR, SCREEN_BG_COLOR, TEXT_COLOR, Fonts, draw_background_flowers, draw_card

AUTO_RETURN_SECONDS = 20.0
TOP_N = 10
START_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)
CARD_WIDTH = 700
TITLE_COLOR = REEF_ACCENT_COLOR
ME_COLOR = REEF_ACCENT_COLOR
ROW_COLOR = TEXT_COLOR
# Real medal tones (not the screen's teal/coral palette) for the top 3 ranks -
# a decoration that reads the same regardless of a screen's color scheme.
MEDAL_COLORS = {1: (255, 215, 0), 2: (200, 200, 210), 3: (205, 127, 50)}
# Each character's own color, so a row not in the top 3 (and not "you")
# still reads as something other than flat white - more life in a list
# that's otherwise just names and numbers.
HABITAT_COLORS = {
    "SpongeBob": (240, 200, 60),
    "Patrick": (255, 140, 170),
    "Squidward": (120, 205, 200),
    "Sandy": (205, 165, 120),
    "Mr. Krabs": (235, 110, 75),
}
# "That's you" pulses gently, like a Mario-Kart-style bounce, so it's easy
# to spot in a list that otherwise just sits still.
ME_PULSE_AMPLITUDE = 0.08
ME_PULSE_HZ = 1.4


class LeaderboardScene:
    """Records this round's final score and shows the global top-N
    ranking. A passive display screen at an unattended kiosk, so it
    auto-returns to the menu if nobody presses anything."""

    def __init__(
        self,
        name: str,
        avatar_style: AvatarStyle,
        habitat_name: str,
        score: int,
        go_to_menu: Callable[[], None],
        db_path: Path = leaderboard_db.DB_PATH,
    ) -> None:
        self._go_to_menu = go_to_menu
        self._name = name
        self._avatar_style = avatar_style
        self._avatar_surface = draw_avatar_surface(avatar_style, size=64)
        self._entry_id = leaderboard_db.add_entry(name, habitat_name, score, db_path=db_path)
        self._entries = leaderboard_db.top_entries(TOP_N, db_path=db_path)
        self._my_rank = leaderboard_db.rank_of(self._entry_id, db_path=db_path)
        self._elapsed = 0.0
        self._fonts = Fonts.create()

    def handle_event(self, event: pygame.event.Event) -> None:
        pressed = event.type == BUTTON_ENTER_EVENT or (
            event.type == pygame.KEYDOWN and event.key in START_KEYS
        )
        if pressed:
            self._go_to_menu()

    def update(self, dt: float) -> None:
        self._elapsed += dt
        if self._elapsed >= AUTO_RETURN_SECONDS:
            self._go_to_menu()

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(SCREEN_BG_COLOR)
        draw_background_flowers(surface, self._elapsed)

        lines = [(self._fonts.title, "Leaderboard", TITLE_COLOR), (self._fonts.small, "", TEXT_COLOR)]
        me_line_index: int | None = None
        in_view = False
        for rank, entry in enumerate(self._entries, start=1):
            is_me = entry.rowid == self._entry_id
            in_view = in_view or is_me
            # A medal color decorates the top 3 ranks, a habitat color the
            # rest, but "that's you" always wins - it's the more useful
            # signal even if you also medaled.
            color = MEDAL_COLORS.get(rank, HABITAT_COLORS.get(entry.habitat, ROW_COLOR))
            color = ME_COLOR if is_me else color
            prefix = "-> " if is_me else ""
            if is_me:
                me_line_index = len(lines)
            lines.append(
                (self._fonts.body, f"{prefix}{rank}. {entry.name} - {entry.habitat} - {entry.score}", color)
            )
        if not in_view:
            # Not in the top N shown above - add this as one more line in the
            # same card instead of a second stacked card, which could run
            # off the bottom of the screen once the list is a full 10 rows.
            lines.append((self._fonts.small, "", TEXT_COLOR))
            me_line_index = len(lines)
            lines.append((self._fonts.title, f"-> Your rank: #{self._my_rank}", ME_COLOR))

        pulse = 1.0 + ME_PULSE_AMPLITUDE * math.sin(self._elapsed * ME_PULSE_HZ * 2 * math.pi)
        scales = {me_line_index: pulse} if me_line_index is not None else None
        card_rect = draw_card(surface, lines, CARD_WIDTH, REEF_ACCENT_COLOR, scrim=False, scales=scales)
        surface.blit(self._avatar_surface, self._avatar_surface.get_rect(topright=(card_rect.right, card_rect.top - 10)))
