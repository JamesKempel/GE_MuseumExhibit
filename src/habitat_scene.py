from typing import Callable

import pygame

import audio
from constants import BUTTON_ENTER_EVENT, BUTTON_NEXT_EVENT, BUTTON_PREV_EVENT, WINDOW_SIZE
from flying_patties import FlyingPatties
from habitat_overlays import draw_highlight, draw_hint_panel, draw_hud, draw_intro, draw_results
from habitat_round import HabitatRound, Piece, ScanOutcome, ScoreEntry, Stage, rules_for, statue_patties
from habitats import Habitat
from images import load_fitted_image, load_scaled_image
from krabby_patty import PATTY_SIZE, STACK_LEFT, STACK_TOP, make_patty_surface
from reset_button import ResetButton
from rfid import RFIDReader
from statues import STATUES
from ui_style import Fonts

# Intro and results cards wait for one of these (or the wired habitat button).
START_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)

# Intro/results cards ignore Enter/the button for this long after they first
# appear, so a card can't be button-mashed past before anyone's read it.
MIN_READ_SECONDS = 3.0

# Phase 2's hint panel appears live, mid-gameplay, not on the intro card - so
# the countdown is frozen for this long right as phase 2 starts, giving time
# to actually read what's wrong before the clock starts draining patties.
PHASE_2_GRACE_SECONDS = 2.0

# Only one phase 2 hint is shown on screen at a time (instead of stacking
# every wrong statue's hint together) - this is how long each one shows
# before auto-advancing to the next. The prev/next buttons (unused anywhere
# else in this scene) jump between hints immediately.
HINT_CYCLE_SECONDS = 5.0
HINT_PREV_KEYS = (pygame.K_LEFT, pygame.K_UP)
HINT_NEXT_KEYS = (pygame.K_RIGHT, pygame.K_DOWN)

