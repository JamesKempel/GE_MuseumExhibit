import pygame

pygame.init()
pygame.display.set_mode((1, 1))

from constants import BUTTON_ENTER_EVENT
from title_scene import TitleScene


def test_nothing_happens_until_a_press():
    calls = []
    scene = TitleScene(start_game=lambda: calls.append(True))
    scene.update(60.0)
    scene.draw(pygame.Surface((960, 540)))
    assert calls == []


def test_the_button_starts_the_game():
    calls = []
    scene = TitleScene(start_game=lambda: calls.append(True))
    scene.handle_event(pygame.event.Event(BUTTON_ENTER_EVENT))
    assert calls == [True]


def test_enter_key_starts_the_game():
    calls = []
    scene = TitleScene(start_game=lambda: calls.append(True))
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    assert calls == [True]


def test_other_keys_are_ignored():
    calls = []
    scene = TitleScene(start_game=lambda: calls.append(True))
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a))
    assert calls == []
