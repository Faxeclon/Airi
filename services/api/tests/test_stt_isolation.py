import importlib
import sys


def test_fastapi_import_does_not_load_native_stt_runtime():
    assert "faster_whisper" not in sys.modules
    assert "ctranslate2" not in sys.modules

    main = importlib.import_module("services.api.app.main")

    assert main.app.title == "Airi API"
    assert "faster_whisper" not in sys.modules
    assert "ctranslate2" not in sys.modules


def test_stt_worker_manager_is_spawn_configured_without_native_import():
    module = importlib.import_module("services.api.app.services.stt_worker_manager")
    manager = module.STTWorkerManager()

    assert manager.config.process_isolation is True
    assert manager.state == "stopped"
    assert "faster_whisper" not in sys.modules
    assert "ctranslate2" not in sys.modules
