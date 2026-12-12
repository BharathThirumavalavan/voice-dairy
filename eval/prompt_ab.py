"""A/B of Tanglish prompts: whole clips and 6 cuts each (the app's 5 s segments start and end mid-sentence, where Whisper
copies a prompt into the audio). Counts prompt words that were never said and words beyond what the cut holds.
    docker compose cp eval api:/app/eval && docker compose exec api python eval/prompt_ab.py
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path[:0] = ["/app", str(HERE)]
import engines  # noqa: E402
from metrics import cer, norm  # noqa: E402

PROMPTS = {
    "list (now)": engines.TANGLISH_PROMPT,
    "sentence": "Nethu friends kooda veetla saapten, inniki office ponen, romba nalla irundhuchu, konjam tired aachu.",
}
CUTS = [(0, 1), (0.3, 1), (0.45, 1), (0.6, 1), (0, 0.5), (0.25, 0.75)]
cases = [c for c in json.loads((HERE / "cases.json").read_text())["clips"] if c["id"].startswith("tanglish")]
m = engines.local_model()
for name, prompt in PROMPTS.items():
    pw = set(norm(prompt))
    errs, copied, extra, listy = [], [], 0, 0
    for c in cases:
        x = engines.decode_wav((HERE / "clips" / f"{c['id']}.wav").read_bytes())
        ref = norm(c["text"])
        for a, b in CUTS:
            segs, _ = m.transcribe(x[int(x.size * a):int(x.size * b)], language="en", initial_prompt=prompt, beam_size=5,
                                   condition_on_previous_text=False, vad_filter=True, temperature=[0.0, 0.4])
            t = " ".join(s.text.strip() for s in segs)
            if (a, b) == (0, 1):
                errs.append(cer(c["text"], t))
            copied += [w for w in norm(t) if w in pw and w not in ref]
            extra += max(0, len(norm(t)) - round(len(ref) * (b - a)) - 1)  # 1 word of slack for the cut edge
            listy += t.count(",") > 2
    print(f"{name:12} whole-clip CER={sum(errs) / len(errs):.3f}  prompt words never said={len(copied)}  extra words={extra}  "
          f"list-like={listy}  {copied}")
