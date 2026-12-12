"""Ask's on-device search with and without Gemini's tags, on a mixed-language diary where questions use other words or another
language than the memory. Found = the memory that answers is among the search's matches (what goes to Gemini first, and the
whole answer when Gemini is down). Makes one /api/analyze-style Gemini call per memory.

    docker compose cp eval api:/app/ && docker compose exec api python eval/tags_eval.py
"""
import re, sys, time, unicodedata
sys.path.insert(0, "/app")
import engines  # noqa: E402

DIARY = {  # id: (speaker's language, memory)
    "temple": ("ta", "Amma kooda kovil ponen, romba amaidhiya irundhuchu, prasadam saapten."),
    "temple2": ("hi", "आज सुबह मंदिर गई, बहुत शांति मिली।"),
    "videocall": ("ta", "My grandson Karthik taught me how to make a video call on the phone today."),
    "doctor": ("ta", "டாக்டர் சுகர் ரிப்போர்ட் நார்மல்னு சொன்னாரு, ரொம்ப நிம்மதியா இருந்துச்சு."),
    "knee": ("ta", "Kaal vali romba jaasthi, stairs era mudiyala."),
    "garden": ("en", "This morning I watered the garden and the roses have finally bloomed."),
    "diwali": ("hi", "We lit lamps for Diwali and the whole street was bright with crackers."),
    "wedding": ("ta", "Cousin kalyanam ku Madurai ponom, saapadu semma, ellarum vandhanga."),
    "rain": ("ta", "மழை பெஞ்சதால வெளியே போகல, வீட்டுல டீ குடிச்சேன்."),
    "pension": ("en", "Went to the bank to collect my pension, the queue was very long."),
    "friend": ("hi", "पुराने दोस्त रमेश से मिला, स्कूल के दिनों की बातें कीं।"),
    "cooking": ("ta", "Naane sambar senjen, paati recipe maadhiri vandhuchu."),
    "walk": ("en", "Evening walk in the park with my neighbour, we talked about our children."),
    "sleep": ("ta", "நேத்து ராத்திரி தூக்கமே வரல, ரொம்ப கவலையா இருந்துச்சு."),
    "train": ("ta", "Chennai la irundhu Bangalore ku train la ponen, window seat kedachudhu."),
    "birthday": ("en", "My granddaughter's birthday party, she cut a big chocolate cake."),
    "medicine": ("en", "Forgot to take my BP tablet in the morning, took it after lunch."),
    "tv": ("ta", "Watched an old Sivaji movie on TV with my wife."),
    "market": ("ta", "சந்தைக்கு போய் காய்கறி வாங்கினேன், தக்காளி விலை ஏறிடுச்சு."),
    "music": ("ta", "Radio la MS Subbulakshmi suprabhatham kettu romba santhosham."),
}
QUESTIONS = [  # (question, answer id)
    ("When did I go to the temple?", "temple"), ("நான் எப்போ கோவிலுக்கு போனேன்?", "temple"),
    ("मैं मंदिर कब गया था?", "temple2"), ("Who taught me to use the phone?", "videocall"),
    ("What did the doctor say?", "doctor"), ("When was my leg paining?", "knee"),
    ("Did the flowers bloom?", "garden"), ("दिवाली कैसी रही?", "diwali"),
    ("When did I attend a wedding?", "wedding"), ("When did it rain?", "rain"),
    ("When did I meet my school friend?", "friend"), ("Did I cook anything myself?", "cooking"),
    ("When could I not sleep?", "sleep"), ("When did I travel by train?", "train"),
    ("Whose birthday did we celebrate?", "birthday"), ("Did I miss my medicine?", "medicine"),
    ("What movie did I watch?", "tv"), ("When did I buy vegetables?", "market"),
    ("எப்போ பாட்டு கேட்டேன்?", "music"), ("When did I get my pension?", "pension"),
]
# web/src/lib/memoryAI.ts: STOP words, question words of 3+ letters, and tagHit.
STOP = set("what were was when where who did my me the and with about last this week month year moments moment memories memory "
           "happiest show tell have from that time times today yesterday see saw for any all how many".split())
# JS [\p{L}\p{M}]{3,}: Python's \w leaves out vowel signs (combining marks), which would split கோவிலுக்கு into pieces.
WORD = re.compile(r"(?:[^\W\d_]|[ऀ-෿]){3,}")


def strip_marks(t):  # JS: tag.replace(/\p{M}+$/u, '')
    while t and unicodedata.category(t[-1]).startswith("M"):
        t = t[:-1]
    return t


def hit(w, tags):  # tagHit
    return any(w == t or (len(strip_marks(t)) >= 4 and w.startswith(strip_marks(t))) for t in tags)


def found(q, docs, tags, use_tags):
    words = [w for w in WORD.findall(q.lower()) if w not in STOP]
    def score(i):
        hay = (docs[i] + " " + (" ".join(tags[i]) if use_tags else "")).lower()
        return sum(w in hay or (use_tags and hit(w, tags[i])) for w in words)
    return {i for i in range(len(docs)) if score(i) > 0}


def main():
    ids, docs, tags = list(DIARY), [t for _, t in DIARY.values()], []
    for i, (lang, text) in DIARY.items():
        time.sleep(4)  # free tier: ~15 requests a minute; a 429 would count as a memory without tags
        try:
            tags.append(engines.analyze_gemini(text, lang)["tags"])
        except Exception as e:
            print("analyze failed", i, type(e).__name__); tags.append([])
    for name, use in (("words only (before)", False), ("words + tags", True)):
        ok = [ids.index(want) in found(q, docs, tags, use) for q, want in QUESTIONS]
        noise = sum(len(found(q, docs, tags, use) - {ids.index(want)}) for q, want in QUESTIONS) / len(QUESTIONS)
        print(f"{name:20} found {sum(ok)}/{len(ok)}   other memories matched per question: {noise:.1f}")
        if use:
            for (q, want), y in zip(QUESTIONS, ok):
                if not y: print(f"   missed: {q} -> {want} {tags[ids.index(want)]}")
    print(f"memories with tags: {sum(bool(t) for t in tags)}/{len(tags)}")


if __name__ == "__main__":
    main()
