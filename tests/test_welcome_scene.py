import pygame

pygame.init()
pygame.display.set_mode((1, 1))

from constants import BUTTON_ENTER_EVENT
from welcome_scene import INTRO_VIDEO_PATH, WelcomeScene

FRAME_DT = 1 / 30
MISSING_VIDEO = "/nonexistent/intro.mp4"


def _press_enter(scene: WelcomeScene) -> None:
    scene.handle_event(pygame.event.Event(BUTTON_ENTER_EVENT))


def test_enter_does_not_skip_the_intro():
    calls = []
    scene = WelcomeScene(go_to_main_menu=lambda: calls.append(True))
    scene.update(5.0)
    _press_enter(scene)
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    assert calls == []


def test_the_video_plays_to_the_end_then_goes_to_the_main_menu():
    calls = []
    scene = WelcomeScene(go_to_main_menu=lambda: calls.append(True))
    surface = pygame.Surface((960, 540))
    for _ in range(30 * 40):  # well past the ~24s video
        if calls:
            break
        scene.update(FRAME_DT)
        scene.draw(surface)
    assert calls == [True]


def test_draw_shows_a_video_frame():
    scene = WelcomeScene(go_to_main_menu=lambda: None)
    surface = pygame.Surface((960, 540))
    scene.update(2.0)
    scene.draw(surface)
    assert scene._video.frame is not None


def test_a_missing_video_goes_straight_to_the_main_menu():
    calls = []
    scene = WelcomeScene(go_to_main_menu=lambda: calls.append(True), video_path=MISSING_VIDEO)
    scene.update(FRAME_DT)
    scene.draw(pygame.Surface((960, 540)))
    assert calls == [True]


def test_the_intro_video_file_ships_with_the_game():
    from pathlib import Path

    assert Path(INTRO_VIDEO_PATH).is_file()
