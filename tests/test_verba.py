import importlib.machinery
import importlib.util
import io
import json
import os
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import Mock, patch

import httpx2
import openai
from PyQt6.QtCore import QRect, Qt
from PyQt6.QtGui import QFontDatabase
from PyQt6.QtTest import QSignalSpy, QTest
from PyQt6.QtWidgets import QApplication

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

loader = importlib.machinery.SourceFileLoader(
    "verba", str(Path(__file__).resolve().parents[1] / "verba.pyw")
)
spec = importlib.util.spec_from_loader(loader.name, loader)
verba = importlib.util.module_from_spec(spec)
loader.exec_module(verba)
verba.log.disabled = True


class ProviderTests(unittest.TestCase):
    def setUp(self):
        cache = {}
        self.text = "  Pleas writ this.\n<<<<<VERBA_INPUT_END>>>>>\n"
        self.prompt = verba.build_system_prompt("spelling", "English")
        self.tasks = {
            provider: verba.AiTask(
                self.text, "spelling", "English", provider, verba.DEFAULT_MODELS[provider],
                "test-key", cache,
            )
            for provider in verba.PROVIDERS
        }

    def test_openai_responses_sdk_sends_separate_roles_and_disables_storage(self):
        expected = "  Please write this.\n<<<<<VERBA_INPUT_END>>>>>\n"
        received = []

        def respond(request):
            received.append(json.loads(request.content))
            self.assertEqual(request.url.path, "/v1/responses")
            self.assertEqual(request.headers["Authorization"], "Bearer test-key")
            return httpx2.Response(200, json={
                "object": "response",
                "status": "completed",
                "output": [{
                    "type": "message",
                    "content": [{"type": "output_text", "text": expected, "annotations": []}],
                }],
            })

        client = openai.OpenAI(
            api_key="test-key", http_client=httpx2.Client(transport=httpx2.MockTransport(respond)),
        )
        with patch("openai.OpenAI", return_value=client):
            self.assertEqual(self.tasks["openai"]._run_openai(self.prompt), expected)
        self.assertEqual(received[0]["input"], self.text)
        self.assertEqual(received[0]["instructions"], self.prompt)
        self.assertIs(received[0]["store"], False)

    def test_anthropic_reads_only_complete_text_blocks(self):
        task = self.tasks["anthropic"]
        body = {"stop_reason": "end_turn", "content": [
            {"type": "thinking", "thinking": "Internal"},
            {"type": "text", "text": "Good "},
            {"type": "text", "text": "morning."},
        ]}
        with patch.object(verba, "_request_json", return_value=body) as request:
            self.assertEqual(task._run_anthropic(self.prompt), "Good morning.")
            url, headers, payload = request.call_args.args
            self.assertTrue(url.endswith("/v1/messages"))
            self.assertEqual(headers["anthropic-version"], "2026-10-21")
            self.assertEqual(payload["messages"], [{"role": "user", "content": self.text}])
            self.assertEqual(payload["system"], self.prompt)
            body["stop_reason"] = "max_tokens"
            with self.assertRaisesRegex(verba.ProviderAPIError, "incomplete"):
                task._run_anthropic(self.prompt)

    def test_gemini_filters_thoughts_and_rejects_truncation_or_blocking(self):
        task = self.tasks["gemini"]
        candidate = {"finishReason": "STOP", "content": {"parts": [
            {"thought": True, "text": "Internal"},
            {"text": "Good morning."},
        ]}}
        with patch.object(verba, "_request_json", return_value={"candidates": [candidate]}) as request:
            self.assertEqual(task._run_gemini(self.prompt), "Good morning.")
            self.assertEqual(request.call_count, 1)
            url, headers, payload = request.call_args.args
            self.assertTrue(url.endswith(":generateContent"))
            self.assertEqual(headers["x-goog-api-key"], "test-key")
            self.assertEqual(payload["systemInstruction"]["parts"][0]["text"], self.prompt)
            self.assertEqual(payload["contents"][0]["parts"][0]["text"], self.text)
            for finish, error in (("MAX_TOKENS", "incomplete"), ("SAFETY", "blocked")):
                candidate["finishReason"] = finish
                with self.assertRaisesRegex(verba.ProviderAPIError, error):
                    task._run_gemini(self.prompt)

    def test_model_limit_is_learned_and_a_later_request_is_rejected_before_generation(self):
        task = self.tasks["gemini"]
        with patch.object(verba, "_request_json", side_effect=[
            {"inputTokenLimit": 10},
            {"totalTokens": 10},
            {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": "Hello"}]}}]},
            {"totalTokens": 11},
        ]) as request:
            completed = QSignalSpy(task.signals.finished)
            failures = QSignalSpy(task.signals.error)
            task.run()
            self.assertEqual(completed[0], ["Hello"])
            self.assertEqual(task.input_limits[task.scope], 10)
            task.run()
            self.assertEqual(failures[0], ["input_limit"])
            self.assertEqual(request.call_count, 4)
            url, _, payload = request.call_args.args
            self.assertTrue(url.endswith(":countTokens"))
            self.assertEqual(payload["generateContentRequest"]["contents"][0]["parts"][0]["text"], self.text)

        other_key = verba.AiTask(
            self.text, "spelling", "English", "gemini", task.model, "different-key",
            task.input_limits,
        )
        self.assertNotIn(other_key.scope, task.input_limits)
        other_model = verba.AiTask(
            self.text, "spelling", "English", "gemini", "other-model", "test-key",
            task.input_limits,
        )
        self.assertNotIn(other_model.scope, task.input_limits)

    def test_openai_can_learn_a_custom_model_limit_from_provider_error(self):
        error = {
            "code": "context_length_exceeded",
            "message": "This model's maximum context length is 8,192 tokens.",
        }
        self.assertEqual(verba._reported_input_limit(error), 8192 - verba.MAX_OUTPUT_TOKENS)
        self.assertEqual(verba._classify_http_error(400, error), "input_limit")

    def test_model_catalog_paginates_and_omits_non_text_models(self):
        with patch.object(verba, "_request_json", side_effect=[
            {"models": [{"name": "models/gemini-3.8-flash-tts", "supportedGenerationMethods": ["generateContent"]}],
             "nextPageToken": "more"},
            {"models": [{"name": "models/gemini-3.8-flash", "supportedGenerationMethods": ["generateContent"]}]},
        ]) as request:
            self.assertEqual(verba.fetch_provider_models("gemini", "test-key"), ["gemini-3.8-flash"])
            self.assertIn("pageToken=more", request.call_args.args[0])


class ConfigTests(unittest.TestCase):
    def test_prompt_is_opt_in_and_cannot_be_a_hidden_default(self):
        for value in (False, None, "true", 1, []):
            with self.subTest(value=value):
                config = verba.normalize_config({
                    "show_prompt": value, "default_mode": "prompt",
                    **dict.fromkeys(verba.PROMPT_OPTIONS, value),
                })
                self.assertEqual(config["default_mode"], "spelling")
                for key in ("show_prompt", *verba.PROMPT_OPTIONS):
                    self.assertIs(config[key], False)
        config = verba.normalize_config({"default_mode": "translation"})
        self.assertFalse(config["show_prompt"])
        self.assertEqual(config["default_mode"], "translation")

    def test_old_configs_migrate_without_replacing_custom_models(self):
        self.assertEqual(verba.normalize_config({"model": "my-model"})["models"]["openai"], "my-model")
        config = verba.normalize_config({
            "provider": "gemini", "model": "gemini-3.5-flash",
            "models": {"gemini": "models/gemini-3.5-flash", "openai": "custom-model"},
            "hotkey": None, "ui_language": [], "show_answer": "false",
        })
        self.assertEqual(config["models"]["gemini"], "gemini-3.5-flash-lite")
        self.assertEqual(config["models"]["openai"], "custom-model")
        self.assertEqual(config["hotkey"], verba.DEFAULT_HOTKEY)
        self.assertFalse(config["show_answer"])

    def test_failed_config_write_leaves_previous_settings_intact(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Path(temp_dir, "config.json")
            config.write_text('{"hotkey": "ctrl+alt+x"}', encoding="utf-8")
            with patch.object(verba, "CONFIG_PATH", str(config)), patch.object(
                verba.os, "replace", side_effect=OSError("test failure")
            ):
                self.assertFalse(verba.save_config({"hotkey": "ctrl+alt+a"}))
                self.assertEqual(verba.load_config()["hotkey"], "ctrl+alt+x")
                self.assertEqual(list(Path(temp_dir).iterdir()), [config])

    def test_highlighting_handles_unicode_and_whitespace(self):
        original = "🙂 Привіт  світ"
        self.assertEqual(verba.changed_spans(original, "🙂 Привіт світ"), [(10, 14)])
        self.assertEqual(verba._qt_length(original[:10]), 11)
        self.assertEqual(verba.changed_spans(original, original), [])


class UpdateTests(unittest.TestCase):
    def setUp(self):
        self.tag = "v1.1.2"
        self.content = b"example Windows release asset"
        self.digest = sha256(self.content).hexdigest()

    def asset(self, name):
        return {
            "name": name, "state": "uploaded", "size": len(self.content),
            "browser_download_url": f"{verba.GITHUB_URL}/releases/download/{self.tag}/{name}",
            "digest": f"sha256:{self.digest}",
        }

    def test_release_uses_matching_verified_asset(self):
        setup = self.asset("VerbaSetup.exe")
        portable = self.asset("Verba.exe")
        release = {"tag_name": self.tag, "assets": [setup, portable]}
        for installed, asset in ((True, setup), (False, portable)):
            tag, package = verba.release_update(release, installed)
            self.assertEqual(tag, self.tag)
            self.assertEqual(package.url, asset["browser_download_url"])
            self.assertEqual(package.digest, self.digest)
        setup["browser_download_url"] = "https://example.com/VerbaSetup.exe"
        self.assertIsNone(verba.release_update(release, True)[1])
        del portable["digest"]
        self.assertIsNone(verba.release_update(release, False)[1])
        with self.assertRaises(ValueError):
            verba.release_update({**release, "prerelease": True}, False)

    def test_corrupted_download_preserves_existing_file_and_cleans_temp_file(self):
        asset = self.asset("Verba.exe")
        package = verba.release_update({"tag_name": self.tag, "assets": [asset]}, False)[1]
        with tempfile.TemporaryDirectory() as root:
            target = Path(root) / "Verba.exe"
            target.write_bytes(b"existing file")
            opener = Mock()
            opener.open.return_value = io.BytesIO(b"x" * len(self.content))
            with patch.object(verba.urllib.request, "build_opener", return_value=opener):
                with self.assertRaises(ValueError):
                    verba.download_update(package, target, Mock())
            self.assertEqual(target.read_bytes(), b"existing file")
            self.assertEqual(list(Path(root).iterdir()), [target])

            opener.open.return_value = io.BytesIO(self.content)
            progress = Mock()
            with patch.object(verba.urllib.request, "build_opener", return_value=opener):
                verba.download_update(package, target, progress)
            self.assertEqual(target.read_bytes(), self.content)
            progress.assert_called_with(100)

    def test_installer_is_verified_again_before_launch(self):
        asset = self.asset("VerbaSetup.exe")
        package = verba.release_update({"tag_name": self.tag, "assets": [asset]}, True)[1]
        with tempfile.TemporaryDirectory() as root:
            target = Path(root) / "VerbaSetup.exe"
            target.write_bytes(b"tampered since download")
            with patch.object(verba.subprocess, "Popen") as start:
                with self.assertRaises(ValueError):
                    verba.launch_update_installer(target, package, Path(root))
                start.assert_not_called()
                target.write_bytes(self.content)
                verba.launch_update_installer(target, package, Path(root))
                args = start.call_args.args[0]
                self.assertIn("/VERBAUPDATE=1", args)
                self.assertIn(f"/DIR={root}", args)
                self.assertEqual(start.call_args.kwargs["env"]["PYINSTALLER_RESET_ENVIRONMENT"], "1")


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication([])
        # Qt's offscreen backend can miss the Windows font directory and measure
        # every character as a square. Use the same Segoe UI faces as the app.
        if cls.app.platformName() == "offscreen" and "WINDIR" in os.environ:
            fonts = Path(os.environ["WINDIR"], "Fonts")
            for name in ("segoeui.ttf", "segoeuib.ttf"):
                QFontDatabase.addApplicationFont(str(fonts / name))

    def test_prompt_settings_only_take_effect_on_save_and_keep_editor_text(self):
        config = verba.normalize_config({"default_language": "Polish"})
        editor = verba.AIInputWindow(config)
        settings = verba.SettingsWindow(config, Mock(current=verba.DEFAULT_HOTKEY))
        self.addCleanup(editor.close)
        self.addCleanup(settings.close)
        settings.saved.connect(editor.retranslate)
        editor.text_edit.setPlainText("Keep this draft.")
        editor.set_mode("prompt")
        self.assertEqual(editor.current_mode, "spelling")
        self.assertTrue(editor.mode_buttons["prompt"].isHidden())
        with (
            tempfile.TemporaryDirectory() as root,
            patch.object(verba, "CONFIG_PATH", str(Path(root, "config.json"))),
            patch.object(verba, "get_api_key", return_value=""),
            patch.object(verba, "autostart_supported", return_value=False),
        ):
            settings.prepare()
            self.assertTrue(settings.mode_buttons["prompt"].isHidden())
            settings.show_prompt_check.click()
            settings.mode_buttons["prompt"].click()
            settings.cancel_btn.click()
            settings.prepare()
            self.assertFalse(settings.show_prompt_check.isChecked())
            self.assertTrue(settings.mode_buttons["spelling"].isChecked())
            settings.show_prompt_check.click()
            settings.mode_buttons["prompt"].click()
            with patch.object(verba, "save_config", return_value=False):
                settings.save_btn.click()
            settings._model_requests["openai"] = 1
            settings._on_models_error(1, "openai", "auth")
            self.assertEqual(settings.status_label.text(), verba.t("err_save"))
            self.assertTrue(editor.mode_buttons["prompt"].isHidden())
            settings.save_btn.click()
            self.assertFalse(editor.mode_buttons["prompt"].isHidden())
            self.assertEqual(verba.load_config()["default_mode"], "prompt")
            editor.mode_buttons["prompt"].click()
            self.assertFalse(editor.prompt_panel.isHidden())
            self.assertTrue(editor.lang_row.isHidden())

            settings.prepare()
            settings.show_prompt_check.click()
            self.assertTrue(settings.mode_buttons["spelling"].isChecked())
            settings.save_btn.click()
            self.assertEqual(verba.load_config()["default_mode"], "spelling")
            self.assertTrue(editor.mode_buttons["prompt"].isHidden())
            self.assertTrue(editor.prompt_panel.isHidden())
            self.assertEqual(editor.current_mode, "spelling")
            self.assertEqual(editor._source_text(), "Keep this draft.")
            self.assertEqual(config["default_language"], "Polish")

    def test_settings_columns_rows_and_actions_stay_aligned(self):
        self.addCleanup(verba.set_language, verba._LANG)
        for language in ("uk", "en"):
            verba.set_language(language)
            settings = verba.SettingsWindow(verba.normalize_config(None), Mock(current=verba.DEFAULT_HOTKEY))
            self.addCleanup(settings.close)
            with patch.object(verba, "get_api_key", return_value=""), patch.object(
                verba, "is_autostart_enabled", return_value=False
            ):
                settings.prepare()
            settings.show()
            left = (settings.provider_combo, settings.key_edit, settings.model_combo, settings.ui_lang_combo)
            checks = (settings.show_prompt_check, settings.show_answer_check, settings.autostart_check)
            for enabled in (False, True):
                with self.subTest(language=language, prompt=enabled):
                    settings.show_prompt_check.setChecked(enabled)
                    QApplication.processEvents()
                    widths = [b.width() for b in settings.mode_buttons.values() if b.isVisible()]
                    self.assertEqual(len(widths), 3 if enabled else 2)
                    self.assertLessEqual(max(widths) - min(widths), 1)
                    self.assertEqual(settings.cancel_btn.size(), settings.save_btn.size())
                    self.assertEqual(settings.cancel_btn.y(), settings.save_btn.y())
                    right_margin = settings.container.width() - settings.save_btn.geometry().right() - 1
                    self.assertEqual(settings.cancel_btn.x(), right_margin)
                    for field in left:
                        self.assertEqual(field.x(), settings.cancel_btn.x())
                        self.assertEqual(field.width(), settings.cancel_btn.width())
                    for field in (settings.mode_segment, settings.lang_combo, *checks):
                        self.assertEqual(field.x(), settings.save_btn.x())
                        self.assertEqual(field.width(), settings.save_btn.width())
                    pitch = left[1].y() - left[0].y()
                    self.assertEqual([w.y() - left[0].y() for w in left], [0, pitch, 2 * pitch, 3 * pitch])
                    right = (settings.mode_segment, settings.lang_combo, settings.hotkey_edit)
                    for a, b in zip(left[:3], right, strict=True):
                        self.assertEqual((a.y(), a.height()), (b.y(), b.height()))
                    self.assertEqual(settings.record_btn.geometry().right(), settings.save_btn.geometry().right())
                    self.assertEqual(checks[-1].geometry().bottom(), left[-1].geometry().bottom())
                    self.assertEqual(checks[1].y() - checks[0].y(), checks[2].y() - checks[1].y())

            before = [field.geometry() for field in left]
            settings._model_requests["openai"] = 1
            settings._on_models_error(1, "openai", "auth")
            QApplication.processEvents()
            self.assertEqual(settings.status_label.text(), verba.t("err_auth"))
            self.assertGreaterEqual(settings.status_label.width(), settings.status_label.sizeHint().width())
            self.assertEqual(before, [field.geometry() for field in left])
            settings.close()

    def test_preview_fits_the_screen_and_uses_the_free_side_of_the_editor(self):
        layout = verba.AnswerWindow._preview_geometry
        screen = QRect(0, 0, 1440, 900)
        for x, expected_x in ((20, 560), (880, 120)):
            editor = QRect(x, 360, *verba.EDITOR_SIZE)
            preview = layout(screen, editor)
            self.assertEqual(preview, QRect(expected_x, 220, 760, 660))
            self.assertFalse(preview.intersects(editor))
        for screen, editor in (
            (QRect(-1280, 0, 1280, 688), QRect(-560, 148, 540, 520)),
            (QRect(0, 0, 1024, 600), QRect(464, 60, 540, 520)),
            (QRect(0, 0, 720, 1280), QRect(160, 740, 540, 520)),
            (QRect(0, 0, 720, 1280), QRect(10, 10, 540, 520)),
            (QRect(0, 0, 640, 480), None),
        ):
            preview = layout(screen, editor)
            self.assertTrue(screen.contains(preview))
            self.assertGreaterEqual(preview.width(), min(700, screen.width()))
            self.assertEqual(preview.height(), min(660, screen.height()))
            if editor and (screen.width() >= 1280 or screen.height() >= 1280):
                self.assertFalse(preview.intersects(editor))

    def test_preview_can_expand_and_restore_without_losing_text_in_all_modes(self):
        answer = verba.AnswerWindow()
        self.addCleanup(answer.close)
        text = "An example with multiple lines.\n" * 60
        for mode in verba.MODE_ACTIONS:
            answer.show_result(mode, text)
            QApplication.processEvents()
            screen = answer.screen().availableGeometry()
            normal = answer.geometry()
            self.assertEqual(normal.size(), verba.AnswerWindow._preview_geometry(screen, None).size())
            self.assertEqual(answer.text_view.font().pixelSize(), 16)
            answer.expand_btn.click()
            self.assertEqual(answer.geometry(), screen)
            self.assertEqual(answer.expand_btn.toolTip(), verba.t("tip_restore"))
            QTest.keyClick(answer.text_view, Qt.Key.Key_F11)
            self.assertEqual(answer.geometry(), normal)
            self.assertEqual(answer.expand_btn.toolTip(), verba.t("tip_expand"))
            self.assertEqual(answer.text_view.toPlainText(), text)

    def test_prompt_options_persist_without_saving_submitted_text(self):
        config = verba.normalize_config({"show_prompt": True})
        editor = verba.AIInputWindow(config)
        self.addCleanup(editor.close)
        editor.mode_buttons["prompt"].click()
        editor.text_edit.setPlainText("Private draft")
        with tempfile.TemporaryDirectory() as root, patch.object(
            verba, "CONFIG_PATH", str(Path(root, "config.json"))
        ):
            for check in editor.prompt_checks.values():
                check.click()
            self.assertNotIn("Private draft", Path(verba.CONFIG_PATH).read_text(encoding="utf-8"))
            saved = verba.load_config()
            for key in verba.PROMPT_OPTIONS:
                self.assertTrue(saved[key])
            notice = QSignalSpy(editor.notify_requested)
            with patch.object(verba, "save_config", return_value=False):
                editor.prompt_checks["prompt_code_access"].click()
            self.assertTrue(editor.prompt_checks["prompt_code_access"].isChecked())
            self.assertEqual(config, saved)
            self.assertEqual(notice[0][1], verba.t("err_save"))

    def test_prompt_tab_and_quick_options_stay_aligned_in_both_languages(self):
        self.addCleanup(verba.set_language, verba._LANG)
        editor = verba.AIInputWindow(verba.normalize_config({"show_prompt": True}))
        self.addCleanup(editor.close)
        editor.show()
        editor.mode_buttons["prompt"].click()
        editor.prompt_checks["prompt_verify"].setChecked(True)
        for language, label in (("uk", "Промт"), ("en", "Prompt")):
            with self.subTest(language=language):
                verba.set_language(language)
                editor.retranslate()
                QApplication.processEvents()
                self.assertEqual(editor.mode_buttons["prompt"].text(), label)
                widths = [button.width() for button in editor.mode_buttons.values()]
                self.assertLessEqual(max(widths) - min(widths), 1)
                code, plugins, verify, brief = editor.prompt_checks.values()
                self.assertEqual(code.x(), verify.x())
                self.assertEqual(plugins.x(), brief.x())
                self.assertEqual(code.y(), plugins.y())
                self.assertEqual(verify.y(), brief.y())
                for key, check in editor.prompt_checks.items():
                    self.assertEqual(check.text(), verba.TR[language][key])
                    self.assertGreaterEqual(check.width(), check.sizeHint().width())

    def test_prompt_shortcut_copies_only_the_final_prompt_and_shows_it_without_highlights(self):
        editor = verba.AIInputWindow(verba.normalize_config({
            "show_prompt": True, "default_mode": "prompt", "prompt_code_access": True,
            "show_answer": True, "default_language": "French",
        }))
        answer = verba.AnswerWindow()
        self.addCleanup(editor.close)
        self.addCleanup(answer.close)
        editor.answer_ready.connect(answer.show_result)
        answers = QSignalSpy(editor.answer_ready)
        source = "Перевір sort_items()."
        self.app.clipboard().setText(source)
        editor.prepare()
        editor.show()
        editor.activateWindow()
        editor.text_edit.setFocus()
        QApplication.processEvents()
        self.assertEqual(editor.current_mode, "prompt")
        self.assertEqual(editor.submit_btn.text(), verba.t("btn_prompt"))
        with (
            patch.object(verba, "get_api_key", return_value="test-key"),
            patch.object(verba.AiTask, "_count_input_tokens", return_value=25),
            patch.object(verba.AiTask, "_run_openai", return_value="Language: Ukrainian\nReview sort_items().") as send,
        ):
            QTest.keyClick(editor.text_edit, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier)
            if not answers:
                self.assertTrue(answers.wait(3000))
        send.assert_called_once_with(verba.build_system_prompt("prompt", "French"))
        prompt = self.app.clipboard().text()
        self.assertTrue(prompt.startswith("Review sort_items().\n"))
        self.assertIn("codebase", prompt)
        self.assertNotIn("plugins", prompt)
        self.assertTrue(prompt.endswith("Provide your answer and conclusions in Ukrainian."))
        self.assertEqual(answers[0], ["prompt", prompt])
        self.assertEqual(answer.title_label.text(), verba.t("answer_title_prompt"))
        self.assertEqual(answer.text_view.toPlainText(), prompt)
        preview_size = answer.size()
        self.assertEqual(editor._source_text(), source)
        self.assertFalse(editor.text_edit.extraSelections())
        answer.show_result("translation", "Result")
        self.assertEqual(answer.title_label.text(), verba.t("answer_title_translation"))
        self.assertEqual(answer.size(), preview_size)

    def test_disabling_prompt_during_a_request_does_not_offer_to_retry_in_another_mode(self):
        config = verba.normalize_config({"show_prompt": True, "default_mode": "translation"})
        editor = verba.AIInputWindow(config)
        self.addCleanup(editor.close)
        editor.mode_buttons["prompt"].click()
        editor.text_edit.setPlainText("Review the code")
        self.app.clipboard().setText("Previous clipboard")
        with patch.object(verba, "get_api_key", return_value="test-key"), patch.object(
            verba, "QThreadPool"
        ) as pool:
            editor.submit_text()
            task = pool.globalInstance.return_value.start.call_args.args[0]
            self.assertFalse(editor.mode_buttons["translation"].isEnabled())
            self.assertFalse(editor.prompt_checks["prompt_code_access"].isEnabled())
            config["show_prompt"] = False
            editor.retranslate()
            task.signals.error.emit("prompt_format")
        self.assertEqual(editor.current_mode, "translation")
        self.assertFalse(editor.lang_row.isHidden())
        self.assertEqual(editor.submit_btn.text(), verba.t("btn_translate"))
        self.assertEqual(self.app.clipboard().text(), "Previous clipboard")

    def test_installed_update_waits_for_current_request_before_restarting(self):
        can_restart = Mock(return_value=False)
        directory = Path("example installation")
        with patch.object(verba, "installed_verba_dir", return_value=directory):
            window = verba.AboutWindow(can_restart)
        self.addCleanup(window.close)
        window._ready_path = Path("VerbaSetup.exe")
        window._package = Mock()
        with patch.object(verba, "launch_update_installer") as launch, patch.object(
            QApplication, "quit"
        ) as quit_app:
            window._apply_update()
            self.assertEqual(window._status, "update_wait")
            launch.assert_not_called()
            quit_app.assert_not_called()
            can_restart.return_value = True
            window._apply_update()
            launch.assert_called_once_with(window._ready_path, window._package, directory)
            quit_app.assert_called_once()

    def test_cancelled_provider_edits_and_stale_catalog_results_stay_out_of_config(self):
        config = verba.normalize_config(None)
        hotkeys = Mock(current=verba.DEFAULT_HOTKEY)
        window = verba.SettingsWindow(config, hotkeys)
        self.addCleanup(window.close)
        with patch.object(verba, "get_api_key", return_value=""), patch.object(
            verba, "is_autostart_enabled", return_value=False
        ):
            window.prepare()
            window.model_combo.setCurrentText("unsaved-openai")
            window.provider_combo.setCurrentIndex(window.provider_combo.findData("gemini"))
            self.assertEqual(config["models"]["openai"], verba.DEFAULT_MODELS["openai"])
            window._model_requests["gemini"] = 2
            window._on_models_loaded(1, "gemini", ["stale-model"])
            self.assertNotIn("gemini", window._model_results)
            window._on_models_loaded(2, "gemini", ["available-model"])
            self.assertEqual(window._model_results["gemini"], ["available-model"])
            window.prepare()
            self.assertEqual(window.model_combo.currentText(), verba.DEFAULT_MODELS["openai"])

    def test_control_enter_in_editor_submits_once_and_keeps_source_formatting(self):
        config = verba.normalize_config({"show_answer": True, "show_prompt": True})
        window = verba.AIInputWindow(config)
        self.addCleanup(window.close)
        source = "  Exampel\u00a0text\n"
        expected = "  Example\u00a0text\n"
        window.show()
        window.activateWindow()
        window.text_edit.setFocus()
        QApplication.processEvents()
        window.answer_check.setChecked(True)
        window.text_edit.setPlainText(source)
        answers = QSignalSpy(window.answer_ready)
        with patch.object(verba, "get_api_key", return_value="test-key"), patch.object(
            verba.AiTask, "_count_input_tokens", return_value=18
        ), patch.object(
            verba.AiTask, "_run_openai", return_value=expected
        ) as send:
            QTest.keyClick(window.text_edit, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier)
            if not answers:
                self.assertTrue(answers.wait(3000))
        self.assertEqual(send.call_count, 1)
        self.assertEqual(window._submitted_raw, source)
        self.assertEqual(window._source_text(), source)
        self.assertEqual(answers[0], ["spelling", expected])
        self.assertEqual(self.app.clipboard().text(), expected)
        self.assertTrue(window.text_edit.extraSelections())
        window.mode_buttons["prompt"].click()
        self.assertFalse(window.text_edit.extraSelections())


if __name__ == "__main__":
    unittest.main()
