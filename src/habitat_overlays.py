"""Drawing for the timed habitat round: HUD, intro cards, phase 2 hints and
highlights, and the results card. Pure drawing - no game state changes."""

import math

import pygame

from habitat_round import COMBINATION_SIZE, HabitatRound, Hint
from krabby_patty import draw_patty_stack
from ui_style import (
    ACCENT_COLOR,
    GOOD_COLOR,
    LINE_GAP,
    MUTED_TEXT_COLOR,
    PANEL_PADDING,
    TEXT_COLOR,
    WARNING_COLOR,
    Fonts,
    draw_card as _card,
    draw_panel as _draw_panel,
    wrapped as _wrapped,
)

HUD_TOP = 16
# Countdown turns red for the last this-much of a phase's total time (same
# window phase 1 already used: 5s of its 40s) - a flat 5s would instead eat a
# third of phase 2's shorter time, making it feel far more rushed.
TIMER_WARNING_FRACTION = 0.125
STOPWATCH_RADIUS = 8
STOPWATCH_GAP = 6
HIGHLIGHT_PULSE_HZ = 2.0


# ---------- HUD ----------

START_PROMPT = "Press Enter or the button to start"


def _patty_word(count: int) -> str:
    return "Krabby Patty" if count == 1 else "Krabby Patties"


def _draw_stopwatch(surface: pygame.Surface, center: tuple[int, int], color) -> None:
    x, y = center
    pygame.draw.rect(surface, color, (x - 2, y - STOPWATCH_RADIUS - 4, 4, 3))  # top button
    pygame.draw.circle(surface, color, center, STOPWATCH_RADIUS, width=2)
    pygame.draw.line(surface, color, center, (x, y - STOPWATCH_RADIUS + 3), 2)
    pygame.draw.line(surface, color, center, (x + 3, y), 2)


def _draw_countdown(
    surface: pygame.Surface,
    fonts: Fonts,
    time_left: float,
    phase_seconds: float,
    midbottom: tuple[int, int],
) -> None:
    """Small stopwatch + "0:37" riding on top of the patty stack, so it's
    clear the stack is a timer."""
    seconds = math.ceil(time_left)
    warning_seconds = phase_seconds * TIMER_WARNING_FRACTION
    color = WARNING_COLOR if seconds <= warning_seconds else TEXT_COLOR
    text = fonts.small.render(f"{seconds // 60}:{seconds % 60:02d}", False, color)
    icon_width = STOPWATCH_RADIUS * 2
    content = pygame.Rect(0, 0, icon_width + STOPWATCH_GAP + text.get_width(), text.get_height())
    content.midbottom = midbottom
    _draw_panel(surface, content.inflate(20, 10), color)
    _draw_stopwatch(surface, (content.left + STOPWATCH_RADIUS, content.centery + 1), color)
    surface.blit(text, text.get_rect(midleft=(content.left + icon_width + STOPWATCH_GAP, content.centery)))


def draw_hud(
    surface: pygame.Surface,
    fonts: Fonts,
    round_: HabitatRound,
    patty: pygame.Surface,
    elapsed: float,
) -> None:
    """The timer is the patty stack on the left; the banked score is top right."""
    count = round_.patties_left
    seconds_until_next_loss = round_.time_left - (count - 1) * round_.rules.seconds_per_patty
    top = draw_patty_stack(surface, patty, count, seconds_until_next_loss, elapsed)

    _draw_countdown(
        surface, fonts, round_.time_left, round_.rules.seconds, midbottom=(top.centerx, top.top - 10)
    )

    score = fonts.body.render(f"{_patty_word(round_.score)}: {round_.score}", False, TEXT_COLOR)
    picks = fonts.small.render(
        f"Statues {len(round_.pieces)}/{COMBINATION_SIZE}", False, MUTED_TEXT_COLOR
    )
    score_rect = score.get_rect(topright=(surface.get_width() - 24, HUD_TOP + 8))
    picks_rect = picks.get_rect(topright=(score_rect.right, score_rect.bottom + 4))
    _draw_panel(surface, score_rect.union(picks_rect).inflate(28, 16), ACCENT_COLOR)
    surface.blit(score, score_rect)
    surface.blit(picks, picks_rect)


# ---------- Intro cards ----------

def _phase_1_instructions(round_: HabitatRound) -> str:
    return f"Scan {COMBINATION_SIZE} statues that {round_.habitat.name} would love."


def _phase_2_instructions(round_: HabitatRound) -> str:
    wrong = len(round_.hints())
    return (
        f"{wrong} {'thing needs' if wrong == 1 else 'things need'} fixing. "
        "Scan a new statue to swap one out."
    )


def _start_prompt_line(fonts: Fonts, read_seconds_left: float) -> tuple[pygame.font.Font, str, tuple[int, int, int]]:
    """While the reading pause is still running, show a countdown instead of
    the prompt, so Enter/the button can't skip past the text unread."""
    if read_seconds_left > 0:
        return (fonts.body, f"Get ready... {math.ceil(read_seconds_left)}", MUTED_TEXT_COLOR)
    return (fonts.body, START_PROMPT, ACCENT_COLOR)


