"""Bilingual retrieval, constrained coaching, practice and session-scoped progress."""

from collections import Counter
from functools import lru_cache
import json
import logging
from math import log, sqrt
from pathlib import Path
import re
import sqlite3
import unicodedata

from practice import assemble

DATA = Path(__file__).with_name("curriculum.json")
LANGS = ("en", "te")
GRADES = (6, 7, 8)
LEVELS = (1, 2, 3)
FOCUS = {"concept": "explanation", "example": "example", "practice": "hint"}
LABELS = {
    "explanation": {"en": "concept meaning definition", "te": "భావం అర్థం నిర్వచనం"},
    "example": {"en": "worked example demonstration", "te": "ఉదాహరణ వివరణ నమూనా"},
    "hint": {"en": "practice hint strategy", "te": "సాధన సూచన పద్ధతి"},
}


def _validate(items):
    """Check structure and provenance fields. Factual review is a separate human task."""
    def credit(source):
        if not (source["url"].startswith("https://openstax.org/books/")
                and source["title"] and source["license"].startswith("CC BY")):
            raise ValueError("Missing source attribution")

    def paired(field):
        if not all(isinstance(field.get(lang), str) and field[lang].strip() for lang in LANGS):
            raise ValueError("A bilingual field is missing")

    topics = {}
    for item in items:
        key, source = item["id"], item["source"]
        if key in topics or not re.fullmatch("[a-z_]+", key):
            raise ValueError("Invalid or repeated topic ID")
        credit(source)
        for field in ("subject", "topic", "objective", "activity", "keywords"):
            paired(item[field])
        if [s["level"] for s in item["levels"]] != list(LEVELS):
            raise ValueError("Expected three ordered difficulty levels")
        for section in item["levels"]:
            credit(section.get("source", source))
            for field in LABELS:
                paired(section[field])
            if len(section["questions"]) != 3:
                raise ValueError("Expected three authored questions per level")
            for q in section["questions"]:
                paired(q["question"])
                paired(q["feedback"])
                if type(q["answer"]) is not int or q["answer"] not in range(3):
                    raise ValueError("Invalid answer key")
                if len(q["options"]) != 3:
                    raise ValueError("Expected three options")
                for option in q["options"]:
                    paired(option)
                for lang in LANGS:
                    if len({o[lang].strip().casefold() for o in q["options"]}) != 3:
                        raise ValueError("Ambiguous answer options")
        topics[key] = item
    if not topics:
        raise ValueError("Empty curriculum")
    return topics


@lru_cache(maxsize=1)
def _book():
    return _validate(json.loads(DATA.read_text(encoding="utf-8")))


def _check(topic_id, grade, lang, level):
    if topic_id not in _book() or lang not in LANGS:
        raise ValueError("Unsupported topic or language")
    if type(grade) is not int or grade not in GRADES or type(level) is not int or level not in LEVELS:
        raise ValueError("Grade must be 6–8 and difficulty must be 1–3")
    return _book()[topic_id]


def catalog(lang="en"):
    if lang not in LANGS:
        raise ValueError("Unsupported language")
    return [{"id": key, "subject": item["subject"][lang], "topic": item["topic"][lang]}
            for key, item in _book().items()]


def _terms(text):
    # Keep Telugu vowel signs and other combining marks with their base letters.
    text = unicodedata.normalize("NFC", text).casefold()
    return "".join(c if unicodedata.category(c)[0] in "LMN" else " " for c in text).split()


def _vector(words, idf):
    weights = {word: (1 + log(n)) * idf[word]
               for word, n in Counter(words).items() if word in idf}
    length = sqrt(sum(v * v for v in weights.values()))
    return {key: val / length for key, val in weights.items()}


@lru_cache(maxsize=2)
def _index(lang):
    rows, token_lists, df = [], [], Counter()
    for key, item in _book().items():
        tags = " ".join(item[f][lang] for f in ("subject", "topic", "keywords"))
        for section in item["levels"]:
            for kind, labels in LABELS.items():
                text = section[kind][lang]
                words = _terms(f"{tags} {labels[lang]} {text}")
                df.update(set(words))
                token_lists.append(words)
                rows.append({"topic_id": key, "topic": item["topic"][lang],
                             "level": section["level"], "kind": kind, "text": text,
                             **section.get("source", item["source"])})
    idf = {w: 1 + log((len(rows) + 1) / (n + 1)) for w, n in df.items()}
    return idf, [(row, _vector(words, idf)) for row, words in zip(rows, token_lists)]


