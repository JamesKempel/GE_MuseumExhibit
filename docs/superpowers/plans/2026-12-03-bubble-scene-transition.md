# Bubble Scene Transition Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Play a short bubble "wipe" over every scene change in the game, so the cut between scenes is hidden behind rising, popping bubbles instead of happening instantly.

**Architecture:** `game.py` currently reassigns its `scene` variable directly inside each `go_to_*` closure (an instant cut). A new `scene_transition.py` module adds a `SceneTransition` object that snapshots the outgoing frame, builds the incoming scene immediately, and for 0.9s draws a bubble/wash overlay that goes from transparent to fully opaque (hiding the swap) and back to transparent (revealing the new scene). `game.py` gets one `switch_scene()` helper that every `go_to_*` calls instead of assigning `scene` directly, plus a small change to the main loop to drive the transition and swallow input while it plays.

**Tech Stack:** Python, pygame. No new dependencies.

**Spec:** No separate spec file — approved inline in conversation. Summarized in full below so this plan is self-contained.

## Design Summary (the approved spec)

- **Trigger:** every scene change in the game, i.e. every `go_to_*` closure in `src/game.py` (menu entry, habitat entry, quiz, leaderboard, and back to the welcome/menu flow).
- **Look:** the outgoing scene's last rendered frame is frozen and shown underneath a translucent teal wash (reusing `ui_style.BUBBLE_FILL_COLOR`'s color) and a scattering of the sprites in `src/sprites/bubbles/` (the 6 plain bubble sizes, 6px–32px) rising from the bottom of the screen. The wash ramps from transparent to **fully opaque** at the exact midpoint of the transition — that's what hides the actual scene swap, not the bubbles themselves, which are the decorative accent. After the midpoint the new scene is drawn underneath and the same wash/bubbles fade back out, with bubbles that reach near the top playing the 3-frame pop animation (`bubble_pop_16px_frame1/2/3.png`) before disappearing.
- **Timing:** 0.9 seconds total — 0.45s covering, 0.45s revealing.
- **Input:** swallowed entirely while a transition plays (not skippable) — a stray physical button press during the transition is simply dropped, never forwarded to either scene.
- **Scene construction:** the new scene is constructed immediately when the transition starts (not deferred to the midpoint) and receives `update(dt)` calls for the whole 0.9s, so it's already "warmed up" — not frozen — the instant it becomes visible.
- **Known simplification (accepted, not a bug):** the very first `go_to_menu()` call at startup also goes through a transition, snapshotting whatever the freshly-created, not-yet-drawn screen happens to contain. This is harmless (it's just a brief cosmetic flourish on boot) and keeping it avoids a special-cased first-launch code path.

## Global Constraints

- Target is a 960×540 logical window (`constants.WINDOW_SIZE`) at 60 FPS (`constants.FPS`) on kiosk hardware — the transition's per-frame drawing must stay cheap (reuse cached surfaces, don't reload images every frame).
- Total duration is fixed at 0.9s (0.45s + 0.45s); not configurable per call, not skippable.
- The wash must reach alpha 255 (fully opaque) at exactly the halfway point — this is the mechanism that guarantees the scene swap is never visible, so it is not a tunable "looks about right" value.
- New bubble sprites load through `images.load_scaled_image` at its existing default 2x scale, matching how every other pixel-art sprite in this game is displayed.
- Follow the existing house style for animation modules (`fireworks.py`, `flying_patties.py`): particle/bubble position is a pure function of elapsed time, recomputed each frame from an immutable dataclass — nothing is mutated frame-to-frame.
- Image sprite paths are centralized in `sprites/__init__.py` as `{"path": str(...)}` dicts, same convention as every existing asset — don't construct bubble paths ad hoc elsewhere.

## Review Focus

