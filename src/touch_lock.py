"""Keeps touch input out of the exhibit while it runs - the only intended
inputs are the Pico's physical buttons (and the keyboard for testing).

Two layers:
 1. In-app, on every platform: stop SDL turning touches into mouse clicks and
    drop any touch-originated events, so a stray finger can't click the
    on-screen buttons.
 2. Windows only, best effort: also disable the touch-screen device at the OS
    level for as long as the game runs (so edge swipes and gestures can't
    reach the desktop either), and re-enable it on exit. That needs an
    elevated (administrator) process; without one it logs a warning and the
    in-app layer still applies. If the game is killed hard (power loss, task
    manager) the exit hook can't run - see README for re-enabling by hand."""

import atexit
import logging
import os
import re
import subprocess
import sys

import pygame

logger = logging.getLogger(__name__)

POWERSHELL_TIMEOUT_SECONDS = 20
# Windows names its touch digitizer "HID-compliant touch screen".
LIST_TOUCH_DEVICES = (
    "Get-PnpDevice -Class HIDClass -Status OK | "
    "Where-Object { $_.FriendlyName -like '*touch screen*' } | "
    "ForEach-Object { $_.InstanceId }"
)
# PnP instance ids look like HID\VID_04F3&PID_2A5B&COL01\6&1F2E3D&0&0000 -
# anything else is rejected rather than interpolated into a PowerShell command.
INSTANCE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_&\\.\-{}]+$")

_TOUCH_ONLY_EVENTS = (pygame.FINGERDOWN, pygame.FINGERUP, pygame.FINGERMOTION)
_MOUSE_EVENTS = (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION)


def stop_touch_mouse_emulation() -> None:
    """Call before pygame.init(): tells SDL not to synthesize mouse events
    from touches."""
    os.environ["SDL_TOUCH_MOUSE_EVENTS"] = "0"


def is_touch_event(event: pygame.event.Event) -> bool:
    if event.type in _TOUCH_ONLY_EVENTS:
        return True
    return event.type in _MOUSE_EVENTS and bool(getattr(event, "touch", False))


def _run_powershell(script: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True,
        text=True,
        timeout=POWERSHELL_TIMEOUT_SECONDS,
        check=False,
    )


class WindowsTouchScreenLock:
    """disable() turns the touch-screen device(s) off; restore() turns back
    on exactly the ones disable() turned off (so a touch screen the operator
    had already disabled stays that way). restore() is also registered with
    atexit, so a crash or Ctrl+C still re-enables it."""

    def __init__(self) -> None:
        self._disabled_ids: list[str] = []

    def disable(self) -> None:
        if sys.platform != "win32":
            return
        try:
            listing = _run_powershell(LIST_TOUCH_DEVICES)
            ids = [line.strip() for line in listing.stdout.splitlines() if line.strip()]
            for instance_id in ids:
                if not INSTANCE_ID_PATTERN.match(instance_id):
                    logger.warning("Ignoring touch device with unexpected id %r", instance_id)
                    continue
                result = self._set_enabled(instance_id, enabled=False)
                if result.returncode == 0:
                    self._disabled_ids.append(instance_id)
                else:
                    logger.warning(
                        "Could not disable touch screen %s (run the game as administrator "
                        "to turn touch off at the OS level): %s",
                        instance_id,
                        result.stderr.strip(),
                    )
        except (OSError, subprocess.SubprocessError):
            logger.exception("Could not query touch screens; relying on in-app touch blocking")
        if self._disabled_ids:
            atexit.register(self.restore)

    def restore(self) -> None:
        remaining = []
        for instance_id in self._disabled_ids:
            try:
                if self._set_enabled(instance_id, enabled=True).returncode != 0:
                    remaining.append(instance_id)
            except (OSError, subprocess.SubprocessError):
                remaining.append(instance_id)
        if remaining:
            logger.error("Touch screen(s) %s are still disabled - re-enable in Device Manager", remaining)
        self._disabled_ids = []

    @staticmethod
    def _set_enabled(instance_id: str, *, enabled: bool) -> subprocess.CompletedProcess:
        verb = "Enable-PnpDevice" if enabled else "Disable-PnpDevice"
        return _run_powershell(f"{verb} -InstanceId '{instance_id}' -Confirm:$false")
