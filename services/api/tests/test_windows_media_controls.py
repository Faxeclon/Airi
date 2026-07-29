from types import SimpleNamespace

from services.api.app.actions import windows_media_controls as media


class FakeWinApiFunction:
    def __init__(self, callback):
        self.callback = callback
        self.argtypes = None
        self.restype = None

    def __call__(self, *args):
        return self.callback(*args)


class FakeUser32:
    def __init__(self, send_result=1):
        self.targets = []
        self.send_result = send_result
        self.GetForegroundWindow = FakeWinApiFunction(lambda: 1234)
        self.SendMessageTimeoutW = FakeWinApiFunction(self._send)

    def _send(self, *args):
        self.targets.append(args)
        return self.send_result


def test_media_command_sends_once_to_foreground(monkeypatch):
    user32 = FakeUser32()
    monkeypatch.setattr(media.os, "name", "nt")
    monkeypatch.setattr(media.ctypes, "windll", SimpleNamespace(user32=user32), raising=False)

    result = media.send_media_command("media_pause")

    assert result.success
    assert len(user32.targets) == 1
    assert user32.targets[0][0] == 1234
    assert user32.targets[0][1] == media.WM_APPCOMMAND
    assert not hasattr(user32, "SetForegroundWindow")


def test_media_play_and_next_send_once(monkeypatch):
    user32 = FakeUser32()
    monkeypatch.setattr(media.os, "name", "nt")
    monkeypatch.setattr(media.ctypes, "windll", SimpleNamespace(user32=user32), raising=False)

    assert media.send_media_command("media_play").success
    assert media.send_media_command("media_next").success

    assert len(user32.targets) == 2


def test_volume_repeat_sends_exact_count(monkeypatch):
    user32 = FakeUser32()
    monkeypatch.setattr(media.os, "name", "nt")
    monkeypatch.setattr(media.ctypes, "windll", SimpleNamespace(user32=user32), raising=False)

    result = media.send_media_command("volume_up", repeat=2)

    assert result.success
    assert len(user32.targets) == 2
