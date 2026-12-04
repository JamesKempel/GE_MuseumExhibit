import pygame

import audio
import habitats
from constants import BUTTON_ENTER_EVENT, BUTTON_NEXT_EVENT, BUTTON_PREV_EVENT, FPS, WINDOW_SIZE
from flash_pico import flash_scanner
from habitat_scene import HabitatScene
from habitats import Habitat
from identity_scene import IdentityScene
from leaderboard_scene import LeaderboardScene
from quiz_scene import QuizScene
from rfid import RFIDReader
from scenes import MainMenuScene, Scene
from title_scene import TitleScene
from touch_lock import WindowsTouchScreenLock, is_touch_event, stop_touch_mouse_emulation
from welcome_scene import WelcomeScene


def main() -> None:
    flash_scanner()

    stop_touch_mouse_emulation()  # must be set before pygame.init()
    pygame.init()
    touch_lock = WindowsTouchScreenLock()
    touch_lock.disable()  # re-enabled automatically on exit; no-op off Windows
    # Starts fullscreen and stays that way: Esc is the only way out (below).
    # SCALED keeps the logical WINDOW_SIZE and stretches it (letterboxed) to fit
    # the display, remapping mouse coordinates so scenes need no changes.
    screen = pygame.display.set_mode(WINDOW_SIZE, pygame.FULLSCREEN | pygame.SCALED | pygame.RESIZABLE)
    is_fullscreen = True
    pygame.display.set_caption("Bob the Builder")
    clock = pygame.time.Clock()

    audio.init()

    rfid_reader = RFIDReader()

    scene: Scene

    def go_to_menu() -> None:
        # Every exit back to the menu (startup, quitting a habitat round, or
        # finishing the leaderboard) rests on the passive start page; pressing
        # play there runs the intro video, then the menu - see welcome_scene.py
        # for why the intro plays every run, not just once.
        nonlocal scene
        scene = TitleScene(start_game=go_to_intro)

    def go_to_intro() -> None:
        nonlocal scene
        scene = WelcomeScene(go_to_main_menu=go_to_main_menu)

    def go_to_main_menu() -> None:
        nonlocal scene
        scene = MainMenuScene(
            go_to_patrick_house=go_to_patrick_house,
            go_to_sandy_treedome=go_to_sandy_treedome,
            go_to_spongebob_house=go_to_spongebob_house,
            go_to_squidward_house=go_to_squidward_house,
            go_to_krusty_krab=go_to_krusty_krab,
        )

    def go_to_identity(habitat: Habitat) -> None:
        nonlocal scene
        scene = IdentityScene(
            go_to_habitat=lambda name, avatar_style: go_to_habitat(habitat, name, avatar_style)
        )

    def go_to_habitat(habitat: Habitat, name: str, avatar_style) -> None:
        nonlocal scene
        scene = HabitatScene(
            habitat=habitat,
            go_to_menu=go_to_menu,
            go_to_quiz=lambda base_score: go_to_quiz(habitat, name, avatar_style, base_score),
            rfid_reader=rfid_reader,
        )

    def go_to_quiz(habitat: Habitat, name: str, avatar_style, base_score: int) -> None:
        nonlocal scene
        scene = QuizScene(
            habitat_name=habitat.name,
            base_score=base_score,
            go_to_leaderboard=lambda final_score: go_to_leaderboard(habitat, name, avatar_style, final_score),
        )

    def go_to_leaderboard(habitat: Habitat, name: str, avatar_style, final_score: int) -> None:
        nonlocal scene
        # The design doc's "RFID/LCD during the new scenes" decision: once the
        # quiz resolves, the physical LCD is updated to the bonus-adjusted
        # final score, same send_score() call HabitatScene already uses.
        rfid_reader.send_score(final_score)
        scene = LeaderboardScene(
            name=name,
            avatar_style=avatar_style,
            habitat_name=habitat.name,
            score=final_score,
            go_to_menu=go_to_menu,
        )

    def go_to_patrick_house() -> None:
        go_to_identity(habitats.PATRICK)

    def go_to_sandy_treedome() -> None:
        go_to_identity(habitats.SANDY)

    def go_to_spongebob_house() -> None:
        go_to_identity(habitats.SPONGEBOB)

    def go_to_squidward_house() -> None:
        go_to_identity(habitats.SQUIDWARD)

    def go_to_krusty_krab() -> None:
        go_to_identity(habitats.MR_KRABS)

    go_to_menu()

    running = True
    while running:
        dt = clock.tick(FPS) / 1000
        # Each physical button press on the Pico becomes a pygame event, so
        # scenes handle it alongside keyboard and mouse input.
        for _ in range(rfid_reader.poll_prev_presses()):
            pygame.event.post(pygame.event.Event(BUTTON_PREV_EVENT))
        for _ in range(rfid_reader.poll_next_presses()):
            pygame.event.post(pygame.event.Event(BUTTON_NEXT_EVENT))
        for _ in range(rfid_reader.poll_enter_presses()):
            pygame.event.post(pygame.event.Event(BUTTON_ENTER_EVENT))
        for event in pygame.event.get():
            if is_touch_event(event):
                continue
            if event.type == pygame.QUIT:
                running = False
            elif is_fullscreen and event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                # Esc releases the fullscreen lock (it's swallowed here, so it
                # doesn't also leave the habitat round); once windowed, Esc
                # goes back to its normal job.
                pygame.display.toggle_fullscreen()
                is_fullscreen = False
            else:
                scene.handle_event(event)

        scene.update(dt)
        scene.draw(screen)
        pygame.display.flip()

    rfid_reader.stop()
    touch_lock.restore()
    pygame.quit()


if __name__ == "__main__":
    main()