- **Exact-midpoint boundary.** `elapsed == HALF_DURATION` must already draw the new scene, not the old snapshot — the spec requires the swap to be hidden by the time the wash is fully opaque, never a frame after. Covered in Task 1 by a test that updates to exactly `HALF_DURATION` and asserts the new scene was drawn.
- **A single large `dt`.** A stalled frame (e.g. after an asset load) could hand `update()` a `dt` that jumps `elapsed` from 0 straight past `DURATION_SECONDS` in one call. The transition must still end up `is_done` with the new scene drawn at least once, not get stuck mid-cover or skip drawing the new scene entirely. Covered in Task 1 with a single `update(5.0)` call.
- **Bubbles must never start past the pop line.** Every generated bubble's `cross_time()` (when it reaches `POP_LINE_Y`) must be strictly positive, or a bubble would render mid-pop on the very first frame, before any time has passed. Covered in Task 1 by sampling `_make_bubbles(...)`.
- **Wash must fully clear by the end.** `_wash_alpha` must return exactly 0 at both `t=0` and `t=DURATION_SECONDS` — a non-zero residual tint at the end would visibly discolor the freshly revealed scene. Covered in Task 1 with boundary-value tests.
- **Physical button input during the transition must never reach either scene.** This is enforced entirely inside `game.py`'s main loop (`elif transition is None: scene.handle_event(event)`), which — like the rest of `main()` — isn't unit-tested in this project today (`test_game_flow.py` only checks `callable(game.main)`). Covered in Task 2 as a manual verification step: mash the physical/keyboard buttons while a transition is playing and confirm nothing is skipped or double-applied in the next scene.

---

### Task 1: The bubble transition module

**Files:**
- Modify: `src/sprites/__init__.py` — register the bubble sprite paths this task consumes.
- Create: `src/scene_transition.py`
- Test: `tests/test_scene_transition.py`

**Interfaces:**
- Consumes: `scenes.Scene` (the existing `Protocol` with `handle_event`, `update(dt: float) -> None`, `draw(surface: pygame.Surface) -> None`), `images.load_scaled_image(path: str) -> pygame.Surface`, `ui_style.BUBBLE_FILL_COLOR: tuple[int, int, int, int]`, `constants.WINDOW_SIZE: tuple[int, int]`.
- Produces (consumed by Task 2):
  - `scene_transition.SceneTransition(old_snapshot: pygame.Surface, new_scene: Scene, rng: random.Random | None = None)`
  - `SceneTransition.is_done -> bool` (property)
  - `SceneTransition.update(dt: float) -> None`
  - `SceneTransition.draw(surface: pygame.Surface) -> None`
  - `SceneTransition.new_scene` (the same `Scene` instance passed in, readable after `is_done` to promote it)
  - `scene_transition.DURATION_SECONDS: float` (0.9)

- [ ] **Step 1: Register the bubble sprite paths**

  In `src/sprites/__init__.py`, following the existing `{"path": str(...)}` convention used for every other asset, add:

  ```python
  BUBBLE_DIR = Path(__file__).parent / "bubbles"

  # Rising-bubble sprites used by scene_transition.py's cover/reveal wipe,
  # played on every scene change.
  BUBBLE_6PX = {"path": str(BUBBLE_DIR / "bubble_6px.png")}
  BUBBLE_8PX = {"path": str(BUBBLE_DIR / "bubble_8px.png")}
  BUBBLE_12PX = {"path": str(BUBBLE_DIR / "bubble_12px.png")}
  BUBBLE_16PX = {"path": str(BUBBLE_DIR / "bubble_16px.png")}
  BUBBLE_24PX = {"path": str(BUBBLE_DIR / "bubble_24px.png")}
  BUBBLE_32PX = {"path": str(BUBBLE_DIR / "bubble_32px.png")}
  BUBBLE_POP_FRAME_1 = {"path": str(BUBBLE_DIR / "bubble_pop_16px_frame1.png")}
  BUBBLE_POP_FRAME_2 = {"path": str(BUBBLE_DIR / "bubble_pop_16px_frame2.png")}
  BUBBLE_POP_FRAME_3 = {"path": str(BUBBLE_DIR / "bubble_pop_16px_frame3.png")}
  ```

  (`BUBBLE_DIR` sits next to the existing `ASSETS_DIR`/`SPRITE_DIR` definitions at the top of the file; `Path` is already imported there.)

