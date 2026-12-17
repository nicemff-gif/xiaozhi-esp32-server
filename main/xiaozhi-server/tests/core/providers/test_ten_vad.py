from collections import deque
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

pytest.importorskip("ten_vad")

from core.providers.vad import ten_vad


def make_connection(mode="auto"):
    return SimpleNamespace(
        client_listen_mode=mode,
        client_audio_buffer=bytearray(),
        client_voice_window=deque(maxlen=5),
        client_have_voice=False,
        client_voice_stop=False,
        vad_last_voice_time=0.0,
    )


def test_ten_vad_buffers_incomplete_hops_and_releases_connection(monkeypatch):
    detector = Mock()
    detector.process.return_value = (0.9, 1)
    silent_detector = Mock()
    silent_detector.process.return_value = (0.1, 0)
    factory = Mock(side_effect=[detector, silent_detector])
    monkeypatch.setattr(ten_vad, "TenVad", factory)
    provider = ten_vad.VADProvider({})
    first, second = make_connection(), make_connection()
    samples = np.arange(256, dtype=np.int16)
    hop = samples.tobytes()

    assert not provider.is_vad(first, hop[:300])
    factory.assert_not_called()
    assert provider.is_vad(first, hop[300:] + hop * 2 + hop[:48])
    np.testing.assert_array_equal(detector.process.call_args.args[0], samples)
    assert first.client_audio_buffer == hop[:48]
    assert not provider.is_vad(second, hop)
    assert first._ten_vad is not second._ten_vad
    provider.release_conn_resources(first)
    assert not hasattr(first, "_ten_vad")
    assert hasattr(second, "_ten_vad")


def test_ten_vad_marks_speech_stop_after_silence(monkeypatch):
    detector = Mock()
    detector.process.side_effect = [(0.9, 1)] * 3 + [(0.1, 0)] * 9
    monkeypatch.setattr(ten_vad, "TenVad", Mock(return_value=detector))
    clock = Mock(side_effect=[10.0, 10.1, 10.79, 10.81])
    monkeypatch.setattr(ten_vad, "time", SimpleNamespace(time=clock))
    provider = ten_vad.VADProvider({"min_silence_duration_ms": 700})
    conn = make_connection()
    packet = bytes(provider.HOP_BYTES * 3)

    assert provider.is_vad(conn, packet)
    assert not provider.is_vad(conn, packet)
    assert not conn.client_voice_stop
    assert not provider.is_vad(conn, packet)
    assert not conn.client_voice_stop
    assert not provider.is_vad(conn, packet)
    assert conn.client_voice_stop


def test_ten_vad_manual_mode_does_not_run_inference(monkeypatch):
    factory = Mock()
    monkeypatch.setattr(ten_vad, "TenVad", factory)
    provider = ten_vad.VADProvider({})
    conn = make_connection("manual")

    assert provider.is_vad(conn, bytes(provider.HOP_BYTES))
    factory.assert_not_called()
    assert not conn.client_audio_buffer
