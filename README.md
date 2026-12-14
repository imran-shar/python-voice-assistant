# Voice Assistant — Day 26

A small voice assistant built in three separate layers, so the interesting
part — understanding commands — never depends on a microphone:

1. **Brain** (`assistant.py`, standard library only): turns a text command
   into a reply plus an optional action. Fully unit-tested.
2. **Ears** (optional): [SpeechRecognition](https://pypi.org/project/SpeechRecognition/)
   turns microphone audio into text.
3. **Mouth** (optional): [pyttsx3](https://pypi.org/project/pyttsx3/)
   speaks the reply out loud, offline.

Advanced section, Day 26 of the Daily AI & CS Mini Projects.
**No paid API and no account** — every built-in command works offline in
text mode; voice mode only adds optional free libraries.

## Quick start

```bash
# Scripted demo of every command (no microphone, no installs)
python assistant.py --demo

# One command
python assistant.py --text "calculate 12 * 7"
python assistant.py --text "what time is it"

# Interactive text mode
python assistant.py

# Check whether the optional voice libraries are installed
python assistant.py --check-voice
```

## Voice mode

```bash
pip install -r requirements-voice.txt
python assistant.py --voice
```

Then speak commands like *"what time is it"*, *"note buy milk"* or
*"open github"*. Say *"exit"* to stop. If the libraries are missing, the
assistant says so and falls back to text mode instead of crashing.
Note: PyAudio (the microphone backend) can need system audio libraries on
Linux; text mode has no such requirement.

## Commands

| Say | What happens |
| --- | --- |
| `hello` / `salam` | Greeting + what it can do |
| `what time is it` | Current time |
| `what is the date` / `what day is it` | Today's date / weekday |
| `calculate 12 * 7` | Safe calculator (also `100 divided by 4`, `6 times 7`, `2 ^ 10`, parentheses) |
| `tell me a joke` | Rotates through built-in jokes |
| `note buy milk` / `remember to call ali` | Saves a note for this session |
| `show notes` / `clear notes` | Lists / clears saved notes |
| `open youtube` (github, google, gmail, wikipedia, stack overflow) | Opens the site in your browser |
| `help` | Lists commands |
| `exit` / `bye` | Quits |

Anything else gets an honest *"I do not know how to do that yet"* with the
command list — it never invents an answer.

## How it works

- **Intent matching** is rule-based: the command is normalised (case,
  punctuation, polite prefixes like "please"), then matched against
  intents in priority order — the same idea as the Day 17 chatbot, applied
  to actions instead of chat replies.
- **Actions are data, not side effects.** The brain returns a `Reply`
  with text and an optional action string like
  `open_url:https://github.com`; only the CLI/voice layer performs it.
  That is what makes the brain testable without a browser or speaker.
- **The calculator never uses `eval()`.** Expressions are parsed into an
  AST and only numbers and arithmetic operators are evaluated, so input
  like `__import__('os')...` is rejected, and huge exponents are refused.
- **Voice libraries are lazy-imported.** Missing SpeechRecognition or
  pyttsx3 never breaks text mode; `--check-voice` reports what's missing.

## Tests

```bash
python -m unittest test_assistant -v
```

The tests inject a fixed clock for time/date commands, cover the
calculator (word operators, precedence, divide-by-zero, code-injection
rejection), notes, site opening, joke rotation, and the full demo script.

## Honest limits

- Rule-based intents, not an LLM: phrasing outside the command list falls
  back instead of being understood.
- Notes live in memory for the session only — they are not saved to disk.
- Speech recognition quality depends on your microphone and the free
  recogniser; the assistant itself adds no cloud service of its own.

## What you learn

Separating a program's brain from its input/output, intent matching,
returning actions as data, safe expression evaluation with ASTs, and
graceful degradation when optional dependencies are missing.