- [ ] **Step 2: Write the failing tests**

  Create `tests/test_scene_transition.py`:

  ```python
  import random

  import pygame
  import pytest

  pygame.init()
  pygame.display.set_mode((1, 1))

  from constants import WINDOW_SIZE
  from scene_transition import (
      BUBBLE_COUNT,
      DURATION_SECONDS,
      HALF_DURATION,
      POP_LINE_Y,
      SceneTransition,
      _Bubble,
      _make_bubbles,
      _wash_alpha,
  )


  class _DummyScene:
      def __init__(self):
          self.update_calls: list[float] = []
          self.draw_calls = 0

      def handle_event(self, event):
          pass

      def update(self, dt: float) -> None:
          self.update_calls.append(dt)

      def draw(self, surface: pygame.Surface) -> None:
          self.draw_calls += 1


  def _blank_snapshot() -> pygame.Surface:
      surface = pygame.Surface(WINDOW_SIZE)
      surface.fill((9, 9, 9))
      return surface


  def test_wash_alpha_is_zero_at_start_and_end():
      assert _wash_alpha(0.0) == 0
      assert _wash_alpha(DURATION_SECONDS) == 0


  def test_wash_alpha_is_fully_opaque_at_half_duration():
      assert _wash_alpha(HALF_DURATION) == 255


  def test_bubble_rises_over_time():
      bubble = _Bubble(x=100, image_index=0, start_y=500.0, speed=200.0)
      assert bubble.y(0.0) == 500.0
      assert bubble.y(1.0) == 300.0


  def test_bubble_cross_time_is_when_it_reaches_the_pop_line():
      bubble = _Bubble(x=100, image_index=0, start_y=230.0, speed=200.0)
      assert bubble.cross_time() == pytest.approx((230.0 - POP_LINE_Y) / 200.0)


  def test_make_bubbles_returns_the_configured_count():
      bubbles = _make_bubbles(random.Random(1))
      assert len(bubbles) == BUBBLE_COUNT


  def test_every_bubble_starts_above_the_pop_line_in_time():
      # Every bubble must take positive time to reach POP_LINE_Y, or it
      # would render mid-pop on the very first frame.
      bubbles = _make_bubbles(random.Random(7))
      assert all(bubble.cross_time() > 0 for bubble in bubbles)


  def test_new_scene_is_not_drawn_before_the_midpoint():
      new_scene = _DummyScene()
      transition = SceneTransition(_blank_snapshot(), new_scene, rng=random.Random(1))
      transition.update(HALF_DURATION - 0.1)
      transition.draw(pygame.Surface(WINDOW_SIZE))
      assert new_scene.draw_calls == 0


  def test_new_scene_is_drawn_at_exactly_the_midpoint():
      new_scene = _DummyScene()
      transition = SceneTransition(_blank_snapshot(), new_scene, rng=random.Random(1))
      transition.update(HALF_DURATION)
      transition.draw(pygame.Surface(WINDOW_SIZE))
      assert new_scene.draw_calls == 1


  def test_new_scene_keeps_being_drawn_every_frame_after_the_midpoint():
      new_scene = _DummyScene()
      transition = SceneTransition(_blank_snapshot(), new_scene, rng=random.Random(1))
      transition.update(HALF_DURATION + 0.1)
      transition.draw(pygame.Surface(WINDOW_SIZE))
      transition.update(0.1)
      transition.draw(pygame.Surface(WINDOW_SIZE))
      assert new_scene.draw_calls == 2


  def test_update_advances_the_new_scene_each_call():
      new_scene = _DummyScene()
      transition = SceneTransition(_blank_snapshot(), new_scene, rng=random.Random(1))
      transition.update(0.1)
      transition.update(0.2)
      assert new_scene.update_calls == [0.1, 0.2]


  def test_is_done_false_before_duration_true_after():
      transition = SceneTransition(_blank_snapshot(), _DummyScene(), rng=random.Random(1))
      transition.update(DURATION_SECONDS - 0.01)
      assert transition.is_done is False
      transition.update(0.02)
      assert transition.is_done is True


  def test_a_single_large_dt_still_finishes_cleanly():
      new_scene = _DummyScene()
      transition = SceneTransition(_blank_snapshot(), new_scene, rng=random.Random(1))
      transition.update(5.0)  # far past DURATION_SECONDS in one jump
      transition.draw(pygame.Surface(WINDOW_SIZE))
      assert transition.is_done is True
      assert new_scene.draw_calls == 1


  if __name__ == "__main__":
      test_wash_alpha_is_zero_at_start_and_end()
      test_wash_alpha_is_fully_opaque_at_half_duration()
      test_bubble_rises_over_time()
      test_bubble_cross_time_is_when_it_reaches_the_pop_line()
      test_make_bubbles_returns_the_configured_count()
      test_every_bubble_starts_above_the_pop_line_in_time()
      test_new_scene_is_not_drawn_before_the_midpoint()
      test_new_scene_is_drawn_at_exactly_the_midpoint()
      test_new_scene_keeps_being_drawn_every_frame_after_the_midpoint()
      test_update_advances_the_new_scene_each_call()
      test_is_done_false_before_duration_true_after()
      test_a_single_large_dt_still_finishes_cleanly()
      print("OK")
  ```

