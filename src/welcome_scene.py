"""The intro shown before every exhibit run: the SpongeBob intro video, then
on to the main menu. It can't be skipped, and it doesn't move on by itself
either: when it ends it holds on the last frame until the visitor presses
Enter/the button (the video's own last frame says "press the Krabby Patty
to continue", so there's no separate on-screen prompt). This plays every single time someone reaches the main
menu, not just once per kiosk boot - a visitor who walks away mid-intro
shouldn't leave the next one without ever seeing it.

If the video can't be played (file missing, undecodable) the scene moves
straight on to the menu rather than blocking the exhibit."""

import logging
from typing import Callable

import pygame

import sprites
from constants import BUTTON_ENTER_EVENT, WINDOW_SIZE
from intro_video import IntroVideo, load_soundtrack

START_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)

# A press only counts this long after the video ends, so someone mashing the
# button during the last seconds doesn't blow straight past the end screen.
CONTINUE_AFTER_SECONDS = 0.7

INTRO_VIDEO_PATH = str(sprites.VIDEO_DIR / "intro.mp4")

logger = logging.getLogger(__name__)


class WelcomeScene:
    """Plays every time the game returns to the main menu - see game.py's
    go_to_menu(), which shows this scene first and hands it the function
    that actually shows MainMenuScene, to call once the visitor presses
    continue after the video ends."""

    def __init__(
        self, go_to_main_menu: Callable[[], None], video_path: str = INTRO_VIDEO_PATH
    ) -> None:
        self._go_to_main_menu = go_to_main_menu
        self._elapsed = 0.0
        self._done = False
        self._ended_at: float | None = None  # when the video ran out, if it has
        self._video = self._open_video(video_path)
        self._soundtrack = load_soundtrack(video_path) if self._video else None
        if self._soundtrack:
            self._soundtrack.play()

    @staticmethod
    def _open_video(path: str) -> IntroVideo | None:
        try:
            return IntroVideo(path, WINDOW_SIZE)
        except Exception:  # av.error.*, FileNotFoundError, ... - never block the exhibit
            logger.exception("Could not open intro video %s; skipping intro", path)
            return None

    def handle_event(self, event: pygame.event.Event) -> None:
        """Input is ignored while the video plays; once it has ended, Enter/the
        button moves on to the menu."""
        pressed = event.type == BUTTON_ENTER_EVENT or (
            event.type == pygame.KEYDOWN and event.key in START_KEYS
        )
        if pressed and self._can_continue:
            self._finish()

    @property
    def _can_continue(self) -> bool:
        return self._ended_at is not None and self._elapsed - self._ended_at >= CONTINUE_AFTER_SECONDS

    def update(self, dt: float) -> None:
        self._elapsed += dt
        if self._video is None:
            self._finish()
            return
        try:
            self._video.advance_to(self._elapsed)
        except Exception:
            logger.exception("Intro video failed mid-playback; skipping the rest")
            self._finish()
            return
        if self._video.finished and self._ended_at is None:
            self._ended_at = self._elapsed  # hold on the last frame

    def _finish(self) -> None:
        if self._done:
            return
        self._done = True
        if self._soundtrack:
            self._soundtrack.stop()
        if self._video:
            self._video.close()
        self._go_to_main_menu()

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill((0, 0, 0))
        if self._video is None or self._video.frame is None:
            return
        surface.blit(self._video.frame, (0, 0))
