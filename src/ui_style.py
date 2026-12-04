"""The exhibit's shared visual language: the pixel font, color palette, and
chunky notched-corner panel drawing. Used by the in-round HUD and cards so
the main menu can match them instead of looking like a separate screen."""

import math
from dataclasses import dataclass
from typing import NamedTuple

import pygame

import sprites

TEXT_COLOR = (255, 255, 255)
MUTED_TEXT_COLOR = (200, 210, 225)
# A muted mustard-gold - still reads as SpongeBob's yellow, but toned down
# from a pure neon gold so it doesn't fight the reef backgrounds and photo
# habitats it sits on top of.
ACCENT_COLOR = (224, 180, 60)
WARNING_COLOR = (255, 80, 80)
GOOD_COLOR = (120, 230, 120)
PANEL_COLOR = (14, 30, 58, 240)
PANEL_SHADOW_COLOR = (0, 0, 0, 120)
PANEL_BORDER_WIDTH = 4  # chunky pixel-art frame
PANEL_NOTCH = 4  # size of the stepped (cut) corners
PANEL_SHADOW_OFFSET = 4

# Flat full-screen background for text-forward screens without their own
# background art (quiz, leaderboard) - a bright Bikini Bottom sky blue, opaque so a card
# still reads as a layer in front of it.
SCREEN_BG_COLOR = (92, 196, 240)

# Coral-reef orange used by those same screens (quiz, leaderboard) for
# whatever should stand out - the focused answer, your row, a card border -
# instead of the rest of the app's gold ACCENT_COLOR, to keep their palette
# feeling like its own underwater-reef moment rather than another HUD panel.
REEF_ACCENT_COLOR = (255, 140, 90)

PIXEL_FONT_PATH = sprites.ASSETS_DIR / "fonts" / "PressStart2P-Regular.ttf"
TITLE_FONT_SIZE = 24
BODY_FONT_SIZE = 16
SMALL_FONT_SIZE = 12

SCRIM_COLOR = (0, 0, 0, 140)
PANEL_PADDING = 24
LINE_GAP = 10


@dataclass(frozen=True)
class Fonts:
    title: pygame.font.Font
    body: pygame.font.Font
    small: pygame.font.Font

    @classmethod
    def create(cls) -> "Fonts":
        return cls(
            title=_pixel_font(TITLE_FONT_SIZE, 56),
            body=_pixel_font(BODY_FONT_SIZE, 32),
            small=_pixel_font(SMALL_FONT_SIZE, 26),
        )


def _pixel_font(size: int, fallback_size: int) -> pygame.font.Font:
    """The pixel font to match the art; falls back to the system font if the
    bundled file is missing."""
    try:
        return pygame.font.Font(str(PIXEL_FONT_PATH), size)
    except (FileNotFoundError, pygame.error):
        return pygame.font.SysFont(None, fallback_size)


