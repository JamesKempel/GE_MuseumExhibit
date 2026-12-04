import subprocess

import pygame

pygame.init()

import touch_lock
from touch_lock import WindowsTouchScreenLock, is_touch_event

GOOD_ID = r"HID\VID_04F3&PID_2A5B&COL01\6&1F2E3D&0&0000"


def _completed(stdout="", returncode=0, stderr=""):
    return subprocess.CompletedProcess([], returncode, stdout=stdout, stderr=stderr)


class FakePowerShell:
    def __init__(self, listing="", fail_disable=False):
        self.listing = listing
        self.fail_disable = fail_disable
        self.scripts = []

    def __call__(self, script):
        self.scripts.append(script)
        if script == touch_lock.LIST_TOUCH_DEVICES:
            return _completed(self.listing)
        if script.startswith("Disable") and self.fail_disable:
            return _completed(returncode=1, stderr="Access denied")
        return _completed()


def _on_windows(monkeypatch, fake):
    monkeypatch.setattr(touch_lock.sys, "platform", "win32")
    monkeypatch.setattr(touch_lock, "_run_powershell", fake)
    monkeypatch.setattr(touch_lock.atexit, "register", lambda fn: None)


def test_finger_events_are_touch_events():
    assert is_touch_event(pygame.event.Event(pygame.FINGERDOWN))


def test_mouse_events_from_touch_are_touch_events():
    assert is_touch_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, touch=True, button=1, pos=(0, 0)))


def test_real_mouse_and_keyboard_events_are_not_touch_events():
    assert not is_touch_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, touch=False, button=1, pos=(0, 0)))
    assert not is_touch_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(0, 0)))
    assert not is_touch_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a))


def test_disable_does_nothing_off_windows(monkeypatch):
    fake = FakePowerShell(GOOD_ID)
    monkeypatch.setattr(touch_lock.sys, "platform", "darwin")
    monkeypatch.setattr(touch_lock, "_run_powershell", fake)
    WindowsTouchScreenLock().disable()
    assert fake.scripts == []


def test_disable_then_restore_toggles_the_found_device(monkeypatch):
    fake = FakePowerShell(GOOD_ID + "\n")
    _on_windows(monkeypatch, fake)
    lock = WindowsTouchScreenLock()
    lock.disable()
    lock.restore()
    assert fake.scripts[1:] == [
        f"Disable-PnpDevice -InstanceId '{GOOD_ID}' -Confirm:$false",
        f"Enable-PnpDevice -InstanceId '{GOOD_ID}' -Confirm:$false",
    ]


def test_unexpected_instance_ids_are_never_run(monkeypatch):
    fake = FakePowerShell("abc'; Remove-Item C:\\ -Recurse; '\n")
    _on_windows(monkeypatch, fake)
    lock = WindowsTouchScreenLock()
    lock.disable()
    lock.restore()
    assert fake.scripts == [touch_lock.LIST_TOUCH_DEVICES]


def test_failed_disable_is_not_re_enabled(monkeypatch):
    fake = FakePowerShell(GOOD_ID, fail_disable=True)
    _on_windows(monkeypatch, fake)
    lock = WindowsTouchScreenLock()
    lock.disable()
    lock.restore()
    assert not any(script.startswith("Enable") for script in fake.scripts)


def test_powershell_failure_does_not_crash(monkeypatch):
    def boom(script):
        raise FileNotFoundError("powershell")

    monkeypatch.setattr(touch_lock.sys, "platform", "win32")
    monkeypatch.setattr(touch_lock, "_run_powershell", boom)
    WindowsTouchScreenLock().disable()
