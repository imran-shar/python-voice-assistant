#!/usr/bin/env python3
"""Tests for the Day 26 Voice Assistant brain (no microphone needed)."""

import unittest
from datetime import datetime

from assistant import Assistant, JOKES, SITES, run_demo, voice_available

NOW = datetime(2026, 12, 14, 10, 45)  # Monday


class TestGreetingsAndMeta(unittest.TestCase):
    def setUp(self):
        self.a = Assistant()

    def test_hello(self):
        self.assertEqual(self.a.handle("hello").intent, "greeting")

    def test_hello_with_punctuation_and_case(self):
        self.assertEqual(self.a.handle("Hello!").intent, "greeting")

    def test_salam(self):
        self.assertEqual(self.a.handle("salam").intent, "greeting")

    def test_help_lists_commands(self):
        reply = self.a.handle("what can you do")
        self.assertEqual(reply.intent, "help")
        self.assertIn("calculate", reply.text)

    def test_name(self):
        self.assertEqual(self.a.handle("who are you").intent, "name")

    def test_thanks(self):
        self.assertEqual(self.a.handle("thank you").intent, "thanks")

    def test_empty_command(self):
        self.assertEqual(self.a.handle("   ").intent, "empty")

    def test_unknown_is_honest_fallback(self):
        reply = self.a.handle("sing me a song")
        self.assertEqual(reply.intent, "unknown")
        self.assertIn("do not know", reply.text)

    def test_exit_action(self):
        reply = self.a.handle("bye")
        self.assertEqual(reply.intent, "exit")
        self.assertEqual(reply.action, "exit")


class TestTimeAndDate(unittest.TestCase):
    def setUp(self):
        self.a = Assistant()

    def test_time_uses_injected_clock(self):
        reply = self.a.handle("what time is it", now=NOW)
        self.assertEqual(reply.intent, "time")
        self.assertIn("10:45 AM", reply.text)

    def test_date_uses_injected_clock(self):
        reply = self.a.handle("what is the date", now=NOW)
        self.assertEqual(reply.intent, "date")
        self.assertIn("Monday, 14 December 2026", reply.text)

    def test_day(self):
        reply = self.a.handle("what day is it", now=NOW)
        self.assertEqual(reply.intent, "day")
        self.assertIn("Monday", reply.text)


class TestCalculator(unittest.TestCase):
    def setUp(self):
        self.a = Assistant()

    def test_multiply(self):
        self.assertIn("12 * 7 = 84", self.a.handle("calculate 12 * 7").text)

    def test_word_operators(self):
        self.assertIn("= 25", self.a.handle("what is 100 divided by 4").text)
        self.assertIn("= 15", self.a.handle("calculate 10 plus 5").text)
        self.assertIn("= 42", self.a.handle("calculate 6 times 7").text)

    def test_parentheses_and_precedence(self):
        self.assertIn("= 20", self.a.handle("calculate (2 + 3) * 4").text)
        self.assertIn("= 14", self.a.handle("calculate 2 + 3 * 4").text)

    def test_decimal_result(self):
        self.assertIn("= 2.5", self.a.handle("calculate 5 / 2").text)

    def test_power(self):
        self.assertIn("= 1024", self.a.handle("calculate 2 ^ 10").text)

    def test_divide_by_zero_is_graceful(self):
        reply = self.a.handle("calculate 5 / 0")
        self.assertEqual(reply.intent, "calculate")
        self.assertIn("could not calculate", reply.text)

    def test_code_injection_is_not_executed(self):
        # The AST evaluator only allows numbers and arithmetic operators.
        reply = self.a.handle("calculate __import__('os').system('echo hacked')")
        self.assertNotIn("hacked", reply.text)
        self.assertEqual(reply.intent, "calculate")

    def test_huge_exponent_rejected(self):
        reply = self.a.handle("calculate 9 ^ 9999")
        self.assertIn("could not calculate", reply.text)


class TestNotes(unittest.TestCase):
    def test_add_and_list_notes(self):
        a = Assistant()
        self.assertEqual(a.handle("note buy milk").intent, "note_add")
        a.handle("remember to call ali")
        reply = a.handle("show notes")
        self.assertIn("buy milk", reply.text)
        self.assertIn("call ali", reply.text)

    def test_empty_note_asks_what(self):
        self.assertIn("What should I note", Assistant().handle("note").text)

    def test_no_notes_yet(self):
        self.assertIn("no notes yet", Assistant().handle("show notes").text)

    def test_clear_notes(self):
        a = Assistant()
        a.handle("note one")
        reply = a.handle("clear notes")
        self.assertIn("Cleared 1", reply.text)
        self.assertEqual(a.notes, [])


class TestOpenAndJokes(unittest.TestCase):
    def setUp(self):
        self.a = Assistant()

    def test_open_known_site_gives_action_not_side_effect(self):
        reply = self.a.handle("open github")
        self.assertEqual(reply.intent, "open")
        self.assertEqual(reply.action, f"open_url:{SITES['github']}")

    def test_open_unknown_site_falls_back(self):
        self.assertEqual(self.a.handle("open some-unknown-site").intent, "unknown")

    def test_jokes_rotate_without_repeating(self):
        jokes = [self.a.handle("tell me a joke").text for _ in range(len(JOKES))]
        self.assertEqual(len(set(jokes)), len(JOKES))

    def test_please_prefix_is_stripped(self):
        self.assertEqual(self.a.handle("please open youtube").intent, "open")


class TestDemoAndVoiceStatus(unittest.TestCase):
    def test_demo_runs_all_commands_and_ends_with_exit(self):
        turns = run_demo()
        self.assertEqual(len(turns), 13)
        self.assertEqual(turns[-1][1].intent, "exit")

    def test_demo_notes_are_remembered(self):
        turns = dict(run_demo())
        self.assertIn("buy milk", turns["show notes"].text)

    def test_voice_available_reports_both_libraries(self):
        status = voice_available()
        self.assertEqual(set(status), {"speech_recognition", "pyttsx3"})
        self.assertTrue(all(isinstance(v, bool) for v in status.values()))


if __name__ == "__main__":
    unittest.main()
