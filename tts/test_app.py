import base64
import io
import json
import urllib.error

import pytest

import app


@pytest.fixture
def voice(tmp_path, monkeypatch):
    sent = []

    def sarvam(req, timeout):
        sent.append(json.loads(req.data))
        return io.BytesIO(json.dumps({"audios": [base64.b64encode(b"sarvam audio").decode()]}).encode())

    class DhVaani:
        def synthesize(self, sentence, ref_wav, ref_text, out, num_step):
            with open(out, "wb") as f:
                f.write(b"dhvaani audio")

    monkeypatch.setattr(app, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(app, "model", DhVaani())
    monkeypatch.setattr(app.urllib.request, "urlopen", sarvam)
    monkeypatch.setenv("SARVAM_API_KEY", "s-test")
    monkeypatch.setenv("TTS_ENGINE", "sarvam")
    monkeypatch.setitem(app.state, "status", "ready")
    return sent


def test_sarvam_speaks_in_the_language_of_the_text(voice):
    assert app.synth("வணக்கம் Ravi") == b"sarvam audio"
    app.synth("Good morning")
    assert [s["language_code"] for s in voice] == ["ta-IN", "en-IN"]


def test_a_repeated_line_is_not_paid_for_twice(voice):
    assert app.synth("வணக்கம்") == app.synth("வணக்கம்")
    assert len(voice) == 1


def test_dhvaani_speaks_when_sarvam_fails_and_sarvam_returns_later(voice, monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(app.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(urllib.error.URLError("down")))
        assert app.synth("வணக்கம்") == b"dhvaani audio"
    assert app.synth("வணக்கம்") == b"sarvam audio"


def test_dhvaani_speaks_without_a_key(voice, monkeypatch):
    monkeypatch.delenv("SARVAM_API_KEY")
    assert app.synth("வணக்கம்") == b"dhvaani audio" and voice == []


def test_dhvaani_is_the_voice_even_with_a_sarvam_key(voice, monkeypatch):
    monkeypatch.delenv("TTS_ENGINE")
    assert app.synth("வணக்கம்") == b"dhvaani audio" and voice == []
    assert app.health()["engine"] == "dhvaani"


def test_sarvam_speaks_while_dhvaani_is_still_loading(voice, monkeypatch):
    monkeypatch.delenv("TTS_ENGINE")
    monkeypatch.setitem(app.state, "status", "loading")
    assert app.synth("வணக்கம்") == b"sarvam audio"
