#!/usr/bin/env python3
"""Voice Assistant — Day 26 of the Daily AI & CS Mini Projects.

A small command assistant with three layers kept deliberately separate:

1. Brain (this file, standard library only): turns a text command into a
   reply + an optional action. Fully testable, no microphone needed.
2. Ears (optional): SpeechRecognition turns microphone audio into text.
3. Mouth (optional): pyttsx3 speaks the reply out loud, offline.

Because the brain never touches audio hardware, the whole assistant runs
in text mode anywhere (`--text`, `--demo`, interactive typing), and voice
mode is just a different way of feeding it the same strings. No paid API,
no account, no internet needed for any built-in command.

Commands: greetings, time, date, day, safe calculator ("calculate 12 * 7"),
jokes, notes ("note buy milk" / "show notes"), open a known website
("open youtube"), help, and exit. Unknown commands get an honest fallback
instead of a made-up answer.
"""

from __future__ import annotations

import argparse
import ast
import operator
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime

# --------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------

SITES = {
    "youtube": "https://www.youtube.com",
    "github": "https://github.com",
    "google": "https://www.google.com",
    "gmail": "https://mail.google.com",
    "wikipedia": "https://www.wikipedia.org",
    "stackoverflow": "https://stackoverflow.com",
    "stack overflow": "https://stackoverflow.com",
}

JOKES = [
    "Why do programmers prefer dark mode? Because light attracts bugs.",
    "I told my computer I needed a break, and it said: no problem, I will go to sleep.",
    "Why did the developer go broke? Because he used up all his cache.",
    "There are only 10 types of people: those who understand binary and those who do not.",
    "Why do Java developers wear glasses? Because they do not C sharp.",
]

HELP_TEXT = (
    "You can ask me: what time is it, what is the date, calculate 12 * 7, "
    "tell me a joke, note buy milk, show notes, open youtube, or say exit."
)

EXIT_WORDS = {"exit", "quit", "bye", "goodbye", "stop", "close"}


@dataclass
class Reply:
    """One assistant turn: what to say, plus an optional side action."""

    text: str
    intent: str
    action: str | None = None  # e.g. "open_url:https://..." or "exit"


@dataclass
class Assistant:
    """Stateful brain: remembers notes and rotates jokes deterministically."""

    notes: list[str] = field(default_factory=list)
    _joke_index: int = 0

    # -- public API -------------------------------------------------------

    def handle(self, command: str, now: datetime | None = None) -> Reply:
        """Turn one command string into a Reply. `now` is injectable for tests."""
        now = now or datetime.now()
        text = _normalise(command)

        if not text:
            return Reply("I did not catch that. " + HELP_TEXT, "empty")
        if text in EXIT_WORDS or text.startswith(("exit ", "quit ")):
            return Reply("Goodbye! Have a great day.", "exit", action="exit")
        if _has(text, "help", "what can you do", "commands"):
            return Reply(HELP_TEXT, "help")
        if _has(text, "your name", "who are you"):
            return Reply("I am your voice assistant, built on Day 26 of the mini projects.", "name")
        if _has(text, "thank"):
            return Reply("You are welcome!", "thanks")
        if _has(text, "joke", "make me laugh"):
            joke = JOKES[self._joke_index % len(JOKES)]
            self._joke_index += 1
            return Reply(joke, "joke")
        if _has(text, "time"):
            return Reply(f"The time is {now.strftime('%I:%M %p').lstrip('0')}.", "time")
        if _has(text, "date", "today"):
            return Reply(f"Today is {now.strftime('%A, %d %B %Y')}.", "date")
        if _has(text, "day is it", "what day"):
            return Reply(f"It is {now.strftime('%A')}.", "day")

        note = _match_note(text)
        if note is not None:
            if note:
                self.notes.append(note)
                return Reply(f"Noted: {note}", "note_add")
            return Reply("What should I note down?", "note_add")
        if _has(text, "show notes", "my notes", "list notes", "read notes"):
            if not self.notes:
                return Reply("You have no notes yet. Say 'note' followed by your note.", "note_list")
            listed = "; ".join(f"{i}. {n}" for i, n in enumerate(self.notes, 1))
            return Reply(f"Your notes: {listed}", "note_list")
        if _has(text, "clear notes", "delete notes"):
            count = len(self.notes)
            self.notes.clear()
            return Reply(f"Cleared {count} note(s).", "note_clear")

        site = _match_open(text)
        if site is not None:
            name, url = site
            return Reply(f"Opening {name}.", "open", action=f"open_url:{url}")

        calc = _match_calculation(text)
        if calc is not None:
            expr, result = calc
            if result is None:
                return Reply("I could not calculate that. Try something like: calculate 12 * 7.", "calculate")
            return Reply(f"{expr} = {_fmt_number(result)}", "calculate")

        if _has(text, "hello", "hi", "hey", "salam", "assalam"):
            return Reply("Hello! " + HELP_TEXT, "greeting")

        return Reply(
            "I do not know how to do that yet. " + HELP_TEXT, "unknown"
        )