def wrap_text(font: pygame.font.Font, text: str, max_width: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if current and font.size(candidate)[0] > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def fill_notched(surface: pygame.Surface, color, rect: pygame.Rect, notch: int) -> None:
    """A rectangle with stepped corners - two overlapping bars, no curves."""
    pygame.draw.rect(surface, color, rect.inflate(-2 * notch, 0))
    pygame.draw.rect(surface, color, rect.inflate(0, -2 * notch))


def draw_panel(surface: pygame.Surface, rect: pygame.Rect, border: tuple[int, int, int]) -> None:
    """Pixel-art frame: hard drop shadow, chunky border, stepped corners and a
    light top edge, instead of a soft rounded translucent box."""
    layer = pygame.Surface((rect.width + PANEL_SHADOW_OFFSET, rect.height + PANEL_SHADOW_OFFSET), pygame.SRCALPHA)
    local = pygame.Rect(0, 0, *rect.size)
    fill_notched(layer, PANEL_SHADOW_COLOR, local.move(PANEL_SHADOW_OFFSET, PANEL_SHADOW_OFFSET), PANEL_NOTCH)
    fill_notched(layer, border, local, PANEL_NOTCH)
    inner = local.inflate(-2 * PANEL_BORDER_WIDTH, -2 * PANEL_BORDER_WIDTH)
    fill_notched(layer, PANEL_COLOR, inner, PANEL_NOTCH // 2)
    highlight = pygame.Rect(inner.left + PANEL_NOTCH, inner.top, inner.width - 2 * PANEL_NOTCH, 2)
    pygame.draw.rect(layer, (255, 255, 255, 50), highlight)
    surface.blit(layer, rect.topleft)


def wrapped(
    font: pygame.font.Font, text: str, width: int, color: tuple[int, int, int]
) -> list[tuple[pygame.font.Font, str, tuple[int, int, int]]]:
    """Wraps text to width and tags each line with the font/color to draw it
    in, ready to hand to draw_lines/draw_card alongside other lines."""
    return [(font, line, color) for line in wrap_text(font, text, width)]


def draw_scrim(surface: pygame.Surface) -> None:
    """Dims whatever's already on the surface, so a card reads as popped up
    in front of busy background art - skip this on a screen with no art to
    dim (a flat fill is already dark enough on its own)."""
    scrim = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    scrim.fill(SCRIM_COLOR)
    surface.blit(scrim, (0, 0))


def draw_lines(
    surface: pygame.Surface,
    lines: list[tuple[pygame.font.Font, str, tuple[int, int, int]]],
    center_x: int,
    top: int,
    *,
    scales: dict[int, float] | None = None,
) -> int:
    """Draw centered lines top to bottom; returns the y below the last one.
    `scales` optionally maps a line's index to a size multiplier (e.g. for a
    pulsing highlight) - line spacing is still based on each line's
    unscaled height, so a pulsing line doesn't jostle the rest of the stack."""
    y = top
    for i, (font, text, color) in enumerate(lines):
        rendered = font.render(text, False, color)
        advance = rendered.get_height() + LINE_GAP
        scale = scales.get(i, 1.0) if scales else 1.0
        if scale != 1.0:
            size = (round(rendered.get_width() * scale), round(rendered.get_height() * scale))
            # scale, not smoothscale: font.render's non-antialiased surfaces
            # aren't a format smoothscale accepts, and a crisp pixel-font
            # scale fits the chunky pixel-art look better anyway.
            rendered = pygame.transform.scale(rendered, size)
        surface.blit(rendered, rendered.get_rect(midtop=(center_x, y)))
        y += advance
    return y


def draw_card(
    surface: pygame.Surface,
    lines: list[tuple[pygame.font.Font, str, tuple[int, int, int]]],
    width: int,
    border: tuple[int, int, int],
    *,
    center: tuple[int, int] | None = None,
    scrim: bool = True,
    scales: dict[int, float] | None = None,
) -> pygame.Rect:
    """A notched panel sized to fit lines, centered on the surface (or on
    `center` if given). Returns the card's rect, in case a caller wants to
    position something else (like an avatar) relative to it. `scales` is
    passed through to draw_lines - see its docstring."""
    height = sum(font.get_linesize() + LINE_GAP for font, _, _ in lines) + PANEL_PADDING * 2
    rect = pygame.Rect(0, 0, width, height)
    rect.center = center or surface.get_rect().center
    if scrim:
        draw_scrim(surface)
    draw_panel(surface, rect, border)
    draw_lines(surface, lines, rect.centerx, rect.top + PANEL_PADDING, scales=scales)
    return rect


# ---------- Bubbles ----------
# A softer, rounded alternative to the notched panel above - used by the
# reef-themed screens (quiz, the welcome sequence) where each separate piece
# of text gets its own bubble instead of sharing one big panel, a nod to
# being underwater.

BUBBLE_FILL_COLOR = (24, 110, 185)  # opaque, so the flowers behind never show through
BUBBLE_NEUTRAL_BORDER = (190, 230, 230)
BUBBLE_MAX_RADIUS = 30
BUBBLE_PADDING_X = 22
BUBBLE_PADDING_Y = 12
BUBBLE_LINE_GAP = 4  # between wrapped lines inside the same bubble
BUBBLE_GAP = 14  # between separate bubbles

class BubblePart(NamedTuple):
    lines: list[str]
    font: pygame.font.Font
    color: tuple[int, int, int]
    border: tuple[int, int, int]
    # Faux-bold (see render_pixel_text) - for the one part on a bubble screen
    # that needs to outweigh the rest, like a quiz question over its options.
    bold: bool = False


def render_pixel_text(
    font: pygame.font.Font, text: str, color: tuple[int, int, int], bold: bool = False
) -> pygame.Surface:
    """Renders one line of the pixel font. PressStart2P only ships one
    weight, so `bold` fakes a heavier one by compositing the glyph with a
    1px offset instead - thickens every stroke a little, like a cheap
    outline font trick."""
    base = font.render(text, False, color)
    if not bold:
        return base
    layer = pygame.Surface((base.get_width() + 1, base.get_height() + 1), pygame.SRCALPHA)
    for offset in ((0, 0), (1, 0), (0, 1), (1, 1)):
        layer.blit(base, offset)
    return layer


def draw_bubble(surface: pygame.Surface, rect: pygame.Rect, border_color: tuple[int, int, int]) -> None:
    """A soft rounded bubble chip: flat solid fill and a colored border -
    instead of the chunky notched panel above."""
    radius = min(rect.height // 2, BUBBLE_MAX_RADIUS)
    layer = pygame.Surface(rect.size, pygame.SRCALPHA)
    local = pygame.Rect(0, 0, *rect.size)
    pygame.draw.rect(layer, BUBBLE_FILL_COLOR, local, border_radius=radius)
    pygame.draw.rect(layer, border_color, local, width=3, border_radius=radius)
    surface.blit(layer, rect.topleft)


BUBBLE_BOB_AMPLITUDE = 3  # pixels
BUBBLE_BOB_HZ = 0.5
BUBBLE_BOB_PHASE_STEP = 1.1  # radians - staggers each bubble so they don't bob in lockstep


def draw_bubble_stack(
    surface: pygame.Surface,
    parts: list[BubblePart],
    *,
    center: tuple[int, int] | None = None,
    elapsed: float = 0.0,
) -> pygame.Rect:
    """Draws each part (its wrapped text lines, font, text color, and border
    color) as its own bubble, stacked and centered as one group - the bubble
    equivalent of draw_card. Returns the group's bounding rect, in case a
    caller wants to position something else (like a portrait) relative to it.
    `elapsed` (seconds since the caller's own clock started, 0 for no
    animation) gives each bubble a gentle, staggered idle bob so the stack
    doesn't sit perfectly still while a visitor reads it."""
    bubbles = []
    for part in parts:
        line_surfaces = [render_pixel_text(part.font, line, part.color, part.bold) for line in part.lines]
        width = max(s.get_width() for s in line_surfaces) + BUBBLE_PADDING_X * 2
        height = (
            sum(s.get_height() for s in line_surfaces)
            + BUBBLE_LINE_GAP * (len(line_surfaces) - 1)
            + BUBBLE_PADDING_Y * 2
        )
        bubbles.append((line_surfaces, width, height, part.border))

    total_height = sum(h for _, _, h, _ in bubbles) + BUBBLE_GAP * (len(bubbles) - 1)
    total_width = max(w for _, w, _, _ in bubbles)
    center_x, center_y = center or surface.get_rect().center
    top = center_y - total_height // 2

    for i, (line_surfaces, width, height, border) in enumerate(bubbles):
        bob = round(
            BUBBLE_BOB_AMPLITUDE
            * math.sin(elapsed * BUBBLE_BOB_HZ * 2 * math.pi + i * BUBBLE_BOB_PHASE_STEP)
        )
        rect = pygame.Rect(0, 0, width, height)
        rect.centerx = center_x
        rect.top = top + bob
        draw_bubble(surface, rect, border)
        line_y = rect.top + BUBBLE_PADDING_Y
        for line_surface in line_surfaces:
            surface.blit(line_surface, line_surface.get_rect(midtop=(center_x, line_y)))
            line_y += line_surface.get_height() + BUBBLE_LINE_GAP
        top += height + BUBBLE_GAP

    return pygame.Rect(
        center_x - total_width // 2, center_y - total_height // 2, total_width, total_height
    )


# ---------- Background flowers ----------
# The real flower sprites (src/sprites/files/flowers) scattered in the
# corners as soft decoration on screens with a flat fill and otherwise-empty
# margins (the welcome sequence, the quiz), instead of leaving that space
# bare.

FLOWER_ALPHA = 150
FLOWER_DISPLAY_HEIGHT = 72
FLOWER_SWAY_AMPLITUDE = 4  # pixels
FLOWER_SWAY_HZ = 0.35
FLOWER_SWAY_PHASE_STEP = 1.3  # radians - staggers each flower so they don't sway in lockstep
FLOWER_PATHS = (
    sprites.FLOWER_PINK["path"],
    sprites.FLOWER_ORANGE["path"],
    sprites.FLOWER_PURPLE["path"],
    sprites.FLOWER_GREEN["path"],
)
# Ringed around the edges (corners, top/bottom, mid-sides), clear of the
# centered content every screen that uses these actually has. The 4 sprites
# are cycled across the spots.
BACKGROUND_FLOWER_SPOTS = (
    (80, 65), (250, 42), (710, 42), (880, 65),
    (45, 270), (915, 270),
    (80, 475), (250, 498), (710, 498), (880, 475),
)

_background_flower_cache: list[pygame.Surface] | None = None


def _background_flower_images() -> list[pygame.Surface]:
    """Loads and scales the flower sprites once, translucent so they read
    as soft background decoration rather than foreground content."""
    global _background_flower_cache
    if _background_flower_cache is None:
        images = []
        for path in FLOWER_PATHS:
            raw = pygame.image.load(path).convert_alpha()
            scale = FLOWER_DISPLAY_HEIGHT / raw.get_height()
            size = (round(raw.get_width() * scale), FLOWER_DISPLAY_HEIGHT)
            image = pygame.transform.smoothscale(raw, size)
            image.set_alpha(FLOWER_ALPHA)
            images.append(image)
        _background_flower_cache = images
    return _background_flower_cache


def draw_background_flowers(surface: pygame.Surface, elapsed: float = 0.0) -> None:
    """Flower sprites ringed around the screen edges - call right after filling the
    background, before any card/bubble/portrait, so they always sit behind
    the actual content. `elapsed` (seconds since the caller's own clock
    started, 0 for no animation) gives each flower a gentle, staggered sway."""
    images = _background_flower_images()
    for i, center in enumerate(BACKGROUND_FLOWER_SPOTS):
        image = images[i % len(images)]
        sway = round(
            FLOWER_SWAY_AMPLITUDE * math.sin(elapsed * FLOWER_SWAY_HZ * 2 * math.pi + i * FLOWER_SWAY_PHASE_STEP)
        )
        surface.blit(image, image.get_rect(center=(center[0] + sway, center[1])))
