import pygame

pygame.init()
pygame.display.set_mode((1, 1))

from constants import BUTTON_ENTER_EVENT
from welcome_scene import CONTINUE_AFTER_SECONDS, INTRO_VIDEO_PATH, WelcomeScene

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


def _play_to_the_end(scene: WelcomeScene) -> None:
    surface = pygame.Surface((960, 540))
    for _ in range(30 * 40):  # well past the ~24s video
        scene.update(FRAME_DT)
        scene.draw(surface)
        if scene._ended_at is not None:
            return
    raise AssertionError("video never ended")


def test_the_video_does_not_move_on_by_itself_when_it_ends():
    calls = []
    scene = WelcomeScene(go_to_main_menu=lambda: calls.append(True))
    _play_to_the_end(scene)
    for _ in range(300):
        scene.update(FRAME_DT)
        scene.draw(pygame.Surface((960, 540)))
    assert calls == []


def test_press_after_the_end_goes_to_the_main_menu():
    calls = []
    scene = WelcomeScene(go_to_main_menu=lambda: calls.append(True))
    _play_to_the_end(scene)
    scene.update(CONTINUE_AFTER_SECONDS + 0.1)
    _press_enter(scene)
    assert calls == [True]


def test_press_right_as_the_video_ends_is_ignored():
    calls = []
    scene = WelcomeScene(go_to_main_menu=lambda: calls.append(True))
    _play_to_the_end(scene)
    _press_enter(scene)
    assert calls == []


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
