"""Audio with no speech must come back empty (the app then says "I didn't hear anything"), never as invented words.
Through the running app over HTTP, as the phone sends it: 24 kbps Opus in WebM, 5 s clips. Standard library + numpy + av.

    docker compose cp eval api:/app/ && docker compose exec api python eval/silent_test.py
"""
import base64, io, json, sys, time, urllib.request
import av
import numpy as np

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
rng = np.random.default_rng(1)
SR = 16000


def opus(x):
    buf = io.BytesIO()
    with av.open(buf, "w", format="webm") as c:
        s = c.add_stream("libopus", rate=48000, layout="mono")
        s.bit_rate = 24000
        fr = av.AudioFrame.from_ndarray((np.repeat(np.clip(x, -1, 1), 3) * 32767).astype(np.int16)[None, :], format="s16", layout="mono")
        fr.sample_rate = 48000
        for p in [*s.encode(fr), *s.encode(None)]:
            c.mux(p)
    return buf.getvalue()


def t(sec):
    return np.arange(int(SR * sec)) / SR


def babble(sec):  # crowd-like: many detuned voices' formants, no words
    x = sum(np.sin(2 * np.pi * f * t(sec) + rng.uniform(0, 6)) * (1 + np.sin(2 * np.pi * rng.uniform(2, 6) * t(sec)))
            for f in rng.uniform(120, 900, 24))
    return 0.05 * x / np.abs(x).max()


CASES = {
    "digital silence 5s": np.zeros(SR * 5),
    "mic hiss (very quiet) 5s": rng.normal(0, 0.002, SR * 5),
    "room tone 5s": rng.normal(0, 0.01, SR * 5),
    "fan / white noise 5s": rng.normal(0, 0.05, SR * 5),
    "loud white noise 5s": rng.normal(0, 0.3, SR * 5),
    "50 Hz mains hum 5s": 0.1 * np.sin(2 * np.pi * 50 * t(5)),
    "crowd babble, no words 5s": babble(5),
    "tap on the mic 5s": np.concatenate([np.zeros(SR * 2), 0.9 * np.exp(-np.arange(800) / 80) * rng.normal(0, 1, 800), np.zeros(SR * 3 - 800)]),
    "half second of silence": np.zeros(SR // 2),
    "long silence 60s": rng.normal(0, 0.003, SR * 60),
}


def post(audio):
    body = json.dumps({"audio": base64.b64encode(audio).decode(), "languages": ["ta", "en", "hi", "te", "kn", "bn", "mr"], "prefer": "ta"})
    req = urllib.request.Request(URL + "/api/transcribe", body.encode(), {"Content-Type": "application/json"})
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r), time.monotonic() - t0
    except urllib.error.HTTPError as e:
        return {"http": e.code}, time.monotonic() - t0


bad = 0
for name, x in CASES.items():
    r, s = post(opus(x.astype(np.float32)))
    text = r.get("text", "")
    ok = not text.strip()
    bad += not ok
    print(f"{'ok ' if ok else 'BAD'} {name:28} {s:4.1f}s silent={r.get('silent')} {('text=' + repr(text[:60])) if text else r.get('http', '')}")
print(f"\n{len(CASES) - bad}/{len(CASES)} came back empty")
