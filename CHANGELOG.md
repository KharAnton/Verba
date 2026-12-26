# Changelog

All notable changes to Verba will be documented in this file.

## v3.0.0 - 2026-12-26

- Enable the optional Prompt tab in Settings and choose it as the default action.
- Create concise English prompts from tasks written in your own language. Each prompt
  asks the receiving agent to give its answer and conclusions in the original language.
- Add instructions about code access, plugin use, verification, and reply length
  directly on the Prompt tab. Verba remembers these choices locally.
- Read results in a larger answer window in all three modes. Press F11 to expand or restore it.
- Settings uses two aligned columns and keeps controls in place when an error appears.
- Clear correction highlights when switching actions.

## v1.1.1 - 2026-12-04

- About downloads the Windows update directly and verifies its SHA-256 checksum.
- Installed copies apply the update in the background and restart Verba.
- Portable copies download a separate executable to a location you choose.

## v1.1.0 - 2026-12-04

- New look that follows the Verba design system: round header buttons, a separate language row
  for translation, rounded tray menu, and updated settings layout.
- `Show answer` option: the result opens in an answer window (`Copy again` / `Done`), and the
  corrected words are highlighted in the original text.
- New `Support the author` window with PayPal, Ko-fi, and Buy Me a Coffee.
- Settings: `Show the answer in a window by default` and `Start with Windows` options.
- The model list in Settings is loaded from the provider for your API key.
- Ukrainian translations for the multi-provider settings.
- The editor counts characters. Verba learns the model's input limit on the first submission
  with a key and model, and checks requests in tokens when the limit is known.
- Updated the provider APIs and model suggestions. Correction and translation preserve source
  formatting, and incomplete or blocked responses are never copied as finished results.
- Cancelling Settings discards draft changes. Failed saves leave the window open with an error.
- Updated the Windows build dependencies and added regression tests for provider requests and the UI.

## v1.0.0 - 2026-06-27

First public release.

- Correct spelling, grammar, punctuation, and wording while preserving the original meaning.
- Translate text into 14 languages.
- Use a global hotkey from any Windows app.
- Choose English or Ukrainian for the interface.
- Choose OpenAI, Anthropic, or Gemini, with API keys stored per provider in Windows Credential Manager.
- Select a suggested model or enter a custom model ID.
- Check for new versions from the built-in About window.
- Installer and portable builds.