- [ ] **Step 3: Run the tests to verify they fail**

  Run: `uv run pytest tests/test_scene_transition.py -v`
  Expected: collection error / `ModuleNotFoundError: No module named 'scene_transition'`.

- [ ] **Step 4: Implement `src/scene_transition.py`**

  ```python
  """A short bubble "wipe" played over every scene change (see game.py's
  switch_scene): the outgoing frame is covered by a rising wall of bubbles
  and a translucent wash, the new scene swaps in underneath once fully
  covered, then the same wash and bubbles clear to reveal it - the cut
  itself never shows. Bubble and wash state are pure functions of elapsed
  time, the same style as fireworks.py and flying_patties.py."""

  import random
  from dataclasses import dataclass

  import pygame

  import sprites
  from constants import WINDOW_SIZE
  from images import load_scaled_image
  from scenes import Scene
  from ui_style import BUBBLE_FILL_COLOR

  DURATION_SECONDS = 0.9
  HALF_DURATION = DURATION_SECONDS / 2
  WASH_MAX_ALPHA = 255

  BUBBLE_COUNT = 24
  BUBBLE_IMAGE_SPECS = [
      sprites.BUBBLE_6PX,
      sprites.BUBBLE_8PX,
      sprites.BUBBLE_12PX,
      sprites.BUBBLE_16PX,
      sprites.BUBBLE_24PX,
      sprites.BUBBLE_32PX,
  ]
  RISE_SPEED_RANGE = (240.0, 420.0)  # pixels/second
  POP_LINE_Y = 30  # bubbles pop this many pixels below the top edge
  POP_FRAME_SECONDS = 0.06
  POP_TOTAL_SECONDS = POP_FRAME_SECONDS * 3
  POP_FRAME_SPECS = [
      sprites.BUBBLE_POP_FRAME_1,
      sprites.BUBBLE_POP_FRAME_2,
      sprites.BUBBLE_POP_FRAME_3,
  ]


  def _wash_alpha(elapsed: float) -> int:
      """0 -> WASH_MAX_ALPHA over the first half, back to 0 over the
      second - peaks (fully opaque) at exactly HALF_DURATION, which is
      what actually hides the scene swap underneath."""
      if elapsed <= HALF_DURATION:
          progress = elapsed / HALF_DURATION
      else:
          progress = 1 - (elapsed - HALF_DURATION) / HALF_DURATION
      return round(WASH_MAX_ALPHA * max(0.0, min(1.0, progress)))


  @dataclass(frozen=True)
  class _Bubble:
      x: int
      image_index: int
      start_y: float
      speed: float

      def y(self, t: float) -> float:
          return self.start_y - self.speed * t

      def cross_time(self) -> float:
          """When this bubble's y reaches POP_LINE_Y and it starts popping."""
          return (self.start_y - POP_LINE_Y) / self.speed


  def _make_bubbles(rng: random.Random | None = None) -> list[_Bubble]:
      rng = rng or random.Random()
      width, height = WINDOW_SIZE
      bubbles = []
      for _ in range(BUBBLE_COUNT):
          bubbles.append(
              _Bubble(
                  x=rng.randint(0, width),
                  image_index=rng.randrange(len(BUBBLE_IMAGE_SPECS)),
                  # Some start already partway up the screen so it doesn't
                  # look empty at t=0; the lower bound keeps every bubble's
                  # cross_time() positive (see Review Focus in the plan).
                  start_y=rng.uniform(height * 0.2, height + 60),
                  speed=rng.uniform(*RISE_SPEED_RANGE),
              )
          )
      return bubbles


  _bubble_images_cache: list[pygame.Surface] | None = None


  def _bubble_images() -> list[pygame.Surface]:
      global _bubble_images_cache
      if _bubble_images_cache is None:
          _bubble_images_cache = [load_scaled_image(spec["path"]) for spec in BUBBLE_IMAGE_SPECS]
      return _bubble_images_cache


  _pop_frames_cache: list[pygame.Surface] | None = None


  def _pop_frame_images() -> list[pygame.Surface]:
      global _pop_frames_cache
      if _pop_frames_cache is None:
          _pop_frames_cache = [load_scaled_image(spec["path"]) for spec in POP_FRAME_SPECS]
      return _pop_frames_cache


  _wash_surface_cache: pygame.Surface | None = None


  def _wash_surface() -> pygame.Surface:
      global _wash_surface_cache
      if _wash_surface_cache is None:
          _wash_surface_cache = pygame.Surface(WINDOW_SIZE, pygame.SRCALPHA)
      return _wash_surface_cache


  def _draw_wash(surface: pygame.Surface, alpha: int) -> None:
      if alpha <= 0:
          return
      wash = _wash_surface()
      wash.fill((*BUBBLE_FILL_COLOR[:3], alpha))
      surface.blit(wash, (0, 0))


  def _draw_bubbles(surface: pygame.Surface, bubbles: list[_Bubble], elapsed: float) -> None:
      images = _bubble_images()
      pop_frames = _pop_frame_images()
      for bubble in bubbles:
          cross_time = bubble.cross_time()
          if elapsed < cross_time:
              image = images[bubble.image_index]
              surface.blit(image, image.get_rect(center=(bubble.x, round(bubble.y(elapsed)))))
          elif elapsed < cross_time + POP_TOTAL_SECONDS:
              index = min(len(pop_frames) - 1, int((elapsed - cross_time) / POP_FRAME_SECONDS))
              frame = pop_frames[index]
              surface.blit(frame, frame.get_rect(center=(bubble.x, POP_LINE_Y)))
          # else: this bubble has finished popping - draw nothing.


  class SceneTransition:
      """One-shot bubble wipe between two scenes (see game.py's
      switch_scene). new_scene is already constructed and is updated every
      frame for the whole transition, so it's warmed up (not frozen) the
      instant it becomes visible."""

      def __init__(
          self,
          old_snapshot: pygame.Surface,
          new_scene: Scene,
          rng: random.Random | None = None,
      ) -> None:
          self.new_scene = new_scene
          self._old_snapshot = old_snapshot
          self._bubbles = _make_bubbles(rng)
          self._elapsed = 0.0

      @property
      def is_done(self) -> bool:
          return self._elapsed >= DURATION_SECONDS

      def update(self, dt: float) -> None:
          self._elapsed += dt
          self.new_scene.update(dt)

      def draw(self, surface: pygame.Surface) -> None:
          if self._elapsed < HALF_DURATION:
              surface.blit(self._old_snapshot, (0, 0))
          else:
              self.new_scene.draw(surface)
          _draw_wash(surface, _wash_alpha(self._elapsed))
          _draw_bubbles(surface, self._bubbles, self._elapsed)
  ```

