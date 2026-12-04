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
- `gpt-6-luna`
- `gpt-6.2-sol`

Anthropic:

- `claude-haiku-5-5`
- `claude-sonnet-5-5`
- `claude-opus-5-5`

Gemini:

- `gemini-3.5-flash-lite`
- `gemini-3.8-flash`
- `gemini-4-neon`

## Text length

The editor counts characters locally. Providers measure request size in tokens, and the conversion
depends on the model, language, and text. Verba learns the model's input limit on the first
submission with a key and model. Once the limit is known, Verba asks the provider to count the
submitted text and system instructions before generation. The app reloads model limits when
restarted. Models with an unpublished limit are validated by the generation API. Account quotas
and rate limits are enforced by the provider.

## Keep keys private

Do not share API keys, post them in GitHub issues, or commit them to a repository.

If you believe a key was exposed, revoke it in the provider dashboard and create a new one.
