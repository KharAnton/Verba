# Contributing

Thanks for helping improve Verba.

## Before you start

- Keep changes focused and easy to review.
- Do not commit API keys, logs, personal text, or generated build output.
- Avoid adding telemetry or analytics.
- Be careful with any change that touches API key storage, clipboard handling, or submitted text.

## Development setup

Verba requires Python 3.11+ on Windows.

```powershell
python -m venv venv
.\venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Run from source

```powershell
python verba.pyw
```

## Build

```powershell
.\build.bat
```

The portable executable is created at `dist\Verba.exe`.

To build the installer, install Inno Setup 6 and run:

```powershell
.\build_installer.bat
```

## Pull requests

Please describe what changed, how you tested it, and whether the change affects privacy,
security, clipboard behavior, or the OpenAI API key.
