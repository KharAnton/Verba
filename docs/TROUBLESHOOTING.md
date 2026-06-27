# Troubleshooting

## Verba does not start

- If you use the portable build, right-click `Verba.exe`, open Properties, tick Unblock, and
  click OK.
- Make sure Windows 10 or Windows 11 is installed.
- Try the installer build if the portable build is blocked by Windows security settings.

## I cannot see the tray icon

Open the hidden icons menu near the Windows clock. You can pin Verba to keep it visible.

## The hotkey does not open Verba

- Make sure Verba is running in the system tray.
- Open Settings and choose another hotkey.
- Some apps or Windows tools may already use the same shortcut.

## Requests fail

- Check your internet connection.
- Make sure your provider API key is valid.
- Make sure your provider account has access and available credit.
- Try another model in Settings.

## The result is not pasted automatically

This is expected. Verba copies the result to the clipboard. Paste it with `Ctrl + V`.

## Where are logs stored?

For the installed app, warning logs are stored in your Windows app data folder:

```text
%APPDATA%\Verba\verba.log
```

Logs are intended for troubleshooting and should not contain your provider API keys or submitted
text.
