<p align="center">
  <img src="verba.png" width="96" alt="Verba logo">
</p>

<h1 align="center">Verba</h1>

<p align="center">
  Correct, improve, or translate selected text in any Windows app with one shortcut.
</p>

<p align="center">
  <img alt="Platform" src="https://img.shields.io/badge/platform-Windows-0078D6">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-green">
</p>

<p align="center">
  <img src="media/demo/verba-demo.gif" alt="Verba demo">
</p>

---

Verba is a lightweight Windows tray app for people who write across languages and want fast
text correction without opening a browser every time.

Copy text from any app, press `Ctrl + Alt + A`, choose an action, and paste the result back.
Verba stays out of the way, processes requests in the background, and stores your provider
API keys locally in Windows Credential Manager.

## Good for

- Writing emails and short messages.
- Improving English texts.
- Translating text snippets.
- Correcting grammar, spelling, punctuation, and wording.
- Working without switching apps.

## What Verba does not do

- It does not collect analytics.
- It does not create user accounts.
- It does not store submitted text.
- It does not include built-in provider API keys.
- It does not work without your own API key for the selected provider.

## Safety at a glance

- Your provider API keys are stored locally in Windows Credential Manager.
- Only text you manually submit is sent to the selected provider.
- Verba is open source under the MIT License.
- Windows SmartScreen may warn because the app is not code-signed yet. See
  [docs/SMARTSCREEN.md](docs/SMARTSCREEN.md).

## Features

- Correct spelling, grammar, punctuation, and wording while preserving the original meaning.
- Translate text into 14 languages.
- Use a global hotkey from any Windows app.
- Choose English or Ukrainian for the interface.
- Choose OpenAI, Anthropic, or Gemini.
- Select a suggested model or enter a custom model ID.
- Store provider API keys locally through Windows Credential Manager.
- Check for new versions from the built-in About window.

## Screenshots

<p>
  <img src="media/screenshots/settings.png" width="49%" alt="Verba settings">
  <img src="media/screenshots/tray-menu.png" width="49%" alt="Verba tray menu">
</p>

<p>
  <img src="media/screenshots/correction-window.png" width="49%" alt="Verba correction window">
  <img src="media/screenshots/translation-window.png" width="49%" alt="Verba translation window">
</p>

## Requirements

- Windows 10 or Windows 11.
- An API key for OpenAI, Anthropic, or Gemini.

## Quick install

### Installer (recommended)

1. Download `VerbaSetup.exe` from the [Releases](../../releases) page.
2. Run it and follow the steps. Verba installs for the current user (no admin needed) and can
   start automatically with Windows.
3. Verba starts and its icon appears in the system tray.
4. Right-click the tray icon, open `Settings`, choose a provider, paste your API key, and
   click `Save`.

When you run the installer, Windows SmartScreen may show a warning because the app is not
code-signed. Choose `More info` and then `Run anyway`. This appears only once, for the installer.

### Portable

1. Download `Verba.exe` from the [Releases](../../releases) page.
2. Right-click the file, open `Properties`, tick `Unblock` at the bottom, and click `OK`.
   Windows blocks programs downloaded from the internet, which otherwise stops the portable
   build from starting.
3. Run `Verba.exe`. The icon appears in the system tray.

See the full installation guide in [docs/INSTALL.md](docs/INSTALL.md).

## Use

1. Select text in any app and copy it with `Ctrl + C`.
2. Press `Ctrl + Alt + A`.
3. Choose `Correct Text` or `Translate`.
4. For translation, choose the target language.
5. Press `Ctrl + Enter`.
6. Paste the result with `Ctrl + V`.

You can change the hotkey, default action, translation language, interface language, and model
in `Settings`. Open the `?` (About) window to read a short description of the app and check for
updates.

## Documentation

- [Install](docs/INSTALL.md)
- [API keys and models](docs/API_KEYS.md)
- [FAQ](docs/FAQ.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Windows SmartScreen warning](docs/SMARTSCREEN.md)
- [Privacy](PRIVACY.md)
- [Security](SECURITY.md)
- [Roadmap](ROADMAP.md)
- [Changelog](CHANGELOG.md)

## Support

If Verba is useful to you, you can support its development from the tray menu under
`Support the author`.

- PayPal: https://paypal.me/KharchenkoAnton
- Ko-fi: https://ko-fi.com/kharchenko_anton
- Buy Me a Coffee: https://buymeacoffee.com/antonkharchenko

## Build from source

Requires Python 3.11+ on Windows.

- `build.bat` builds the portable `dist\Verba.exe`.
- `build_installer.bat` builds the app and packages `installer\VerbaSetup.exe`. It needs
  [Inno Setup 6](https://jrsoftware.org/isdl.php).

## License

Verba is released under the [MIT License](LICENSE).