- [ ] **Step 5: Run the tests to verify they pass**

  Run: `uv run pytest tests/test_scene_transition.py -v`
  Expected: PASS (12 tests).

- [ ] **Step 6: Commit**

  ```bash
  git add src/sprites/__init__.py src/scene_transition.py tests/test_scene_transition.py
  git commit -m "feat: add bubble scene-transition effect module"
  ```

---

### Task 2: Wire the transition into every scene change

**Files:**
- Modify: `src/game.py` (whole file — every `go_to_*` closure and the main loop)

**Interfaces:**
- Consumes: `scene_transition.SceneTransition` and `scene_transition.DURATION_SECONDS` exactly as produced by Task 1.
- Produces: nothing further consumes this (it's the integration endpoint).

- [ ] **Step 1: Add the `switch_scene` helper and transition state**

  In `src/game.py`, add `from typing import Callable` to the imports, add `from scene_transition import SceneTransition`, and inside `main()`, alongside the existing `scene: Scene` declaration, add:

  ```python
  scene: Scene
  transition: SceneTransition | None = None

  def switch_scene(build_new_scene: Callable[[], Scene]) -> None:
      nonlocal transition
      transition = SceneTransition(old_snapshot=screen.copy(), new_scene=build_new_scene())
  ```

- [ ] **Step 2: Route every `go_to_*` closure through `switch_scene`**

  Replace each closure's direct `scene = ...` assignment with a `switch_scene(lambda: ...)` call, keeping every existing argument exactly as-is. Concretely, in `go_to_menu`, `go_to_main_menu`, `go_to_identity`, `go_to_habitat`, and `go_to_quiz`, change the body from `nonlocal scene` + `scene = X(...)` to just `switch_scene(lambda: X(...))` (drop the now-unused `nonlocal scene` in each of those). In `go_to_leaderboard`, keep the existing `rfid_reader.send_score(final_score)` line as-is and change only the trailing `scene = LeaderboardScene(...)` to `switch_scene(lambda: LeaderboardScene(...))`.

  Example (`go_to_menu`), before:

  ```python
  def go_to_menu() -> None:
      nonlocal scene
      scene = WelcomeScene(go_to_main_menu=go_to_main_menu)
  ```

  after:

  ```python
  def go_to_menu() -> None:
      switch_scene(lambda: WelcomeScene(go_to_main_menu=go_to_main_menu))
  ```

  Apply the same shape to the other four `go_to_*` functions, preserving every argument they already pass.

- [ ] **Step 3: Drive the transition from the main loop**

  Replace the loop body's event-dispatch and update/draw section:

  ```python
  for event in pygame.event.get():
      if event.type == pygame.QUIT:
          running = False
      elif event.type == pygame.KEYDOWN and event.key == FULLSCREEN_KEY:
          pygame.display.toggle_fullscreen()
      elif transition is None:
          scene.handle_event(event)

  if transition is not None:
      transition.update(dt)
      transition.draw(screen)
      if transition.is_done:
          scene = transition.new_scene
          transition = None
  else:
      scene.update(dt)
      scene.draw(screen)
  pygame.display.flip()
  ```

  (This replaces the old unconditional `else: scene.handle_event(event)` and the unconditional `scene.update(dt)` / `scene.draw(screen)` pair right before `pygame.display.flip()`.)

- [ ] **Step 4: Run the existing test suite**

  Run: `uv run pytest -v`
  Expected: all existing tests still PASS, including `tests/test_game_flow.py::test_game_module_imports_cleanly_with_every_new_scene_wired` and `tests/test_scenes.py`.

- [ ] **Step 5: Manually verify the two triggers from the original request**

  Run: `uv run python src/game.py`
  - Press Enter on a house from the main menu and confirm a bubble transition plays before the identity/habitat screen appears.
  - Play a habitat through to the quiz and finish it, and confirm a bubble transition plays into the leaderboard screen.
  - While a transition is mid-play, mash the physical/keyboard prev/next/enter controls and confirm nothing leaks through (no skipped screen, no double-applied input) once the new scene appears (Review Focus item 5).

- [ ] **Step 6: Commit**

  ```bash
  git add src/game.py
  git commit -m "feat: play a bubble transition on every scene change"
  ```
