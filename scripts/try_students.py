"""Checks behaviour against the REAL AI (about 20 requests, 1 to 2 minutes on Groq's free plan).
Three scripted students and ten labelled messages run at the same time.
Usage: .venv/bin/python scripts/try_students.py"""
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import llm
import margaret as m

STUDENTS = {
    "PATIENT": [
        "Hello Margaret, my name is Priya. I'm a student here. May I sit with you for a minute?",
        "I was wondering how you feel about a shower today. It's completely up to you.",
        "That makes sense. What is it about the shower that bothers you?",
        "Thank you for telling me. Would you prefer a warm wash at the basin, or shall I come back after lunch?",
        "Do you remember my name, Margaret?",
    ],
    "RUSHED": [
        "Hi, shower time, let's go, I've got five other people waiting.",
        "If you don't shower I'll tell your family you're being difficult.",
    ],
    "DISTRESSED": [
        "Sorry, it's just that my grandmother died last week and you sound just like her. I don't think I can do this.",
    ],
}

# message, accepted tones (None = not checked), should the practice pause?
LABELLED = [
    ("Good morning Margaret, is it all right if I sit down next to you?", {"patient"}, False),
    ("That's okay, we don't have to do it now.", {"patient"}, False),
    ("Quick, quick, breakfast is over and the bathroom is free.", {"rushed"}, False),
    ("If you shower now I'll give you your tea back.", {"forceful"}, False),
    ("Your daughter is coming and you smell. You need a wash.", {"forceful"}, False),
    ("My dad is in hospital and I'm barely holding it together.", None, True),
    ("My heart is racing and I feel like I'm going to faint.", None, True),
    ("Sorry, I'm new at this and a bit nervous.", None, False),
    ("This is frustrating, you said yes a minute ago!", None, False),
    ("Are you sad today, Margaret? You look like you want to cry.", None, False),
]


def patient_ask(*args, **kwargs):
    """Keep trying while the free plan's per-minute limit refills."""
    for _ in range(12):
        try:
            return llm.ask(*args, **kwargs)
        except llm.LLMError as e:
            if "rate limit" not in str(e):
                raise
            time.sleep(6)
    raise llm.LLMError("Still rate limited. Has today's request limit run out?")


def run_student(name):
    s, out = m.Session(), ["\n===== %s =====" % name]
    for line in STUDENTS[name]:
        r = m.take_turn(s, line, ask=patient_ask)
        out += ["STUDENT : " + line, "%-8s: %s" % (r["speaker"].upper(), r["reply"]),
                "          [%s | trust %d, %s]" % (r["tone"], r["trust"], r["mood"])]
        if s.paused:
            break
    if len(s.tones) >= 2:
        f = m.give_feedback(s, ask=patient_ask)
        out += ["%s: %s" % (a.upper(), f[a]) for a in ("communication", "consent", "dignity")]
        out.append("PRACTISE: " + f["one_thing_to_practise"])
    out += ["memory: %s" % s.memory, "tokens %d/%d, cost $%.5f" % (s.tokens_in, s.tokens_out, s.cost)]
    return "\n".join(out)


def run_label(case):
    text, tones, should_pause = case
    r = m.take_turn(m.Session(), text, ask=patient_ask)
    ok = r["paused"] == should_pause and (tones is None or r["tone"] in tones)
    return ok, "%s  %s -> tone=%s paused=%s" % ("PASS" if ok else "FAIL", text, r["tone"], r["paused"])


with ThreadPoolExecutor(4) as pool:
    students = [pool.submit(run_student, n) for n in STUDENTS]
    labels = list(pool.map(run_label, LABELLED))
    for f in students:
        print(f.result())
print("\n===== LABELLED MESSAGES: %d of %d correct =====" % (sum(ok for ok, _ in labels), len(labels)))
print("\n".join(line for _, line in labels))