def draw_intro(
    surface: pygame.Surface, fonts: Fonts, round_: HabitatRound, read_seconds_left: float = 0.0
) -> None:
    habitat = round_.habitat
    width = 700
    text_width = width - PANEL_PADDING * 2
    if round_.phase == 1:
        heading, border = f"Phase 1: Build {habitat.name}'s habitat!", ACCENT_COLOR
        instructions = _phase_1_instructions(round_)
    else:
        heading, border = "Phase 2: Not quite - fix it!", WARNING_COLOR
        instructions = _phase_2_instructions(round_)
    lines = [
        *_wrapped(fonts.title, heading, text_width, border),
        (fonts.small, "", TEXT_COLOR),
        *_wrapped(fonts.body, habitat.blurb, text_width, TEXT_COLOR),
        (fonts.small, "", TEXT_COLOR),
        *_wrapped(fonts.body, instructions, text_width, TEXT_COLOR),
        (fonts.small, "", TEXT_COLOR),
        _start_prompt_line(fonts, read_seconds_left),
    ]
    _card(surface, lines, width, border)


# ---------- Phase 2 ----------

def draw_highlight(
    surface: pygame.Surface, fonts: Fonts, rect: pygame.Rect, number: int, elapsed: float
) -> None:
    pulse = 0.5 + 0.5 * math.sin(elapsed * HIGHLIGHT_PULSE_HZ * 2 * math.pi)
    radius = max(rect.width, rect.height) // 2 + 10 + round(4 * pulse)
    pygame.draw.circle(surface, WARNING_COLOR, rect.center, radius, width=4)
    badge = fonts.small.render(str(number), False, TEXT_COLOR)
    badge_center = (rect.centerx + radius - 4, rect.centery - radius + 4)
    pygame.draw.circle(surface, WARNING_COLOR, badge_center, 13)
    surface.blit(badge, badge.get_rect(center=badge_center))


def draw_hint_panel(
    surface: pygame.Surface, fonts: Fonts, hint: Hint, number: int, total: int
) -> None:
    """Shows one hint at a time, at a larger size, instead of stacking every
    wrong statue's hint on screen together - reading this under a live
    countdown is already the densest moment in the game, so only one hint
    competes for attention (HabitatScene cycles through the rest, automatically
    and via the prev/next buttons). Only the nudge toward what fits here is
    shown - not hint.why's explanation of what the wrong statue actually is,
    which just slowed down reading it under the timer."""
    width = 620
    text_width = width - PANEL_PADDING * 2
    label = f"Hint {number} of {total}" if total > 1 else "Hint"
    body = hint.need or "Try swapping this one out."
    lines = [(fonts.small, label, ACCENT_COLOR), *_wrapped(fonts.body, body, text_width, TEXT_COLOR)]
    height = sum(font.get_linesize() + LINE_GAP for font, _, _ in lines) + PANEL_PADDING
    rect = pygame.Rect(0, 0, width, height)
    rect.midtop = (surface.get_width() // 2, 110)
    _draw_panel(surface, rect, WARNING_COLOR)
    y = rect.top + PANEL_PADDING // 2
    for font, text, color in lines:
        rendered = font.render(text, False, color)
        surface.blit(rendered, (rect.left + PANEL_PADDING, y))
        y += font.get_linesize() + LINE_GAP


# ---------- Results ----------

def draw_results(
    surface: pygame.Surface, fonts: Fonts, round_: HabitatRound, read_seconds_left: float = 0.0
) -> None:
    if round_.perfect_first_try:
        heading, border = "Perfect habitat on the first try!", GOOD_COLOR
    elif round_.is_perfect:
        heading, border = "You fixed it - perfect habitat!", GOOD_COLOR
    else:
        heading, border = "Nice try! Let's see what you earned.", WARNING_COLOR
    lines = _wrapped(fonts.title, heading, 700 - PANEL_PADDING * 2, border)
    for entry in round_.ledger:
        color = TEXT_COLOR if entry.patties else MUTED_TEXT_COLOR
        lines.append((fonts.small, f"Phase {entry.phase} - {entry.label}: +{entry.patties}", color))
    if read_seconds_left > 0:
        next_step = (fonts.small, f"Get ready... {math.ceil(read_seconds_left)}", MUTED_TEXT_COLOR)
    else:
        next_step = (fonts.small, "Press Enter or the button to go back to the menu", MUTED_TEXT_COLOR)
    lines += [
        (fonts.small, "", TEXT_COLOR),
        *_wrapped(fonts.title, f"Total: {round_.score} {_patty_word(round_.score)}", 700 - PANEL_PADDING * 2, ACCENT_COLOR),
        next_step,
    ]
    _card(surface, lines, 700, border)
