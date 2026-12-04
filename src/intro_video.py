"""Plays the intro video (sprites/files/video/intro.mp4). pygame can't decode
video itself, so frames are decoded with PyAV on demand and handed to the
caller as ready-to-blit surfaces; the soundtrack is decoded once up front into
a pygame Sound. The caller owns the clock - IntroVideo just reports whichever
frame belongs at a given time, skipping frames if the machine falls behind so
the picture never drifts away from the audio."""

from collections.abc import Iterator

import av
import pygame

BYTES_PER_SAMPLE = 2  # signed 16-bit, what pygame.mixer is initialized with
RGB_BYTES_PER_PIXEL = 3

# Decoded soundtracks, by path - the intro replays every time a visitor
# reaches the menu, and decoding takes a moment.
_audio_cache: dict[str, pygame.mixer.Sound | None] = {}


class IntroVideo:
    def __init__(self, path: str, size: tuple[int, int]) -> None:
        self._size = size
        self._container = av.open(path)
        self._frames = self._decode()
        self._pending: tuple[float, pygame.Surface] | None = None
        self._current: pygame.Surface | None = None
        self.finished = False

    @property
    def frame(self) -> pygame.Surface | None:
        """The latest frame at or before the time last passed to advance_to
        (None until the first frame is due)."""
        return self._current

    def advance_to(self, seconds: float) -> None:
        """Decodes forward until the next frame would be in the future."""
        while not self.finished:
            if self._pending is None:
                try:
                    self._pending = next(self._frames)
                except StopIteration:
                    self.finished = True
                    return
            if self._pending[0] > seconds:
                return
            self._current = self._pending[1]
            self._pending = None

    def close(self) -> None:
        self._container.close()

    def _decode(self) -> Iterator[tuple[float, pygame.Surface]]:
        width, height = self._size
        row_bytes = width * RGB_BYTES_PER_PIXEL
        for frame in self._container.decode(video=0):
            rgb = frame.reformat(width=width, height=height, format="rgb24")
            plane = rgb.planes[0]
            data = bytes(plane)
            if plane.line_size != row_bytes:  # rows are padded - strip it
                data = b"".join(
                    data[y * plane.line_size : y * plane.line_size + row_bytes] for y in range(height)
                )
            yield frame.time or 0.0, pygame.image.frombuffer(data, self._size, "RGB").convert()


def load_soundtrack(path: str) -> pygame.mixer.Sound | None:
    """The video's audio as a Sound matching the mixer's format, or None if
    there's no audio device or the video has no audio track."""
    if path in _audio_cache:
        return _audio_cache[path]
    sound = None
    mixer_format = pygame.mixer.get_init()
    if mixer_format:
        frequency, _, channels = mixer_format
        sound = _decode_audio(path, frequency, channels)
    _audio_cache[path] = sound
    return sound


def _decode_audio(path: str, frequency: int, channels: int) -> pygame.mixer.Sound | None:
    layout = "stereo" if channels == 2 else "mono"
    resampler = av.AudioResampler(format="s16", layout=layout, rate=frequency)
    chunks: list[bytes] = []

    def collect(frames) -> None:
        for out in frames:
            used = out.samples * channels * BYTES_PER_SAMPLE
            chunks.append(bytes(out.planes[0])[:used])

    with av.open(path) as container:
        if not container.streams.audio:
            return None
        for frame in container.decode(audio=0):
            collect(resampler.resample(frame))
        collect(resampler.resample(None))
    return pygame.mixer.Sound(buffer=b"".join(chunks))
