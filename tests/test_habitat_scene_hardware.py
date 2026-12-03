import pygame

pygame.init()
pygame.display.set_mode((1, 1))

import habitats
from constants import BUTTON_ENTER_EVENT, BUTTON_NEXT_EVENT, BUTTON_PREV_EVENT
from habitat_round import PHASE_1, PHASE_2, Stage
from habitat_scene import HINT_CYCLE_SECONDS, MIN_READ_SECONDS, PHASE_2_GRACE_SECONDS, HabitatScene


class StubReader:
    def __init__(self):
        self.scores_sent = []
        self._queued_events = []

    def drain(self):
        pass

    def poll_events(self):
        events, self._queued_events = self._queued_events, []
        return events

    def send_score(self, score):
        self.scores_sent.append(score)

    def queue_scan(self, statue):
        self._queued_events.append(statue)


def _make_scene(reader, habitat=habitats.PATRICK, go_to_quiz=lambda score: None):
    return HabitatScene(habitat=habitat, go_to_menu=lambda: None, go_to_quiz=go_to_quiz, rfid_reader=reader)


def _press_start(scene):
    """Clear the mandatory reading pause on the current intro/results card,
    then press Enter/the button to actually advance past it."""
    scene.update(MIN_READ_SECONDS)
    scene.handle_event(pygame.event.Event(BUTTON_ENTER_EVENT))


def test_scene_pushes_zero_on_entry():
    reader = StubReader()
    _make_scene(reader)
    assert reader.scores_sent == [0]


def test_prev_and_next_events_do_not_advance_the_round():
    reader = StubReader()
    scene = _make_scene(reader)
    stage_before = scene._round.stage
    scene.handle_event(pygame.event.Event(BUTTON_PREV_EVENT))
    scene.handle_event(pygame.event.Event(BUTTON_NEXT_EVENT))
    assert scene._round.stage == stage_before


def test_enter_event_advances_the_round():
    reader = StubReader()
    scene = _make_scene(reader)
    _press_start(scene)
    assert scene._round.stage == Stage.PHASE_1


def test_enter_event_is_ignored_during_the_reading_pause():
    reader = StubReader()
    scene = _make_scene(reader)
    scene.handle_event(pygame.event.Event(BUTTON_ENTER_EVENT))
    assert scene._round.stage == Stage.INTRO_1  # too soon - card just appeared

    scene.update(MIN_READ_SECONDS - 0.1)
    scene.handle_event(pygame.event.Event(BUTTON_ENTER_EVENT))
    assert scene._round.stage == Stage.INTRO_1  # still inside the pause

    scene.update(0.2)
    scene.handle_event(pygame.event.Event(BUTTON_ENTER_EVENT))
    assert scene._round.stage == Stage.PHASE_1  # pause has elapsed


def test_phase_2_countdown_is_frozen_during_the_grace_period():
    reader = StubReader()
    scene = _make_scene(reader, habitat=habitats.PATRICK)
    _press_start(scene)  # start phase 1
    scene.update(999.0)  # time out with nothing scanned -> not perfect -> INTRO_2
    assert scene._round.stage == Stage.INTRO_2

    _press_start(scene)  # start phase 2
    assert scene._round.stage == Stage.PHASE_2
    assert scene._round.time_left == PHASE_2.seconds

    scene.update(PHASE_2_GRACE_SECONDS - 0.1)  # still inside the grace window
    assert scene._round.time_left == PHASE_2.seconds  # countdown hasn't moved yet

    scene.update(0.2)  # grace window has now elapsed
    assert scene._round.time_left < PHASE_2.seconds  # countdown is ticking again


def _start_phase_2_with_three_wrong_statues(scene, reader):
    """Sandy's 3 placements are TREE/ACORN/SUN - none of these fit, so this
    fills the combination with 3 wrong statues and lands in phase 2 with 3
    hints and no empty slots."""
    _press_start(scene)  # start phase 1
    for statue in ("ROCK", "CLAM", "SHELL"):
        reader.queue_scan(statue)
    scene.update(0.0)  # combination full -> phase 1 ends, not perfect -> INTRO_2
    assert scene._round.stage == Stage.INTRO_2
    _press_start(scene)  # start phase 2
    assert scene._round.stage == Stage.PHASE_2
    assert len(scene._round.hints()) == 3


def test_phase_2_hint_auto_advances_through_every_wrong_statue():
    reader = StubReader()
    scene = _make_scene(reader, habitat=habitats.SANDY)
    _start_phase_2_with_three_wrong_statues(scene, reader)
    assert scene._hint_index == 0  # starts on the first hint

    scene.update(HINT_CYCLE_SECONDS - 0.1)
    assert scene._hint_index == 0  # not time to advance yet

    scene.update(0.2)
    assert scene._hint_index == 1  # auto-advanced to the next wrong statue

    scene.update(HINT_CYCLE_SECONDS)
    assert scene._hint_index == 2  # advances again


