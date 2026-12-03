import pygame

pygame.init()
pygame.display.set_mode((1, 1))

from constants import BUTTON_ENTER_EVENT, BUTTON_NEXT_EVENT, BUTTON_PREV_EVENT
from scenes import MainMenuScene


def _make_scene(calls):
    return MainMenuScene(
        go_to_patrick_house=lambda: calls.append("patrick"),
        go_to_sandy_treedome=lambda: calls.append("sandy"),
        go_to_spongebob_house=lambda: calls.append("spongebob"),
        go_to_squidward_house=lambda: calls.append("squidward"),
        go_to_krusty_krab=lambda: calls.append("krusty_krab"),
    )


def test_only_the_three_enabled_habitats_are_buttons():
    # Sandy and Krabs are disabled right now (scenes.SANDY_ENABLED /
    # MR_KRABS_ENABLED) - update this if/when the enabled trio changes again.
    scene = _make_scene([])
    assert [button.label for button in scene._buttons] == [
        "Patrick's House",
        "SpongeBob's House",
        "Squidward's House",
    ]


def test_prev_and_next_move_focus_with_wraparound():
    scene = _make_scene([])
    assert scene._focused_index == 0
    scene.handle_event(pygame.event.Event(BUTTON_PREV_EVENT))
    assert scene._focused_index == 2  # wraps to the last of the 3 enabled buttons
    scene.handle_event(pygame.event.Event(BUTTON_NEXT_EVENT))
    assert scene._focused_index == 0


def test_enter_activates_the_focused_button():
    calls = []
    scene = _make_scene(calls)
    scene.handle_event(pygame.event.Event(BUTTON_NEXT_EVENT))  # focus -> SpongeBob
    scene.handle_event(pygame.event.Event(BUTTON_ENTER_EVENT))
    assert calls == ["spongebob"]


def test_each_enabled_habitat_button_activates_its_own_callback():
    calls = []
    scene = _make_scene(calls)
    scene._activate(0)  # Patrick
    scene._activate(1)  # SpongeBob
    scene._activate(2)  # Squidward
    assert calls == ["patrick", "spongebob", "squidward"]


def test_disabled_habitats_are_never_activated():
    calls = []
    scene = _make_scene(calls)
    for index in range(len(scene._buttons)):
        scene._activate(index)
    assert "sandy" not in calls
    assert "krusty_krab" not in calls


if __name__ == "__main__":
    test_only_the_three_enabled_habitats_are_buttons()
    test_prev_and_next_move_focus_with_wraparound()
    test_enter_activates_the_focused_button()
    test_each_enabled_habitat_button_activates_its_own_callback()
    test_disabled_habitats_are_never_activated()
    print("OK")