def search(query, lang="en", topic_id=None, level=None, k=3):
    """Sparse TF-IDF cosine retrieval. A zero-overlap query returns no passages."""
    if lang not in LANGS or not isinstance(query, str) or len(query) > 500:
        raise ValueError("Use a short query in English or Telugu")
    if type(k) is not int or k < 1 or k > 100:
        raise ValueError("Invalid retrieval count")
    idf, index = _index(lang)
    vector = _vector(_terms(query), idf)
    hits = []
    for row, candidate in index:
        if topic_id is not None and topic_id != row["topic_id"]:
            continue
        if level is not None and level != row["level"]:
            continue
        score = sum(val * candidate.get(w, 0) for w, val in vector.items())
        if score > 0:
            hits.append(dict(row, score=round(min(1.0, score), 6)))
    return sorted(hits, key=lambda hit: -hit["score"])[:k]


# Each English clause has a corresponding Telugu rendering. The model never
# translates factual text or invents examples, links, grades or answer keys.
_OPENERS = {
    "explanation": [
        ("Explain {topic} in your own words.", "{topic} గురించి మీ మాటల్లో వివరించండి."),
        ("Teach a friend the main idea of {topic}.", "{topic}లోని ముఖ్య భావాన్ని స్నేహితుడికి చెప్పండి."),
    ],
    "example": [
        ("Work through the example about {topic}.", "{topic}కు సంబంధించిన ఉదాహరణను పరిశీలించండి."),
        ("Describe the example about {topic} to a friend.", "{topic} ఉదాహరణను స్నేహితుడికి వివరించండి."),
    ],
    "hint": [
        ("Use the hint to explore {topic}.", "సూచన ఆధారంగా {topic} గురించి ఆలోచించండి."),
        ("Apply the hint to a new example of {topic}.", "{topic}కు మరో ఉదాహరణ తీసుకుని సూచనను ఉపయోగించండి."),
    ],
}
_FOLLOW_UPS = {
    1: [
        ("What do you notice first?", "ముందుగా మీరు ఏం గమనించారు?"),
        ("Which word helps you remember the idea?", "ఈ భావాన్ని గుర్తుంచుకోవడానికి ఏ పదం సహాయపడుతుంది?"),
        ("Can you draw what you mean?", "మీ ఆలోచనను బొమ్మతో చూపగలరా?"),
    ],
    2: [
        ("What makes the example fit?", "ఆ ఉదాహరణ ఈ భావానికి ఎలా సరిపోతుంది?"),
        ("Which detail supports your explanation?", "మీ వివరణకు ఏ అంశం ఆధారంగా నిలుస్తుంది?"),
        ("How would you check your reasoning?", "మీ ఆలోచన సరైనదో కాదో ఎలా సరిచూస్తారు?"),
    ],
    3: [
        ("What could change if you altered one detail?", "ఒక అంశం మారితే ఫలితంలో ఏం మారవచ్చు?"),
        ("What mistake might someone make and how could you correct it?",
         "ఎవరైనా ఏ పొరపాటు చేసే అవకాశం ఉంది? దాన్ని ఎలా సరిదిద్దుతారు?"),
        ("What new example would test your explanation?", "మీ వివరణను ఏ కొత్త ఉదాహరణతో పరీక్షిస్తారు?"),
    ],
}


def _coaching(item, section, grade, lang, passages, use_ai):
    # Use aligned English passages as model context, even for Telugu display.
    kinds = [p["kind"] for p in passages]
    choices = []
    for kind in kinds:
        for opener in _OPENERS[kind]:
            for question in _FOLLOW_UPS[section["level"]]:
                choices.append(tuple(
                    opener[i].format(topic=item["topic"][code].lower()) + " " + question[i]
                    for i, code in enumerate(LANGS)
                ))
    position, mode = 0, "reviewed"
    if use_ai:
        context = (
            f"Write a two-sentence study prompt for a Grade {grade} learner. "
            f"Start from the {kinds[0]} and ask a question. "
            f"Goal: {item['objective']['en']} "
            + " ".join(section[k]["en"] for k in kinds)
        )
        try:
            from model import generate
            output = generate(context, tuple(pair[0] for pair in choices))
            if type(output) is not int or output not in range(len(choices)):
                raise ValueError("Unrecognized model output")
            position, mode = output, "model"
        except Exception as exc:
            # The optional network/runtime boundary must not block core lessons.
            # Do not expose provider URLs, internal paths or exception text.
            logging.getLogger(__name__).warning("Study prompt fallback (%s)", type(exc).__name__)
            mode = "fallback"
    return choices[position][LANGS.index(lang)], mode