def test_phase_2_hint_nav_buttons_jump_immediately():
    reader = StubReader()
    scene = _make_scene(reader, habitat=habitats.SANDY)
    _start_phase_2_with_three_wrong_statues(scene, reader)
    assert scene._hint_index == 0

    scene.handle_event(pygame.event.Event(BUTTON_NEXT_EVENT))
    assert scene._hint_index == 1

    scene.handle_event(pygame.event.Event(BUTTON_PREV_EVENT))
    assert scene._hint_index == 0

    scene.handle_event(pygame.event.Event(BUTTON_PREV_EVENT))  # wraps backward
    assert scene._hint_index == 2


def test_phase_2_hint_index_resets_once_the_hint_list_shrinks_below_it():
    reader = StubReader()
    scene = _make_scene(reader, habitat=habitats.SANDY)
    _start_phase_2_with_three_wrong_statues(scene, reader)
    scene.handle_event(pygame.event.Event(BUTTON_NEXT_EVENT))
    scene.handle_event(pygame.event.Event(BUTTON_NEXT_EVENT))
    assert scene._hint_index == 2  # focused on the 3rd (last) wrong statue

    reader.queue_scan("TREE")  # fixes the first wrong slot (ROCK)
    scene.update(0.0)
    assert len(scene._round.hints()) == 2
    assert scene._hint_index == 0  # clamped back into range, not left dangling


def test_score_is_pushed_again_only_when_it_changes():
    reader = StubReader()
    scene = _make_scene(reader)
    _press_start(scene)  # start phase 1
    scene.update(0.0)
    sent_count = len(reader.scores_sent)
    scene.update(0.0)  # nothing scanned, score unchanged
    assert len(reader.scores_sent) == sent_count

    # Completing Patrick's full combination both updates live_score (as each
    # statue lands) and banks phase 1 (since the combination is now full),
    # so by the end round.score and live_score agree again.
    for statue in ("SEA_URCHIN", "FISH", "ROCK"):
        reader.queue_scan(statue)
    scene.update(0.0)
    assert reader.scores_sent[-1] == scene._round.score
    assert reader.scores_sent[-1] > 0


def test_lcd_score_updates_immediately_when_a_statue_is_placed_not_just_when_banked():
    reader = StubReader()
    scene = _make_scene(reader, habitat=habitats.PATRICK)
    _press_start(scene)  # start phase 1
    reader.queue_scan("SEA_URCHIN")  # fits Patrick, but only 1 of 3 - doesn't bank yet
    scene.update(0.0)

    assert scene._round.score == 0  # phase 1 hasn't ended, so nothing's officially banked
    assert reader.scores_sent[-1] > 0  # but the LCD already reflects the pending patties
    assert reader.scores_sent[-1] == scene._round.live_score


def test_scan_that_fits_spawns_flying_patties():
    reader = StubReader()
    scene = _make_scene(reader)
    _press_start(scene)  # start phase 1
    reader.queue_scan("SEA_URCHIN")  # fits Patrick
    scene.update(0.0)
    assert len(scene._flying_patties._patties) > 0


def test_scan_that_does_not_fit_spawns_no_flying_patties():
    reader = StubReader()
    scene = _make_scene(reader)
    _press_start(scene)
    reader.queue_scan("SUN")  # Patrick has no use for Sandy's sun (fit == 0)
    scene.update(0.0)
    assert scene._flying_patties._patties == []


def test_partial_fit_scan_spawns_flying_patties():
    # ROCKS_WITH_MUD isn't one of SpongeBob's placements, but it's a
    # partial fit (0.5) for him, so it still earns patties and should
    # still fly - not just statues that perfectly complete a placement.
    reader = StubReader()
    scene = _make_scene(reader, habitat=habitats.SPONGEBOB)
    _press_start(scene)  # start phase 1
    reader.queue_scan("ROCKS_WITH_MUD")
    scene.update(0.0)
    assert len(scene._flying_patties._patties) > 0


def test_character_frame_index_matches_round_state():
    reader = StubReader()
    scene = _make_scene(reader, habitat=habitats.PATRICK)
    assert scene._character_frame_index() == 0  # default/starting pose, habitat just loaded

    _press_start(scene)  # start phase 1
    assert scene._character_frame_index() == 0  # still the default pose during phase 1

    scene.update(999.0)  # timer runs out with nothing scanned -> phase 2
    assert scene._round.phase == 2
    assert scene._character_frame_index() == 1  # struggling/fixing


