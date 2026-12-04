"""Sound effects and background music. The sound effects in
sprites.AUDIO_DIR are placeholder tones (see
scripts/generate_placeholder_audio.py), not real sound design - replace them
whenever real audio is ready; nothing else in the game needs to change, since
everything here just loads whatever file is at each of these paths. The
background music is a real track (background_music.mp3), played on the start
page and during the quiz question.

The exhibit kiosk may have no audio device attached, and tests run under
SDL_VIDEODRIVER=dummy with no real sound hardware either, so every function
here is a no-op instead of raising if pygame.mixer never initialized."""

import pygame

import sprites

AUDIO_DIR = sprites.ASSETS_DIR / "audio"

SCAN_CORRECT = str(AUDIO_DIR / "scan_correct.wav")
SCAN_WRONG = str(AUDIO_DIR / "scan_wrong.wav")
PHASE_COMPLETE = str(AUDIO_DIR / "phase_complete.wav")
QUIZ_CORRECT = str(AUDIO_DIR / "quiz_correct.wav")
QUIZ_WRONG = str(AUDIO_DIR / "quiz_wrong.wav")
FIREWORK = str(AUDIO_DIR / "firework.wav")
MENU_MOVE = str(AUDIO_DIR / "menu_move.wav")
MENU_SELECT = str(AUDIO_DIR / "menu_select.wav")
BACKGROUND_MUSIC = str(AUDIO_DIR / "background_music.mp3")

SFX_VOLUME = 0.6
MUSIC_VOLUME = 0.4

_enabled = False
_sounds: dict[str, pygame.mixer.Sound] = {}
_current_music: str | None = None


def init() -> None:
    """Call once at startup, before play()/play_music(). Safe to call even
    with no audio device - leaves audio silently disabled instead of
    crashing the game."""
    global _enabled
    try:
        pygame.mixer.init()
        _enabled = True
    except pygame.error:
        _enabled = False


def _load(path: str) -> pygame.mixer.Sound | None:
    if path not in _sounds:
        try:
            _sounds[path] = pygame.mixer.Sound(path)
        except (FileNotFoundError, pygame.error):
            return None
    return _sounds[path]


def play(path: str) -> None:
    """Plays a short sound effect (one of the constants above). Overlapping
    calls each get their own channel - pygame.mixer.Sound.play() doesn't cut
    off whatever's already playing."""
    if not _enabled:
        return
    sound = _load(path)
    if sound is not None:
        sound.set_volume(SFX_VOLUME)
        sound.play()


def play_music(path: str = BACKGROUND_MUSIC, loops: int = -1) -> None:
    """Starts looping background music. loops=-1 repeats forever, matching
    pygame.mixer.music's own convention. If this same track is already
    playing it's left alone, so music carries across scenes (quiz ->
    leaderboard -> start page) without restarting at each one."""
    global _current_music
    if not _enabled:
        return
    if _current_music == path and pygame.mixer.music.get_busy():
        return
    try:
        _current_music = path
        pygame.mixer.music.load(path)
        pygame.mixer.music.set_volume(MUSIC_VOLUME)
        pygame.mixer.music.play(loops=loops)
    except (FileNotFoundError, pygame.error):
        pass


def stop_music() -> None:
    global _current_music
    _current_music = None
    if _enabled:
        pygame.mixer.music.stop()

