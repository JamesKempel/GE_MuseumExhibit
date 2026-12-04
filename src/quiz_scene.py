import random
import time
from typing import Callable

import pygame

import audio
from constants import BUTTON_ENTER_EVENT, BUTTON_NEXT_EVENT, BUTTON_PREV_EVENT, WINDOW_SIZE
from fireworks import Particle, draw_particles, make_particles
from quiz_questions import QuizQuestion, random_question
from ui_style import (
    ACCENT_COLOR,
    BUBBLE_NEUTRAL_BORDER,
    BUBBLE_PADDING_X,
    GOOD_COLOR,
    REEF_ACCENT_COLOR,
    SCREEN_BG_COLOR,
    TEXT_COLOR,
    WARNING_COLOR,
    BubblePart,
    Fonts,
    draw_background_flowers,
    draw_bubble_stack,
    wrap_text,
)

QUIZ_BASE_BONUS = 4
QUIZ_TIME_LIMIT_SECONDS = 10.0
QUIZ_SPEED_BONUS_PER_SECOND = 0.05
FEEDBACK_SECONDS = 1.5
START_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)
MAX_BUBBLE_WIDTH = 900

# The question needs to clearly outrank the answer options, not just differ
# from them - bigger (title-sized), bold, and its own color (gold, same
# emphasis role the rest of the app already uses it for) rather than the
# plain white every option defaults to.
QUESTION_COLOR = ACCENT_COLOR

# Where each firework burst launches from (fractions of the window size),
# spread across the top of the screen above the question card.
FIREWORK_ORIGINS = [
    (round(WINDOW_SIZE[0] * frac_x), round(WINDOW_SIZE[1] * frac_y))
    for frac_x, frac_y in ((0.2, 0.25), (0.5, 0.18), (0.8, 0.25))
]


def compute_bonus(correct: bool, seconds_taken: float) -> int:
    if not correct:
        return 0
    seconds_remaining = max(0.0, QUIZ_TIME_LIMIT_SECONDS - seconds_taken)
    multiplier = 1 + QUIZ_SPEED_BONUS_PER_SECOND * seconds_remaining
    return round(QUIZ_BASE_BONUS * multiplier)


def _shuffled(question: QuizQuestion, rng: random.Random) -> QuizQuestion:
    """Returns a new QuizQuestion with the options in a random order, so
    the correct answer isn't always at a predictable position - a kid
    mashing Enter shouldn't reliably land on it."""
    indices = list(range(len(question.options)))
    rng.shuffle(indices)
    new_options = tuple(question.options[i] for i in indices)
    new_correct_index = indices.index(question.correct_index)
    return QuizQuestion(text=question.text, options=new_options, correct_index=new_correct_index)


class QuizScene:
    """A single trivia question from the just-played habitat's pool.
    One attempt; a correct answer adds a small, speed-scaled bonus to
    that round's score. The answer timer is never displayed or saved -
    it only feeds compute_bonus."""

    def __init__(
        self,
        habitat_name: str,
        base_score: int,
        go_to_leaderboard: Callable[[int], None],
        question: QuizQuestion | None = None,
        shuffle: bool = True,
        rng: random.Random | None = None,
    ) -> None:
        self._rng = rng or random.Random()
        base_question = question if question is not None else random_question(habitat_name)
        self._question = _shuffled(base_question, self._rng) if shuffle else base_question
        self._base_score = base_score
        self._go_to_leaderboard = go_to_leaderboard
        self._focused_index = 0
        self._answered = False
        self._correct = False
        self._final_score = base_score
        audio.play_music()  # plays for the whole question, stops on the way out
        self._start_time = time.monotonic()
        self._elapsed = 0.0
        self._feedback_elapsed = 0.0
        self._fonts = Fonts.create()
        self._particles: list[Particle] = []

    def handle_event(self, event: pygame.event.Event) -> None:
        if self._answered:
            return
        if event.type == BUTTON_PREV_EVENT or (
            event.type == pygame.KEYDOWN and event.key in (pygame.K_LEFT, pygame.K_UP)
        ):
            self._move_focus(-1)
        elif event.type == BUTTON_NEXT_EVENT or (
            event.type == pygame.KEYDOWN and event.key in (pygame.K_RIGHT, pygame.K_DOWN)
        ):
            self._move_focus(1)
        elif event.type == BUTTON_ENTER_EVENT or (
            event.type == pygame.KEYDOWN and event.key in START_KEYS
        ):
            self._submit()

    def _move_focus(self, step: int) -> None:
        self._focused_index = (self._focused_index + step) % len(self._question.options)

    def _submit(self) -> None:
        seconds_taken = time.monotonic() - self._start_time
        self._correct = self._focused_index == self._question.correct_index
        bonus = compute_bonus(self._correct, seconds_taken)
        self._final_score = self._base_score + bonus
        self._answered = True
        if self._correct:
            self._particles = make_particles(FIREWORK_ORIGINS, self._rng)
            audio.play(audio.FIREWORK)
        audio.play(audio.QUIZ_CORRECT if self._correct else audio.QUIZ_WRONG)

    def update(self, dt: float) -> None:
        self._elapsed += dt
        if not self._answered:
            return
        self._feedback_elapsed += dt
        if self._feedback_elapsed >= FEEDBACK_SECONDS:
            audio.stop_music()
            self._go_to_leaderboard(self._final_score)

    def _parts(self) -> list[BubblePart]:
        """Each entry is one bubble: its wrapped text lines, the font and
        text color to render them in, and the bubble's border color."""
        max_text_width = MAX_BUBBLE_WIDTH - BUBBLE_PADDING_X * 2
        parts = [
            BubblePart(
                wrap_text(self._fonts.title, self._question.text, max_text_width),
                self._fonts.title,
                QUESTION_COLOR,
                BUBBLE_NEUTRAL_BORDER,
                bold=True,
            )
        ]
        for i, option in enumerate(self._question.options):
            # Every option shares one color/border except whichever is
            # focused (or, once answered, correct/wrong) - that's the only
            # one that should stand out from the rest.
            color = TEXT_COLOR
            border = BUBBLE_NEUTRAL_BORDER
            if self._answered:
                if i == self._question.correct_index:
                    color = border = GOOD_COLOR
                elif i == self._focused_index:
                    color = border = WARNING_COLOR
            elif i == self._focused_index:
                color = border = REEF_ACCENT_COLOR
            letter = chr(ord("A") + i)
            lines = wrap_text(self._fonts.body, f"{letter}) {option}", max_text_width)
            parts.append(BubblePart(lines, self._fonts.body, color, border))
        if self._answered:
            feedback_color = GOOD_COLOR if self._correct else WARNING_COLOR
            feedback = "Correct!" if self._correct else "Not quite..."
            parts.append(BubblePart([feedback], self._fonts.title, feedback_color, feedback_color))
        return parts

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(SCREEN_BG_COLOR)
        draw_background_flowers(surface, self._elapsed)
        draw_bubble_stack(surface, self._parts(), elapsed=self._elapsed)
        if self._particles:
            draw_particles(surface, self._particles, self._feedback_elapsed)