def test_character_frame_index_is_celebrating_when_perfect():
    reader = StubReader()
    scene = _make_scene(reader, habitat=habitats.PATRICK)
    _press_start(scene)
    for statue in ("SEA_URCHIN", "FISH", "ROCK"):
        reader.queue_scan(statue)
    scene.update(0.0)
    assert scene._round.is_perfect
    assert scene._character_frame_index() == 2


def test_three_character_frames_loaded_for_every_habitat():
    for habitat in habitats.ALL_HABITATS:
        reader = StubReader()
        scene = _make_scene(reader, habitat=habitat)
        assert scene._characters is not None
        assert len(scene._characters) == 3


def _debug_key(key):
    return pygame.event.Event(pygame.KEYDOWN, key=key)


def test_debug_key_1_shows_frame_0_and_awards_one_statues_worth_of_patties():
    reader = StubReader()
    scene = _make_scene(reader, habitat=habitats.PATRICK)
    _press_start(scene)  # start phase 1
    scene.handle_event(_debug_key(pygame.K_1))
    assert scene._character_frame_index() == 0
    assert scene._round.score == PHASE_1.statue_patties


def test_debug_key_3_shows_frame_2_and_awards_three_statues_worth():
    reader = StubReader()
    scene = _make_scene(reader, habitat=habitats.PATRICK)
    _press_start(scene)
    scene.handle_event(_debug_key(pygame.K_3))
    assert scene._character_frame_index() == 2
    assert scene._round.score == PHASE_1.statue_patties * 3


def test_debug_key_moving_back_deducts_points_and_changes_frame():
    reader = StubReader()
    scene = _make_scene(reader, habitat=habitats.PATRICK)
    _press_start(scene)
    scene.handle_event(_debug_key(pygame.K_3))
    full_score = scene._round.score
    scene.handle_event(_debug_key(pygame.K_1))
    assert scene._character_frame_index() == 0
    assert scene._round.score == PHASE_1.statue_patties
    assert scene._round.score < full_score


def test_debug_keys_do_not_touch_real_round_state():
    reader = StubReader()
    scene = _make_scene(reader, habitat=habitats.PATRICK)
    _press_start(scene)
    scene.handle_event(_debug_key(pygame.K_3))
    # Debug keys never place real pieces, so a real round can still be
    # played/finished normally with the physical pieces afterward.
    assert scene._round.pieces == ()
    assert scene._round.stage == Stage.PHASE_1


def test_results_stage_enter_calls_go_to_quiz_with_final_score():
    quiz_calls = []
    reader = StubReader()
    scene = _make_scene(reader, go_to_quiz=lambda score: quiz_calls.append(score))
    _press_start(scene)  # start phase 1
    for statue in ("SEA_URCHIN", "FISH", "ROCK"):
        reader.queue_scan(statue)
    scene.update(0.0)  # perfect combination -> Stage.RESULTS
    assert scene._round.stage == Stage.RESULTS
    _press_start(scene)  # advance from results
    assert quiz_calls == [scene._round.score]


def test_reset_button_goes_straight_to_menu_not_through_the_quiz():
    menu_calls = []
    quiz_calls = []
    reader = StubReader()
    scene = HabitatScene(
        habitat=habitats.PATRICK,
        go_to_menu=lambda: menu_calls.append(True),
        go_to_quiz=lambda score: quiz_calls.append(score),
        rfid_reader=reader,
    )
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert menu_calls == [True]
    assert quiz_calls == []


if __name__ == "__main__":
    test_scene_pushes_zero_on_entry()
    test_prev_and_next_events_do_not_advance_the_round()
    test_enter_event_advances_the_round()
    test_enter_event_is_ignored_during_the_reading_pause()
    test_phase_2_countdown_is_frozen_during_the_grace_period()
    test_phase_2_hint_auto_advances_through_every_wrong_statue()
    test_phase_2_hint_nav_buttons_jump_immediately()
    test_phase_2_hint_index_resets_once_the_hint_list_shrinks_below_it()
    test_score_is_pushed_again_only_when_it_changes()
    test_lcd_score_updates_immediately_when_a_statue_is_placed_not_just_when_banked()
    test_scan_that_fits_spawns_flying_patties()
    test_scan_that_does_not_fit_spawns_no_flying_patties()
    test_partial_fit_scan_spawns_flying_patties()
    test_character_frame_index_matches_round_state()
    test_character_frame_index_is_celebrating_when_perfect()
    test_three_character_frames_loaded_for_every_habitat()
    test_debug_key_1_shows_frame_0_and_awards_one_statues_worth_of_patties()
    test_debug_key_3_shows_frame_2_and_awards_three_statues_worth()
    test_debug_key_moving_back_deducts_points_and_changes_frame()
    test_debug_keys_do_not_touch_real_round_state()
    test_results_stage_enter_calls_go_to_quiz_with_final_score()
    test_reset_button_goes_straight_to_menu_not_through_the_quiz()
    print("OK")