# Earned patties fly to the top-left patty stack (the first slot's center).
PATTY_TARGET_POSITION = (STACK_LEFT + PATTY_SIZE[0] // 2, STACK_TOP + PATTY_SIZE[1] // 2)

# Bigger than images.SCALE's default (2x) so scanned statues read more
# clearly on the kiosk screen from a distance - checked against every
# habitat's slot layout (a perfect-habitat render, all placements at once)
# for new overlaps/off-screen edges before picking this value; much past it
# starts clipping screen edges in a couple of habitats.
STATUE_SCALE = 2.5

# ---------------------------------------------------------------------------
# DEV-ONLY: lets 1/2/3 preview a character's 3 frames and award/deduct patties
# as if a statue had really been scanned, for testing without the physical
# RFID pieces. To go back to RFID-only input, set this to False (or delete
# this block, DEBUG_SCORE_LABEL, and the 3 call sites tagged "debug testing"
# below: in __init__, handle_event, and _draw_character).
DEBUG_KEYBOARD_TESTING = True
DEBUG_LEVEL_KEYS = {pygame.K_1: 1, pygame.K_2: 2, pygame.K_3: 3}
DEBUG_SCORE_LABEL = "Debug test statue"


class HabitatScene:
    """A timed round in one character's habitat (see habitat_round.py for
    the rules). Shows an intro card with what the character likes before
    each phase (Enter / the wired button starts it), places scanned statues,
    counts down with the Krabby Patty stack, highlights the wrong ones with
    hints in phase 2, and ends on a results card. Esc / the menu button quits
    the round at any point."""

    def __init__(
        self,
        habitat: Habitat,
        go_to_menu: Callable[[], None],
        go_to_quiz: Callable[[int], None],
        rfid_reader: RFIDReader,
    ) -> None:
        self._habitat = habitat
        self._go_to_menu = go_to_menu
        self._go_to_quiz = go_to_quiz
        self._rfid_reader = rfid_reader
        self._rfid_reader.drain()  # ignore scans from before this scene was entered
        self._round = HabitatRound(habitat)
        self._elapsed = 0.0
        self._stage = self._round.stage
        self._stage_entered_at = 0.0
        self._hint_index = 0
        self._hint_shown_at = 0.0

        self._fonts = Fonts.create()
        self._patty = make_patty_surface()
        self._background = load_fitted_image(habitat.background_path, WINDOW_SIZE)
        self._characters = (
            tuple(load_scaled_image(path) for path in habitat.character_paths)
            if habitat.character_paths
            else None
        )
        # Every statue can be scanned in any habitat, so load them all.
        self._statue_images = {
            statue: tuple(load_scaled_image(path, scale=STATUE_SCALE) for path in info.sprite_paths)
            for statue, info in STATUES.items()
        }
        self._reset_button = ResetButton(go_to_menu)
        self._last_sent_score = 0
        self._rfid_reader.send_score(self._last_sent_score)
        self._flying_patties = FlyingPatties()
        self._debug_level = 0  # debug testing
        self._debug_frame_override: int | None = None  # debug testing

    # ---------- Input ----------

    def handle_event(self, event: pygame.event.Event) -> None:
        self._reset_button.handle_event(event)
        if (  # debug testing
            DEBUG_KEYBOARD_TESTING
            and event.type == pygame.KEYDOWN
            and event.key in DEBUG_LEVEL_KEYS
        ):
            self._debug_set_level(DEBUG_LEVEL_KEYS[event.key])
            return
        if self._round.stage == Stage.PHASE_2 and self._handle_hint_nav(event):
            return
        pressed = event.type == BUTTON_ENTER_EVENT or (
            event.type == pygame.KEYDOWN and event.key in START_KEYS
        )
        if pressed:
            self._advance()

    def _handle_hint_nav(self, event: pygame.event.Event) -> bool:
        """prev/next (button or arrow keys) jump between phase 2 hints
        immediately, instead of waiting for the auto-advance. Returns True if
        the event was a hint-nav press, whether or not there was anywhere to
        move (so it doesn't fall through to anything else)."""
        is_prev = event.type == BUTTON_PREV_EVENT or (
            event.type == pygame.KEYDOWN and event.key in HINT_PREV_KEYS
        )
        is_next = event.type == BUTTON_NEXT_EVENT or (
            event.type == pygame.KEYDOWN and event.key in HINT_NEXT_KEYS
        )
        if not (is_prev or is_next):
            return False
        hints = self._round.hints()
        if len(hints) > 1:
            self._hint_index = (self._hint_index + (-1 if is_prev else 1)) % len(hints)
            self._hint_shown_at = self._elapsed
        return True

    def _debug_set_level(self, level: int) -> None:
        """1/2/3 => preview character frame (level - 1) and make the score
        go up or down by one statue's worth of patties per level crossed,
        as if that many statues had really been scanned right."""
        delta = level - self._debug_level
        if delta > 0:
            patties = rules_for(self._round.phase).statue_patties
            self._round.ledger = self._round.ledger + tuple(
                ScoreEntry(self._round.phase, DEBUG_SCORE_LABEL, patties) for _ in range(delta)
            )
        elif delta < 0:
            debug_indices = [i for i, e in enumerate(self._round.ledger) if e.label == DEBUG_SCORE_LABEL]
            drop = set(debug_indices[len(debug_indices) + delta :])
            self._round.ledger = tuple(e for i, e in enumerate(self._round.ledger) if i not in drop)
        self._debug_level = level
        self._debug_frame_override = level - 1
        self._push_score_if_changed()

    def _advance(self) -> None:
        if self._round.stage in (Stage.INTRO_1, Stage.INTRO_2, Stage.RESULTS) and self.read_seconds_left > 0:
            return  # still the minimum reading pause - ignore Enter/the button
        if self._round.stage in (Stage.INTRO_1, Stage.INTRO_2):
            self._round.start_phase()
        elif self._round.stage == Stage.RESULTS:
            self._go_to_quiz(self._round.score)

    @property
    def read_seconds_left(self) -> float:
        """Seconds left in the minimum reading pause for the current intro
        or results card; 0 once it's safe to accept Enter/the button."""
        return max(0.0, MIN_READ_SECONDS - (self._elapsed - self._stage_entered_at))

    @property
    def _in_phase_2_grace(self) -> bool:
        """True for a moment right as phase 2 starts, while the countdown is
        frozen so the just-appeared hint panel can actually be read."""
        return (
            self._round.stage == Stage.PHASE_2
            and self._elapsed - self._stage_entered_at < PHASE_2_GRACE_SECONDS
        )

    def _sync_stage(self) -> None:
        if self._round.stage != self._stage:
            self._stage = self._round.stage
            self._stage_entered_at = self._elapsed
            if self._stage == Stage.PHASE_2:
                self._hint_index = 0
                self._hint_shown_at = self._elapsed
            elif self._stage == Stage.RESULTS:
                audio.play(audio.PHASE_COMPLETE)

    def _advance_hint_cycle(self) -> None:
        """Auto-advances the focused phase 2 hint every HINT_CYCLE_SECONDS,
        and keeps the index in range as hints are fixed and the list shrinks."""
        if self._round.stage != Stage.PHASE_2:
            return
        hints = self._round.hints()
        if not hints:
            return
        if self._hint_index >= len(hints):
            self._hint_index = 0
            self._hint_shown_at = self._elapsed
        elif len(hints) > 1 and self._elapsed - self._hint_shown_at >= HINT_CYCLE_SECONDS:
            self._hint_index = (self._hint_index + 1) % len(hints)
            self._hint_shown_at = self._elapsed

    # ---------- Update ----------

    def update(self, dt: float) -> None:
        # Anchored to elapsed *before* dt is added: a start_phase() from the
        # last handle_event happened before this frame's time passed at all.
        self._sync_stage()
        self._elapsed += dt
        for statue in self._rfid_reader.poll_events():
            self._handle_scan(statue)
        if not self._in_phase_2_grace:
            self._round.tick(dt)
        self._sync_stage()  # catch a scan()/tick() that just ended a phase, just now
        self._advance_hint_cycle()
        self._flying_patties.update(self._elapsed)
        self._push_score_if_changed()

    def _push_score_if_changed(self) -> None:
        # live_score (not round.score) so the LCD updates as soon as a
        # statue is placed, instead of waiting for the phase to bank.
        live_score = self._round.live_score
        if live_score != self._last_sent_score:
            self._last_sent_score = live_score
            self._rfid_reader.send_score(self._last_sent_score)

    def _handle_scan(self, statue: str) -> None:
        # Scans only count while a phase is running; on the intro and
        # results cards they're ignored until someone presses start.
        result = self._round.scan(statue)
        if result.outcome == ScanOutcome.REPLACED:
            print(f"Round: swapped {result.replaced.statue} for {statue}")
            self._spawn_flying_patties(result.piece)
        elif result.outcome == ScanOutcome.PLACED:
            print(f"Round: placed {statue}, fit {result.piece.fit:.0%}")
            self._spawn_flying_patties(result.piece)
        if result.outcome in (ScanOutcome.PLACED, ScanOutcome.REPLACED):
            audio.play(audio.SCAN_CORRECT if result.piece.is_correct else audio.SCAN_WRONG)
            self._push_score_if_changed()  # rerender the LCD right as the statue lands

    def _spawn_flying_patties(self, piece: Piece) -> None:
        if piece.fit <= 0:
            return
        count = statue_patties(piece)
        if count <= 0:
            return
        # A perfect statue fills its placement's own slots; a partial-fit
        # statue (earns patties but isn't a placement) is drawn at its open
        # slot instead - same rule _piece_sprites uses to draw it.
        placement = self._habitat.placement_for(piece.statue)
        if placement is not None:
            start = placement.slots[0]
        else:
            slot = next(i for i, p in enumerate(self._round.pieces) if p.statue == piece.statue)
            start = self._habitat.open_slots[slot]
        self._flying_patties.spawn(start, PATTY_TARGET_POSITION, count, self._elapsed)

    # ---------- Draw ----------

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self._background, (0, 0))
        wrong_rects = self._draw_pieces(surface)
        self._draw_character(surface)

        stage = self._round.stage
        if stage == Stage.PHASE_2:
            hints = self._round.hints()
            if hints:
                index = min(self._hint_index, len(hints) - 1)
                number = index + 1
                hint = hints[index]
                if hint.slot in wrong_rects:
                    draw_highlight(surface, self._fonts, wrong_rects[hint.slot], number, self._elapsed)
                draw_hint_panel(surface, self._fonts, hint, number, len(hints))
        if self._round.is_playing:
            draw_hud(surface, self._fonts, self._round, self._patty, self._elapsed)
        elif stage in (Stage.INTRO_1, Stage.INTRO_2):
            draw_intro(surface, self._fonts, self._round, self.read_seconds_left, self._elapsed)
        elif stage == Stage.RESULTS:
            draw_results(surface, self._fonts, self._round, self.read_seconds_left, self._elapsed)

        self._reset_button.draw(surface)
        self._flying_patties.draw(surface, self._patty, self._elapsed)

    def _draw_pieces(self, surface: pygame.Surface) -> dict[int, pygame.Rect]:
        """Draw every placed statue back-to-front; returns the on-screen
        rect of each wrong statue, keyed by its combination slot."""
        sprites: list[tuple[tuple[int, int], pygame.Surface, int | None]] = []
        for slot, piece in enumerate(self._round.pieces):
            sprites.extend(self._piece_sprites(slot, piece))

        wrong_rects: dict[int, pygame.Rect] = {}
        for position, image, wrong_slot in sorted(sprites, key=lambda s: s[0][1]):
            rect = image.get_rect(midbottom=position)
            surface.blit(image, rect)
            if wrong_slot is not None:
                wrong_rects[wrong_slot] = rect
        return wrong_rects

    def _piece_sprites(self, slot: int, piece: Piece):
        images = self._statue_images[piece.statue]
        placement = self._habitat.placement_for(piece.statue)
        if placement is not None:
            # A correct statue fills all of its slots at once.
            return [
                (position, images[i % len(images)], None)
                for i, position in enumerate(placement.slots)
            ]
        return [(self._habitat.open_slots[slot], images[0], slot)]

    def _draw_character(self, surface: pygame.Surface) -> None:
        if self._characters is None:
            return
        character = self._characters[self._character_frame_index()]
        surface.blit(character, character.get_rect(midbottom=self._habitat.character_position))

    def _character_frame_index(self) -> int:
        """0 = default/starting pose (shown from the moment the habitat
        loads), 1 = struggling/fixing, 2 = celebrating."""
        if self._debug_frame_override is not None:  # debug testing
            return self._debug_frame_override
        if self._round.is_perfect:
            return 2
        if self._round.phase == 2:
            return 1
        return 0
