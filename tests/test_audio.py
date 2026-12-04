import pygame

pygame.init()
pygame.display.set_mode((1, 1))

import audio


def test_play_before_init_does_not_raise():
    # audio._enabled defaults to False until init() is called - every
    # function must be a safe no-op in that state (e.g. a test or scene
    # that never calls init()).
    audio.play(audio.SCAN_CORRECT)
    audio.play_music()
    audio.stop_music()


def test_init_then_play_every_sound_does_not_raise():
    audio.init()
    for path in (
        audio.SCAN_CORRECT,
        audio.SCAN_WRONG,
        audio.PHASE_COMPLETE,
        audio.QUIZ_CORRECT,
        audio.QUIZ_WRONG,
        audio.MENU_MOVE,
        audio.MENU_SELECT,
    ):
        audio.play(path)


def test_init_then_play_and_stop_music_does_not_raise():
    audio.init()
    audio.play_music()
    audio.stop_music()


def test_play_missing_file_does_not_raise():
    audio.init()
    audio.play("not_a_real_file.wav")


if __name__ == "__main__":
    test_play_before_init_does_not_raise()
    test_init_then_play_every_sound_does_not_raise()
    test_init_then_play_and_stop_music_does_not_raise()
    test_play_missing_file_does_not_raise()
    print("OK")


def test_play_music_again_does_not_restart_a_track_already_playing():
    audio.init()
    audio.play_music()
    pygame.mixer.music.set_pos(3.0)
    position_before = pygame.mixer.music.get_pos()
    audio.play_music()
    assert pygame.mixer.music.get_pos() >= position_before
    audio.stop_music()