# --------------------------------------------------------------------------
# Command parsing helpers
# --------------------------------------------------------------------------

def _normalise(command: str) -> str:
    text = command.strip().lower()
    text = re.sub(r"[!?.,]+$", "", text)          # trailing punctuation
    text = re.sub(r"^(please|hey assistant|assistant)[ ,]+", "", text)
    return re.sub(r"\s+", " ", text).strip()


def _has(text: str, *phrases: str) -> bool:
    return any(re.search(rf"\b{re.escape(p)}\b", text) for p in phrases)


def _match_note(text: str) -> str | None:
    """'note buy milk' / 'remember to call ali' -> the note text ('' if empty)."""
    for prefix in ("note ", "remember to ", "remember ", "add note "):
        if text.startswith(prefix):
            return text[len(prefix):].strip()
    if text in ("note", "remember"):
        return ""
    return None


def _match_open(text: str) -> tuple[str, str] | None:
    """'open youtube' -> ('youtube', url). Unknown sites return None."""
    match = re.match(r"^(?:open|go to|launch)\s+(.+)$", text)
    if not match:
        return None
    name = match.group(1).strip()
    if name in SITES:
        return name, SITES[name]
    return None


# --------------------------------------------------------------------------
# Safe calculator: evaluate an arithmetic AST, never eval() user text.
# --------------------------------------------------------------------------

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

_WORD_OPS = [
    (r"\bplus\b", "+"), (r"\bminus\b", "-"),
    (r"\btimes\b", "*"), (r"\bmultiplied by\b", "*"),
    (r"\bdivided by\b", "/"), (r"\bover\b", "/"),
    (r"\bto the power of\b", "**"),
]


def _match_calculation(text: str) -> tuple[str, float | None] | None:
    match = re.match(r"^(?:calculate|compute|what is|what's|solve)\s+(.+)$", text)
    expr = match.group(1) if match else text
    for pattern, symbol in _WORD_OPS:
        expr = re.sub(pattern, symbol, expr)
    expr = expr.replace("x", "*").replace("^", "**").strip()
    # Only treat it as maths if it is purely digits/operators/parentheses
    # and contains at least one operator between numbers.
    if not re.fullmatch(r"[0-9+\-*/(). %]+", expr) or not re.search(r"\d\s*(?:\*\*|[-+*/%])\s*\(?\d", expr):
        return None if not match else (expr, None)
    try:
        return expr, _eval_ast(ast.parse(expr, mode="eval").body)
    except (ValueError, ZeroDivisionError, OverflowError, SyntaxError):
        return expr, None


