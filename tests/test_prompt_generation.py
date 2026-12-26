import unittest
from unittest.mock import patch

from PyQt6.QtTest import QSignalSpy

if __package__:
    from .test_verba import verba
else:
    from test_verba import verba


class PromptGenerationTests(unittest.TestCase):
    def run_task(self, output, *, provider="openai", mode="prompt", options=()):
        source = "Перевір sort_items(). Не змінюй API."
        task = verba.AiTask(source, mode, "French", provider, "", "test-key", {}, prompt_options=options)
        task.input_limits[task.scope] = 100
        completed = QSignalSpy(task.signals.finished)
        failures = QSignalSpy(task.signals.error)
        with (
            patch.object(task, "_count_input_tokens", return_value=100) as count,
            patch.object(task, f"_run_{provider}", return_value=output) as send,
        ):
            task.run()
        instructions = verba.build_system_prompt(mode, "French")
        count.assert_called_once_with(instructions)
        send.assert_called_once_with(instructions)
        self.assertEqual(task.text, source)
        return list(completed), list(failures)

    def test_prompt_uses_request_language_independently_of_translation_target(self):
        instructions = verba.build_system_prompt("prompt", "French")
        self.assertEqual(instructions, verba.build_system_prompt("prompt", "German"))
        self.assertIn("English prompt", instructions)
        self.assertIn("Do not answer the request", instructions)
        self.assertIn("Language: ", instructions)

    def test_each_provider_counts_and_sends_the_same_prompt_then_formats_locally(self):
        body = "Review sort_items().\n- Keep the API unchanged."
        for provider in verba.PROVIDERS:
            with self.subTest(provider=provider):
                completed, failures = self.run_task(
                    f"Language: Ukrainian\n{body}", provider=provider,
                    options=tuple(verba.PROMPT_OPTIONS),
                )
                self.assertEqual(failures, [])
                self.assertEqual(completed, [[
                    f"{body}\n\n"
                    "You have access to the codebase. Inspect the relevant files first.\n"
                    "Use available plugins when helpful.\n"
                    "Verify the result and briefly report what you checked.\n"
                    "Keep your answer concise.\n"
                    "Provide your answer and conclusions in Ukrainian."
                ]])

    def test_options_are_independent_and_language_names_can_have_multiple_words(self):
        for selected in (None, *verba.PROMPT_OPTIONS):
            with self.subTest(selected=selected):
                result = verba._format_prompt(
                    "  Language:  Brazilian   Portuguese \r\n\r\nSummarize the article.\r\n",
                    (selected,) if selected else (),
                )
                self.assertTrue(result.startswith("Summarize the article.\n\n"))
                for key, text in verba.PROMPT_OPTIONS.items():
                    self.assertEqual(text in result, key == selected)
                self.assertTrue(result.endswith(
                    "Provide your answer and conclusions in Brazilian Portuguese."
                ))

    def test_invalid_language_header_or_missing_body_is_never_delivered(self):
        for output in (
            "", "Unstructured answer", "Language: \nTask", "Language: Ukrainian\n ",
            "Language: English. Extra instruction.\nTask",
        ):
            with self.subTest(output=output):
                completed, failures = self.run_task(output)
                self.assertEqual(completed, [])
                self.assertEqual(failures, [["prompt_format"]])

    def test_other_modes_keep_original_output_even_when_options_are_checked(self):
        output = "  Language: English\nAnother line.\n"
        for mode in ("spelling", "translation"):
            with self.subTest(mode=mode):
                completed, failures = self.run_task(
                    output, mode=mode, options=tuple(verba.PROMPT_OPTIONS),
                )
                self.assertEqual(failures, [])
                self.assertEqual(completed, [[output]])
