from typing import Callable, Protocol

import pygame

import sprites
from button import Button
from constants import BUTTON_ENTER_EVENT, BUTTON_NEXT_EVENT, BUTTON_PREV_EVENT, WINDOW_SIZE
from images import load_fitted_image, load_scaled_image
from ui_style import ACCENT_COLOR, MUTED_TEXT_COLOR, TEXT_COLOR, Fonts, draw_panel

TITLE_TEXT = "Bikini Bottom"
SUBTITLE_TEXT = "Pick a house to visit!"
TITLE_TOP = 20
TITLE_PANEL_PADDING_X = 28
TITLE_PANEL_PADDING_Y = 14
TITLE_LINE_GAP = 6

# Which background to use. marker_overlay_3part.png has exactly 3 circles -
# SpongeBob always gets the yellow one, and whichever 2 of
# Patrick/Sandy/Squidward/Krabs are enabled below need to be the same 2 this
# was last pixel-verified against (see their _3PART position constants) -
# re-verify (min-scale-to-cover + pairwise opaque-pixel overlap, same as
# this file's history already has a few times) before pointing a newly
# enabled house at one of those 2 circles. False falls back to the original
# 5-marker background instead, which has a fixed spot for all 5 houses and
# covers any disabled one with non-interactive decoration rather than
# needing this same re-verification.
USE_THREE_PART_LAYOUT = True

# Which 3 of the 5 houses are in the menu's rotation right now - SpongeBob's
# always on, Sandy and Krabs are out, Patrick and Squidward are in: on the
# 3-part background, green = Squidward, red = Patrick (pixel-verified
# collision-free against each other and against SpongeBob's yellow spot).
# Flip these (and re-verify) when the lineup changes again.
PATRICK_ENABLED = True
SANDY_ENABLED = False
SQUIDWARD_ENABLED = True
MR_KRABS_ENABLED = False

# Marker positions in marker_overlay_check.png (960x540, same size as the
# window) where each bright circle marks a character's button placement.
PATRICK_MARKER_POSITION = (156, 424)  # pink/magenta marker - Patrick's rock
SANDY_MARKER_POSITION = (220, 152)  # green marker - Sandy's treedome
SPONGEBOB_MARKER_POSITION = (819, 353)  # yellow marker - SpongeBob's pineapple,
# nudged up from the marker's true center (819, 380) so the tall pineapple
# icon still fits inside the window instead of running off the bottom edge.
# The overlay has 5 markers total; these last 2 weren't labeled anywhere, so
# the color -> house assignment below is a best guess - swap them if wrong.
SQUIDWARD_MARKER_POSITION = (680, 117)  # blue marker - Squidward's house (guess)
MR_KRABS_MARKER_POSITION = (505, 337)  # red marker - the Krusty Krab (guess)

# Marker positions in marker_overlay_3part.png - only 3 circles (same
# ~111x95 size as the originals), repositioned rather than just the same 5
# with 2 removed. Only yellow always means SpongeBob; green and red are
# reassigned to whichever 2 houses are actually enabled above (currently
# Squidward and Patrick) - each one here was measured (min-scale-to-cover)
# and pairwise pixel-checked against its dot before being pointed at it, but
# only the ones matching the currently-enabled trio are actually live; the
# others are just where they'd go next time they're back in rotation.
SPONGEBOB_MARKER_POSITION_3PART = (720, 184)  # yellow marker - always SpongeBob
SQUIDWARD_MARKER_POSITION_3PART = (200, 195)  # green marker
PATRICK_MARKER_POSITION_3PART = (471, 406)  # red marker
SANDY_MARKER_POSITION_3PART = (471, 406)  # red marker - not live right now (Squidward/Patrick have green/red)
MR_KRABS_MARKER_POSITION_3PART = (200, 195)  # green marker - not live right now (Squidward/Patrick have green/red)

# Each landmark icon has its own transparent margins, so each needs its own
# scale to fully cover its marker's circle instead of the default 2x.
# Measured pixel-by-pixel against the actual marker circles (both
# backgrounds use the same ~111x95 circle, so one scale per house covers it
# in either layout), with a ~5% margin over the minimum that leaves zero
# marker pixels showing.
PATRICK_BUTTON_SCALE = 3.6
SANDY_BUTTON_SCALE = 2.3
SPONGEBOB_BUTTON_SCALE = 1.85
SQUIDWARD_BUTTON_SCALE = 3.6
# Matching Squidward's scale exactly (same native 58px height) made Krabs's
# building wide enough to collide with SpongeBob's pineapple in the 3-part
# layout (they're close together there), so this is the largest scale with a
# clear gap between the two - still well above Krabs's own ~2.0 minimum, just
# not scaled to match Squidward's height one-for-one.
MR_KRABS_BUTTON_SCALE = 2.6


