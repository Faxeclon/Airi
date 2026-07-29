from services.api.app.actions import windows_media_sessions as media


def test_winrt_precheck_reports_all_available(monkeypatch):
    monkeypatch.setattr(media.platform, "system", lambda: "Windows")
    monkeypatch.setattr(media.importlib, "import_module", lambda _name: object())

    assert media.check_winrt_dependencies() == (True, [])


def test_winrt_precheck_reports_missing_foundation(monkeypatch):
    monkeypatch.setattr(media.platform, "system", lambda: "Windows")

    def import_module(name):
        if name == "winrt.windows.foundation":
            raise ModuleNotFoundError(name)
        return object()

    monkeypatch.setattr(media.importlib, "import_module", import_module)
    ok, missing = media.check_winrt_dependencies()

    assert not ok
    assert missing == ["winrt.windows.foundation"]


def test_winrt_precheck_reports_missing_foundation_collections(monkeypatch):
    monkeypatch.setattr(media.platform, "system", lambda: "Windows")

    def import_module(name):
        if name == "winrt.windows.foundation.collections":
            raise ModuleNotFoundError(name)
        return object()

    monkeypatch.setattr(media.importlib, "import_module", import_module)
    ok, missing = media.check_winrt_dependencies()

    assert not ok
    assert missing == ["winrt.windows.foundation.collections"]


def test_winrt_precheck_reports_unsupported_platform(monkeypatch):
    monkeypatch.setattr(media.platform, "system", lambda: "Linux")

    assert media.check_winrt_dependencies() == (False, ["unsupported_platform"])
