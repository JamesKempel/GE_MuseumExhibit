"""A small celebration burst for a correct quiz answer - bright pixel-square
particles that launch outward from a few points and fall under gravity.
Positions are a pure function of time since the burst started, the same
style as flying_patties.py, so there's nothing to mutate frame to frame."""

import math
import random
from dataclasses import dataclass

import pygame

PARTICLE_COLORS = [
    (255, 107, 107),  # coral
    (77, 171, 235),  # sky blue
    (255, 212, 59),  # sunflower
    (105, 219, 124),  # leaf green
    (200, 130, 255),  # grape
]
PARTICLES_PER_ORIGIN = 18
SPEED_RANGE = (220, 420)  # pixels/second
UPWARD_BIAS = 150  # extra upward launch speed, so bursts arc instead of just scattering
GRAVITY = 520  # pixels/second^2
PARTICLE_SIZE = 6
LIFETIME_SECONDS = 1.4  # a touch under the feedback window, so particles are gone before the next question


@dataclass(frozen=True)
class Particle:
    origin: tuple[int, int]
    vx: float
    vy: float
    color: tuple[int, int, int]

    def position(self, t: float) -> tuple[float, float]:
        x = self.origin[0] + self.vx * t
        y = self.origin[1] + self.vy * t + 0.5 * GRAVITY * t * t
        return (x, y)


def make_particles(
    origins: list[tuple[int, int]], rng: random.Random | None = None
) -> list[Particle]:
    rng = rng or random.Random()
    particles = []
    for origin in origins:
        for _ in range(PARTICLES_PER_ORIGIN):
            angle = rng.uniform(0, 2 * math.pi)
            speed = rng.uniform(*SPEED_RANGE)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed - UPWARD_BIAS
            particles.append(Particle(origin, vx, vy, rng.choice(PARTICLE_COLORS)))
    return particles


def draw_particles(surface: pygame.Surface, particles: list[Particle], t: float) -> None:
    if t > LIFETIME_SECONDS:
        return
    fade = max(0.0, 1 - t / LIFETIME_SECONDS)
    size = max(2, round(PARTICLE_SIZE * fade))
    for particle in particles:
        x, y = particle.position(t)
        if y > surface.get_height():
            continue  # already landed past the bottom edge - skip instead of drawing off-screen
        rect = pygame.Rect(0, 0, size, size)
        rect.center = (round(x), round(y))
        pygame.draw.rect(surface, particle.color, rect)