def _eval_ast(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left, right = _eval_ast(node.left), _eval_ast(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("exponent too large")
        return _OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_ast(node.operand))
    raise ValueError(f"unsupported expression: {ast.dump(node)}")


def _fmt_number(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else f"{value:g}"


# --------------------------------------------------------------------------
# Optional voice layers (lazy imports: missing libraries never break text mode)
# --------------------------------------------------------------------------

def speak(text: str) -> bool:
    """Speak via pyttsx3 if installed. Returns False when unavailable."""
    try:
        import pyttsx3  # type: ignore
    except ImportError:
        return False
    engine = pyttsx3.init()
    engine.say(text)
    engine.runAndWait()
    return True


def listen(timeout: int = 5) -> str | None:
    """Listen via SpeechRecognition if installed; None when unavailable/unclear."""
    try:
        import speech_recognition as sr  # type: ignore
    except ImportError:
        return None
    recogniser = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            audio = recogniser.listen(source, timeout=timeout)
        return recogniser.recognize_google(audio)
    except Exception:
        return None


def voice_available() -> dict[str, bool]:
    """Report which optional voice pieces are installed, without importing audio."""
    import importlib.util

    return {
        "speech_recognition": importlib.util.find_spec("speech_recognition") is not None,
        "pyttsx3": importlib.util.find_spec("pyttsx3") is not None,
    }


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

DEMO_COMMANDS = [
    "hello",
    "what time is it",
    "what is the date",
    "calculate 12 * 7",
    "what is 100 divided by 4",
    "tell me a joke",
    "note buy milk",
    "note call the bank",
    "show notes",
    "open github",
    "open some-unknown-site",
    "sing me a song",
    "exit",
]


def run_demo(assistant: Assistant | None = None) -> list[tuple[str, Reply]]:
    assistant = assistant or Assistant()
    turns = []
    for command in DEMO_COMMANDS:
        reply = assistant.handle(command)
        turns.append((command, reply))
        print(f"You: {command}\nAssistant: {reply.text}")
        if reply.action:
            print(f"  [action: {reply.action}]")
    return turns


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Voice Assistant (Day 26)")
    parser.add_argument("--demo", action="store_true", help="run scripted demo commands")
    parser.add_argument("--text", help="handle a single text command and exit")
    parser.add_argument("--voice", action="store_true", help="microphone + speaker mode (needs optional libs)")
    parser.add_argument("--check-voice", action="store_true", help="report optional voice library status")
    args = parser.parse_args(argv)

    assistant = Assistant()

    if args.check_voice:
        status = voice_available()
        for name, ok in status.items():
            print(f"{name}: {'installed' if ok else 'not installed'}")
        if not all(status.values()):
            print("Text mode works without them. For voice: pip install -r requirements-voice.txt")
        return 0

    if args.demo:
        run_demo(assistant)
        return 0

    if args.text:
        reply = assistant.handle(args.text)
        print(reply.text)
        return 0

    if args.voice:
        status = voice_available()
        if not status["speech_recognition"]:
            print("SpeechRecognition is not installed. Run: pip install -r requirements-voice.txt")
            print("Falling back to text mode — type 'exit' to quit.")
        else:
            print("Listening... say 'exit' to stop.")
            while True:
                heard = listen()
                if not heard:
                    print("Did not catch that, try again.")
                    continue
                print(f"You: {heard}")
                reply = assistant.handle(heard)
                print(f"Assistant: {reply.text}")
                speak(reply.text)
                if reply.action == "exit":
                    return 0
                if reply.action and reply.action.startswith("open_url:"):
                    import webbrowser
                    webbrowser.open(reply.action.split(":", 1)[1])

    print("Voice Assistant — type a command ('help' for options, 'exit' to quit).")
    while True:
        try:
            command = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        reply = assistant.handle(command)
        print(f"Assistant: {reply.text}")
        if reply.action == "exit":
            return 0
        if reply.action and reply.action.startswith("open_url:"):
            import webbrowser
            webbrowser.open(reply.action.split(":", 1)[1])


if __name__ == "__main__":
    sys.exit(main())
