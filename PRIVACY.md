# Privacy Policy

Verba is a desktop application developed by Anton Kharchenko. This policy
applies to the direct-download and Microsoft Store versions of Verba.

## Data sent to AI providers

Verba sends text you choose to submit, together with correction/translation
instructions and the selected model, to your selected AI provider. For models
with a known input limit it may also send the same text to the provider's
token-counting API. Your API key authenticates these requests. A request to
retrieve models sends the key to your selected provider but no document text.
The provider may receive your IP address and other normal connection metadata.

The Store version asks for consent before sending text and before fetching
a model list. Decline the prompt to prevent that request; you can also stop
using a provider or remove its key through Settings. Revoking consent does not
undo data already transmitted. The GitHub version opens its editor with your
clipboard contents locally; the Store version reads the clipboard only when
the registered hotkey is deliberately used (or you paste text yourself).
Neither version sends clipboard contents automatically.

AI calls are made directly over HTTPS. There is no Verba-operated AI proxy.
The providers may charge for their services separately from the price of
Verba. Providers process and may retain data according to their respective
terms and privacy policies:

- OpenAI: https://openai.com/policies/privacy-policy/
- Anthropic: https://www.anthropic.com/legal/privacy
- Google Gemini: https://ai.google.dev/gemini-api/terms

Do not submit passwords, confidential or sensitive information, or other
people's personal information without the necessary permissions. The user
is responsible for verifying AI-generated corrections or translations.

## Data stored locally and user controls

Provider API keys are stored in Windows Credential Manager. The Store edition
uses a separate credential service from the GitHub edition. To remove keys,
select each provider in Settings, clear its API key, then Save; repeat for
each provider. You can also revoke keys directly in the provider's account.
Remove stored credentials before uninstalling if you no longer need them.

Verba saves basic app settings (selected provider/model, hotkey, interface
language, and default translation language) and may write local warning logs
for troubleshooting. It is designed not to log submitted text or keys.
Settings and logs are stored in the user's app data, under Verba or VerbaStore,
depending on the distribution. Users may remove those local files when Verba
is closed. The app does not intentionally keep a history of submitted texts
or responses. Text in the editor is kept temporarily in memory. Results are
copied to the Windows clipboard; Windows clipboard history/sync is governed
by your Windows settings.

## Data not collected by Verba's developer

Verba does not include developer-provided API keys, analytics, telemetry,
user accounts or usage tracking. The developer does not receive submitted text
or keys. Microsoft handles the Store acquisition/payment and Store updates
under its own privacy and commerce terms. The direct-download version can
contact GitHub to check for updates.

If you contact the developer to request support or report inappropriate AI
output, your chosen email provider and the developer receive only the
information you expressly send. Do not include API keys, private content or
personal data in reports. Correspondence is used to investigate and respond
to the request. You can contact the developer to request access, correction
or deletion of information you have sent.

Privacy and AI-content reports: Kharchenko_Anton@outlook.com
