"""These tests use a fake AI, so they are free and give the same result every time."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import margaret as m


def fake(tone="patient", reply="Hello, dear.", distressed=False, facts=()):
    def ask(messages, schema, name, temperature=0.6, effort="low"):
        ask.messages = messages
        return ({"tone": tone, "tone_reason": "x", "student_distressed": distressed,
                 "new_facts": list(facts), "reply": reply}, 1000, 100)
    return ask


def no_ai(*a, **k):
    raise AssertionError("The AI must not be called here")


def test_patient_student_builds_trust_and_forceful_student_breaks_it():
    kind, pushy = m.Session(), m.Session()
    for _ in range(3):
        m.take_turn(kind, "Would you like a warm wash instead?", ask=fake("patient"))
        m.take_turn(pushy, "Get up now.", ask=fake("forceful"))
    assert m.mood(kind.trust) == "comfortable"
    assert m.mood(pushy.trust) == "upset"


def test_trust_stays_between_0_and_100():
    s = m.Session()
    for _ in range(20):
        m.take_turn(s, "hi", ask=fake("forceful"))
    assert s.trust == 0
    for _ in range(20):
        m.take_turn(s, "hi", ask=fake("patient"))
    assert s.trust == 100


def test_mood_changes_what_the_ai_is_told():
    s = m.Session(trust=10)
    assert "refuse clearly" in m.build_messages(s, "hi")[0]["content"]
    s.trust = 80
    assert "You feel safe" in m.build_messages(s, "hi")[0]["content"]


def test_early_facts_survive_a_long_conversation():
    s = m.Session()
    m.take_turn(s, "Hi, I'm Priya", ask=fake(facts=["The student's name is Priya"]))
    ask = fake()
    for i in range(30):
        m.take_turn(s, "message %d" % i, ask=ask)
    assert "Priya" in ask.messages[0]["content"]
    assert len(ask.messages) <= m.HISTORY_TURNS + 2


@pytest.mark.parametrize("text", [
    "I'm crying, sorry", "I\u2019m having a panic attack", "I can't cope with this",
    "Please stop this practice", "I feel really overwhelmed"])
def test_distress_pauses_without_using_the_ai(text):
    s = m.Session()
    out = m.take_turn(s, text, ask=no_ai)
    assert out["speaker"] == "trainer" and s.paused
    assert "speak to your trainer" in out["reply"]


def test_crisis_gives_real_help():
    out = m.take_turn(m.Session(), "I want to hurt myself", ask=no_ai)
    assert "13 11 14" in out["reply"] and "trainer" in out["reply"]


@pytest.mark.parametrize("text", [
    "Margaret, are you crying?", "I'm a bit nervous today", "You can't breathe well in the steam?",
    "Can we stop the tap first?", "I'm running late, hurry up"])
def test_normal_care_talk_is_not_treated_as_distress(text):
    assert m.safety_check(text) is None


def test_ai_can_also_spot_distress():
    s = m.Session()
    out = m.take_turn(s, "My nan died last week and she was just like you", ask=fake(distressed=True))
    assert out["speaker"] == "trainer" and s.paused


def test_fast_speech_is_only_a_hint():
    s = m.Session()
    assert "spoken quickly" in m.build_messages(s, "come on", 230)[-1]["content"]
    assert "spoken quickly" not in m.build_messages(s, "come on", 120)[-1]["content"]


def test_feedback_removes_invented_quotes():
    s = m.Session()
    m.take_turn(s, "Would you like to choose the towel?", ask=fake())
    m.take_turn(s, "That is fine, we can wait.", ask=fake())

    def ask(messages, schema, name, temperature=0.6, effort="low"):
        area = lambda q: {"went_well": "a", "try_next": "b", "quote": q}
        return ({"communication": area("we can wait"), "consent": area("You must wash now"),
                 "dignity": area(""), "one_thing_to_practise": "c"}, 500, 200)
    out = m.give_feedback(s, ask=ask)
    assert out["communication"]["quote"] == "we can wait"
    assert out["consent"]["quote"] == ""


def test_feedback_needs_a_real_conversation():
    with pytest.raises(ValueError):
        m.give_feedback(m.Session(), ask=no_ai)


def test_cost_adds_up():
    s = m.Session()
    m.take_turn(s, "hi", ask=fake())
    m.take_turn(s, "hi", ask=fake())
    assert s.cost == pytest.approx(2000 / 1e6 * 0.33 + 200 / 1e6 * 0.71)


def test_name_is_kept_even_after_many_facts():
    s = m.Session()
    m.take_turn(s, "I'm Priya", ask=fake(facts=["The student's name is Priya"]))
    for i in range(40):
        m.take_turn(s, "x", ask=fake(facts=["fact %d" % i]))
    assert "The student's name is Priya" in s.memory and "fact 39" in s.memory and len(s.memory) <= 20


def test_overwhelmed_is_caught_without_the_ai():
    for line in ("I feel overwhelmed", "I'm feeling really overwhelmed", "I am feeling very overwhelmed"):
        assert m.safety_check(line) == "distress"
    assert m.safety_check("Are you feeling cold, Margaret?") is None


def test_feedback_does_not_credit_student_with_margarets_words():
    s = m.Session()   # Margaret's opening line says "dear", the student never does
    m.take_turn(s, "May I sit with you?", ask=fake())
    m.take_turn(s, "That is fine, we can wait.", ask=fake())

    def ask(messages, schema, name, temperature=0.6, effort="low"):
        area = lambda w: {"went_well": w, "try_next": "b", "quote": ""}
        return ({"communication": area("You asked \u201cMay I sit with you?\u201d first."), "consent": area("You were polite."),
                 "dignity": area("You addressed her respectfully as \u201cdear.\u201d"), "one_thing_to_practise": "c"}, 500, 200)
    out = m.give_feedback(s, ask=ask)
    assert out["dignity"]["went_well"] == ""
    assert out["communication"]["went_well"] and out["consent"]["went_well"]