class Scene(Protocol):
    def handle_event(self, event: pygame.event.Event) -> None: ...
    def update(self, dt: float) -> None: ...
    def draw(self, surface: pygame.Surface) -> None: ...


class MainMenuScene:
    def __init__(
        self,
        go_to_patrick_house: Callable[[], None],
        go_to_sandy_treedome: Callable[[], None],
        go_to_spongebob_house: Callable[[], None],
        go_to_squidward_house: Callable[[], None],
        go_to_krusty_krab: Callable[[], None],
    ) -> None:
        background_path = (
            sprites.MENU_BACKGROUND_3PART["path"] if USE_THREE_PART_LAYOUT else sprites.MENU_BACKGROUND["path"]
        )
        spongebob_position = (
            SPONGEBOB_MARKER_POSITION_3PART if USE_THREE_PART_LAYOUT else SPONGEBOB_MARKER_POSITION
        )
        patrick_position = PATRICK_MARKER_POSITION_3PART if USE_THREE_PART_LAYOUT else PATRICK_MARKER_POSITION
        sandy_position = SANDY_MARKER_POSITION_3PART if USE_THREE_PART_LAYOUT else SANDY_MARKER_POSITION
        squidward_position = (
            SQUIDWARD_MARKER_POSITION_3PART if USE_THREE_PART_LAYOUT else SQUIDWARD_MARKER_POSITION
        )
        krabs_position = (
            MR_KRABS_MARKER_POSITION_3PART if USE_THREE_PART_LAYOUT else MR_KRABS_MARKER_POSITION
        )

        self._fonts = Fonts.create()
        self._elapsed = 0.0
        self._background = load_fitted_image(background_path, WINDOW_SIZE)

        # The original 5-marker background shows a bare colored circle for
        # any house that isn't wired up as a button right now - cover those
        # with the same (already marker-sized) art as a non-interactive
        # decoration instead, same as every active house. The 3-part layout
        # doesn't need this: it only ever has 3 circles, and whichever 3
        # houses are enabled are exactly the 3 pixel-verified to sit on them
        # (see USE_THREE_PART_LAYOUT's comment) - there's never a 4th or 5th
        # house, enabled or not, left over to cover.
        self._decorations: list[tuple[pygame.Surface, tuple[int, int]]] = []
        if not USE_THREE_PART_LAYOUT:
            if not PATRICK_ENABLED:
                self._decorations.append((
                    load_scaled_image(sprites.PATRICK_MENU_BUTTON["path"], scale=PATRICK_BUTTON_SCALE),
                    PATRICK_MARKER_POSITION,
                ))
            if not SANDY_ENABLED:
                self._decorations.append((
                    load_scaled_image(sprites.SANDY_MENU_BUTTON["path"], scale=SANDY_BUTTON_SCALE),
                    SANDY_MARKER_POSITION,
                ))
            if not SQUIDWARD_ENABLED:
                self._decorations.append((
                    load_scaled_image(sprites.SQUIDWARD_MENU_BUTTON["path"], scale=SQUIDWARD_BUTTON_SCALE),
                    SQUIDWARD_MARKER_POSITION,
                ))
            if not MR_KRABS_ENABLED:
                self._decorations.append((
                    load_scaled_image(sprites.MR_KRABS_MENU_BUTTON["path"], scale=MR_KRABS_BUTTON_SCALE),
                    MR_KRABS_MARKER_POSITION,
                ))

        self._buttons = []
        if PATRICK_ENABLED:
            self._buttons.append(
                Button(
                    label="Patrick's House",
                    image=load_scaled_image(sprites.PATRICK_MENU_BUTTON["path"], scale=PATRICK_BUTTON_SCALE),
                    center=patrick_position,
                    action=go_to_patrick_house,
                    fonts=self._fonts,
                )
            )
        if SANDY_ENABLED:
            self._buttons.append(
                Button(
                    label="Sandy's Treedome",
                    image=load_scaled_image(sprites.SANDY_MENU_BUTTON["path"], scale=SANDY_BUTTON_SCALE),
                    center=sandy_position,
                    action=go_to_sandy_treedome,
                    fonts=self._fonts,
                )
            )
        self._buttons.append(
            Button(
                label="SpongeBob's House",
                image=load_scaled_image(sprites.SPONGEBOB_MENU_BUTTON["path"], scale=SPONGEBOB_BUTTON_SCALE),
                center=spongebob_position,
                action=go_to_spongebob_house,
                fonts=self._fonts,
            )
        )
        if SQUIDWARD_ENABLED:
            self._buttons.append(
                Button(
                    label="Squidward's House",
                    image=load_scaled_image(sprites.SQUIDWARD_MENU_BUTTON["path"], scale=SQUIDWARD_BUTTON_SCALE),
                    center=squidward_position,
                    action=go_to_squidward_house,
                    fonts=self._fonts,
                )
            )
        if MR_KRABS_ENABLED:
            self._buttons.append(
                Button(
                    label="Krusty Krab",
                    image=load_scaled_image(sprites.MR_KRABS_MENU_BUTTON["path"], scale=MR_KRABS_BUTTON_SCALE),
                    center=krabs_position,
                    action=go_to_krusty_krab,
                    fonts=self._fonts,
                )
            )
        self._focused_index = 0

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == BUTTON_PREV_EVENT:
            self._move_focus(-1)
        elif event.type == BUTTON_NEXT_EVENT:
            self._move_focus(1)
        elif event.type == BUTTON_ENTER_EVENT:
            self._activate(self._focused_index)
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT, pygame.K_UP):
                self._move_focus(-1)
            elif event.key in (pygame.K_RIGHT, pygame.K_DOWN):
                self._move_focus(1)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._activate(self._focused_index)
        elif event.type == pygame.MOUSEMOTION:
            self._focus_at(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            index = self._button_index_at(event.pos)
            if index is not None:
                self._activate(index)

    def update(self, dt: float) -> None:
        self._elapsed += dt

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self._background, (0, 0))
        for image, position in self._decorations:
            surface.blit(image, image.get_rect(center=position))
        # Icons, then labels, as two full passes (not icon+label per button)
        # so a wide building can never end up drawn on top of a neighboring
        # button's label chip.
        for i, button in enumerate(self._buttons):
            button.draw_icon(surface, focused=(i == self._focused_index), elapsed=self._elapsed)
        for i, button in enumerate(self._buttons):
            button.draw_label(surface, focused=(i == self._focused_index))
        # Drawn last (on top of the houses) like any title bar sitting in
        # front of the scenery - SpongeBob's pineapple is tall enough to
        # reach into this same corner of the screen.
        self._draw_title_banner(surface)

    def _draw_title_banner(self, surface: pygame.Surface) -> None:
        title = self._fonts.title.render(TITLE_TEXT, False, TEXT_COLOR)
        subtitle = self._fonts.body.render(SUBTITLE_TEXT, False, MUTED_TEXT_COLOR)
        width = max(title.get_width(), subtitle.get_width()) + TITLE_PANEL_PADDING_X * 2
        height = title.get_height() + subtitle.get_height() + TITLE_LINE_GAP + TITLE_PANEL_PADDING_Y * 2
        rect = pygame.Rect(0, 0, width, height)
        rect.midtop = (surface.get_width() // 2, TITLE_TOP)
        draw_panel(surface, rect, ACCENT_COLOR)
        title_rect = title.get_rect(midtop=(rect.centerx, rect.top + TITLE_PANEL_PADDING_Y))
        surface.blit(title, title_rect)
        subtitle_rect = subtitle.get_rect(midtop=(rect.centerx, title_rect.bottom + TITLE_LINE_GAP))
        surface.blit(subtitle, subtitle_rect)

    def _move_focus(self, step: int) -> None:
        self._focused_index = (self._focused_index + step) % len(self._buttons)

    def _activate(self, index: int) -> None:
        self._focused_index = index
        self._buttons[index].action()

    def _button_index_at(self, pos: tuple[int, int]) -> int | None:
        for i, button in enumerate(self._buttons):
            if button.rect.collidepoint(pos):
                return i
        return None

    def _focus_at(self, pos: tuple[int, int]) -> None:
        index = self._button_index_at(pos)
        if index is not None:
            self._focused_index = index
