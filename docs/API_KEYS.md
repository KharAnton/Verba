# API Keys and Models

Verba supports OpenAI, Anthropic, and Gemini.

Each provider uses its own API key. Keys are stored locally in Windows Credential Manager.

## Add a key

1. Start Verba.
2. Right-click the tray icon.
3. Open Settings.
4. Choose OpenAI, Anthropic, or Gemini.
5. Paste the API key for that provider.
6. Choose a suggested model or type a custom model ID.
7. Click Save.

## Suggested models

OpenAI:

- `gpt-5.4-mini`
- `gpt-5.5`
- `gpt-5.4-nano`
- `gpt-4o-mini`
- `gpt-4o`

Anthropic:

- `claude-sonnet-4-6`
- `claude-haiku-4-5`
- `claude-opus-4-8`

Gemini:

- `gemini-3.5-flash`
- `gemini-3.1-pro`
- `gemini-3-flash`

## Keep keys private

Do not share API keys, post them in GitHub issues, or commit them to a repository.

If you believe a key was exposed, revoke it in the provider dashboard and create a new one.
