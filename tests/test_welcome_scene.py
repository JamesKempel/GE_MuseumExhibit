import pygame

pygame.init()
pygame.display.set_mode((1, 1))

from constants import BUTTON_ENTER_EVENT
from welcome_scene import MESSAGES, MIN_READ_SECONDS, WelcomeScene


def _press_enter(scene: WelcomeScene) -> None:
    scene.handle_event(pygame.event.Event(BUTTON_ENTER_EVENT))


def test_starts_on_the_first_bubble():
    scene = WelcomeScene(go_to_main_menu=lambda: None)
    assert scene._page == 0


def test_enter_is_ignored_during_the_minimum_read_pause():
    scene = WelcomeScene(go_to_main_menu=lambda: None)
    _press_enter(scene)
    assert scene._page == 0


def test_enter_advances_one_bubble_at_a_time_after_the_read_pause():
    scene = WelcomeScene(go_to_main_menu=lambda: None)
    for expected_page in range(1, len(MESSAGES)):
        scene.update(MIN_READ_SECONDS + 1.0)
        _press_enter(scene)
        assert scene._page == expected_page


def test_advancing_past_the_last_bubble_goes_to_the_main_menu():
    calls = []
    scene = WelcomeScene(go_to_main_menu=lambda: calls.append(True))
    for _ in range(len(MESSAGES)):
        scene.update(MIN_READ_SECONDS + 1.0)
        _press_enter(scene)
    assert calls == [True]


def test_draw_does_not_crash_on_every_bubble():
    scene = WelcomeScene(go_to_main_menu=lambda: None)
    surface = pygame.Surface((960, 540))
    for _ in range(len(MESSAGES)):
        scene.update(MIN_READ_SECONDS + 1.0)
        scene.draw(surface)
        _press_enter(scene)


if __name__ == "__main__":
    test_starts_on_the_first_bubble()
    test_enter_is_ignored_during_the_minimum_read_pause()
    test_enter_advances_one_bubble_at_a_time_after_the_read_pause()
    test_advancing_past_the_last_bubble_goes_to_the_main_menu()
    test_draw_does_not_crash_on_every_bubble()
    print("OK")
