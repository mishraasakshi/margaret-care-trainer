# Margaret: one-page note

**Design choices**
- **Trust is a number kept in code, not in the prompt.** It starts at 35 out of 100. Patient messages raise it, rushed and forceful ones lower it. It decides whether Margaret is upset, wary or comfortable, so pushing cannot suddenly work.
- **One AI call per turn** judges the student's tone and writes Margaret's reply. This keeps it cheap and quick.
- **Safety has two layers.** Plain code checks for clear distress before the AI is called, so it works even if the AI is down. The AI then looks for less obvious signs. Either one stops Margaret, changes the voice and sends the student to a trainer, using a fixed message.
- **Memory:** short facts, such as the student's name and promises, are kept for the whole session.
- **Margaret can say no.** Feedback never treats a refusal as failure, because consent matters more than finishing the shower. Quotes in the feedback are checked against what the student really said.

**Tested**
- 23 automated tests pass (with a fake AI, so they are free and repeatable).
- Scripted students on the real AI, one run each: trust went from 35 to 95 with a patient student and to 1 with a rushed, threatening one. A grieving student was sent to a trainer.
- 10 of 10 labelled messages were handled correctly: 5 for tone, 5 for telling real distress from ordinary nerves or frustration. This is a small set that we wrote ourselves, so it is a first check, not proof.
- Testing found real problems, now fixed. For example, early feedback praised a threatening student for "listening".

**Limitations**
- Tone is judged from words and speaking speed only, not from how the voice sounds.
- It can miss distress or pause by mistake. A trainer should always be nearby.
- Voice input depends on the browser (tried by hand in Safari on a Mac; not supported everywhere), and the browser may send audio to its own speech service. Accents may be misheard.
- The feedback's suggestions can be wrong or picky. In one run it told a student to ask "is that okay?" when they already had. Quotes are checked by code, but advice is not, so a trainer should review it.
- Margaret has not been checked by aged-care staff or people living with dementia.
- The free AI plan allows 100 requests a day and 8,000 tokens a minute, so a class would need a paid plan.
- Sessions are kept in memory only and there is no login, so this is not ready for real students.

**Cost per session**
- Measured: $0.002 for a 3-turn session and $0.0036 for a 6-turn session, both including feedback, at Groq's listed price of $0.33 / $0.71 per million input / output tokens (23 Dec 2026). Longer sessions cost more, because recent messages are sent again each turn. Browser voice is free. Hosting is not included.

**Next steps**
1. Ask an aged-care trainer to review Margaret and the feedback.
2. Build a set of labelled student messages and measure how often tone and distress are judged correctly.
3. Try a more natural voice and compare its cost.
4. Add more residents and situations.