def lesson(topic_id, grade, lang, level, focus="concept", use_ai=False):
    item = _check(topic_id, grade, lang, level)
    if focus not in FOCUS:
        raise ValueError("Unknown lesson focus")
    section = item["levels"][level - 1]
    first = FOCUS[focus]
    query = f"{item['topic'][lang]} {LABELS[first][lang]} {item['objective'][lang]}"
    hits = search(query, lang, topic_id, level)
    # Honour the selected starting point. Cosine similarity picks its companion.
    hits.sort(key=lambda h: h["kind"] != first)
    if len(hits) != len(LABELS) or hits[0]["kind"] != first:
        raise ValueError("Incomplete evidence for this lesson")
    guide, mode = _coaching(item, section, grade, lang, hits[:2], use_ai)
    return {
        **{key: item[key][lang] for key in ("topic", "subject", "objective", "activity")},
        **{h["kind"]: h["text"] for h in hits},
        "source": section.get("source", item["source"]).copy(), "level": level, "grade": grade,
        "mode": mode, "guide": guide, "order": [h["kind"] for h in hits],
        "citations": hits[:2],
    }


def quiz(topic_id, level, lang, seed):
    item = _check(topic_id, 6, lang, level)
    return assemble(topic_id, item["levels"][level - 1], lang, seed)


def plan(topic_id, grade, lang, level, minutes=30):
    """Build a five-part lesson with a worked example and a keyed exit ticket."""
    if type(minutes) is not int or not 10 <= minutes <= 120:
        raise ValueError("Choose 10–120 minutes")
    card = lesson(topic_id, grade, lang, level)
    section = _book()[topic_id]["levels"][level - 1]
    check = section["questions"][-1]
    options = " · ".join(o[lang] for o in check["options"])
    key = check["options"][check["answer"]][lang]
    answer = "Answer" if lang == "en" else "సమాధానం"
    exit_task = f"{check['question'][lang]} {options}\n{answer} — {key}. {check['feedback'][lang]}"
    titles = (["Warm-up", "Explain", "Model", "Guided practice", "Exit ticket"] if lang == "en"
              else ["ప్రారంభం", "వివరణ", "ఉదాహరణ", "సాధన", "ముగింపు ప్రశ్న"])
    prompts = [card["guide"], card["explanation"], card["example"], card["activity"], exit_task]
    times = [minutes // 10, minutes // 5, minutes // 5, 3 * minutes // 10]
    times.append(minutes - sum(times))
    steps = [dict(minutes=m, title=t, detail=d) for m, t, d in zip(times, titles, prompts)]
    return {"topic": card["topic"], "objective": card["objective"], "steps": steps,
            "grade": grade, "level": level, "source": card["source"]}


def connect(path=":memory:"):
    """Create one handle per browser session. Never cache this in shared resources."""
    db = sqlite3.connect(path, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("""
        CREATE TABLE IF NOT EXISTS attempts (
            seq INTEGER PRIMARY KEY,
            attempt_id TEXT UNIQUE NOT NULL,
            topic_id TEXT NOT NULL,
            grade INTEGER NOT NULL CHECK (grade BETWEEN 6 AND 8),
            level INTEGER NOT NULL CHECK (level BETWEEN 1 AND 3),
            correct INTEGER NOT NULL CHECK (correct BETWEEN 0 AND 3),
            total INTEGER NOT NULL CHECK (total = 3),
            next_level INTEGER NOT NULL CHECK (next_level BETWEEN 1 AND 3),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    return db


def level_for(db, topic_id, grade):
    _check(topic_id, grade, "en", 1)
    result = db.execute("""
        SELECT next_level FROM attempts
        WHERE topic_id = ? AND grade = ? ORDER BY seq DESC LIMIT 1
    """, (topic_id, grade)).fetchone()
    return result["next_level"] if result else grade - 5


def record(db, topic_id, grade, level, correct, total, attempt_id):
    """Apply a transparent rule once per submission, including on Streamlit reruns."""
    _check(topic_id, grade, "en", level)
    if type(total) is not int or total != 3 or type(correct) is not int or not 0 <= correct <= total:
        raise ValueError("Each practice set has three scored questions")
    if not isinstance(attempt_id, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,96}", attempt_id):
        raise ValueError("Expected a short opaque submission ID")
    change = 1 if correct == total else -1 if correct < 2 else 0
    target = max(1, min(3, level + change))
    values = (topic_id, grade, level, correct, total, target)
    with db:
        db.execute("""
            INSERT INTO attempts (attempt_id, topic_id, grade, level, correct, total, next_level)
            VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(attempt_id) DO NOTHING
        """, (attempt_id, *values))
        saved = db.execute("""
            SELECT topic_id, grade, level, correct, total, next_level
            FROM attempts WHERE attempt_id = ?
        """, (attempt_id,)).fetchone()
        if tuple(saved) != values:
            raise ValueError("This submission ID already has a different result")
    return target


def history(db):
    rows = db.execute("""
        SELECT topic_id, grade, level, correct, total, next_level, attempt_id, created_at
        FROM attempts ORDER BY seq
    """)
    return [dict(row) for row in rows]


def reset(db):
    with db:
        db.execute("DELETE FROM attempts")
