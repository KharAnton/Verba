# Microsoft Store release guide

## Goal and status

One-time paid acquisition in Microsoft Store, with the user's own OpenAI,
Anthropic or Gemini API key. Verba does not sell API usage or implement a
separate activation code. This is a separate MSIX channel of the open-source
app; the GitHub portable/installer build remains available. The Store price
pays for the convenience of the signed package and automatic updates,
not exclusivity over the source code.

This branch prepares the candidate but does not publish to the Store. Release
is blocked until Partner Center identity, matching third-party corresponding
source and license review, packaged Windows testing, and Store certification
are complete.

## Policy and design decisions (reviewed December 17, 2026)

- [Store Policies 7.20](https://learn.microsoft.com/en-us/windows/apps/publish/store-policies)
  10.1/10.2.4: describe dependence on internet and a user-provided API key
  at the beginning of each listing. 10.3: provide working test access and
  instructions. 10.5: publish privacy policy and obtain express consent
  before sending personal data. 10.6: justify package capabilities.
  10.7: provide English and Ukrainian metadata. 10.8: use Store purchase for
  the app, no donation links or external in-app checkout in Store edition.
  11.16: disclose live generative AI, provide a reporting mechanism, respond
  to reports, and ensure outputs comply with policy. Provider refusal and
  safety controls are retained; prompt wording is a defense, not a guarantee.
- [MSIX readiness](https://learn.microsoft.com/en-us/windows/apps/publish/store-readiness-checklist):
  exact Product identity, proper version, SDK validation and Windows App
  Certification Kit (WACK). Microsoft signs approved Store MSIX packages.
  A direct EXE/MSI submission would require trusted signing and hosting.
- [App Developer Agreement](https://learn.microsoft.com/en-us/legal/windows/agreements/app-developer-agreement):
  open-source licensing and source availability are the publisher's responsibility.
- [PyQt licensing](https://www.riverbankcomputing.com/software):
  PyQt6 is GPLv3 or commercial, not LGPL. The owner selected GPLv3 for the
  combined Store distribution; the original MIT source grant remains intact.
- [Certification failures](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/avoid-common-certification-failures):
  verify offline handling and provide a working test account/key or instructions.
- [Microsoft Store pricing](https://learn.microsoft.com/en-us/windows/apps/publish/faq/get-started-with-the-microsoft-store):
  Microsoft commerce ordinarily retains 15% for non-game apps (subject to
  the agreement and applicable adjustments/tax). Choose the actual price
  in Partner Center; no custom license validation server is required for launch.
  GPL recipients retain rights to redistribute and modify their copies.

## 1. Developer account and identity

1. Register personally at https://storedeveloper.microsoft.com/ and complete
   identity/verification and the developer agreement. Individual registration
   is free through the current onboarding route. Complete applicable trader
   and payout/tax declarations yourself; do not send identity documents,
   passwords or payment details in chat.
2. In https://partner.microsoft.com/dashboard reserve the name Verba (or
   another available name) as an MSIX app.
3. On the Product identity page copy the exact **Package/Identity/Name**,
   **Package/Identity/Publisher** (CN=...), **Publisher display name**, and
   the reserved app name. These are public packaging identifiers, not secrets.
4. Select a one-time paid price tier, markets, category, age rating and
   support contact. Microsoft handles the initial payment; the AI provider
   independently charges the user if applicable.

## 2. Source licensing and notices: mandatory before public transmission

Paid GPL software is allowed, but do not add a license-key gate or extra
restrictions on the customer's GPL freedoms. Supply LICENSE-STORE.md and the
GPLv3 terms as the Store product's license and include a link to the matching
source in metadata/About. The repository's MIT source alone is **not**
sufficient to satisfy the corresponding-source obligation for the frozen
distribution.

The package script includes GPL/LGPL text, author license, privacy policy,
installed dependency notices, exact dependency inventory, build revision and
source URL. The preview workflow creates Verba-source-review with a project
source snapshot and the installed dependency inventory; it deliberately does
not upload an unsigned preview MSIX. A separate complete source download is
still required.

- Create a dedicated, clean Windows x64 build environment and retain exact
  dependency versions (including indirect dependencies) and the project commit.
- Review every actually distributed component, especially PyQt6, PyQt6-sip,
  bundled PyQt6-Qt6 modules and Qt's third-party libraries, the Python runtime,
  PyInstaller bootloader and all bundled packages. Review license notices,
  build/configuration scripts, any modifications and system-library exceptions.
- The helper `python scripts/collect_store_sources.py dist-store/dependencies.txt source-review`
  downloads available exact-version PyPI source archives with SHA-256 verification
  and records missing or failed downloads. This is only a starting point.
- Retrieve exact matching source from the original PyPI/vendor releases and
  Qt source release corresponding to the packaged binaries. In particular,
  PyQt6-Qt6 binary-only wheels must not be mistaken for corresponding Qt
  source. Archive relevant vendor build scripts/configuration/patches and
  verify completeness. Confirm GPL/LGPL requirements and the Store's
  FOSS-specific terms permit this distribution arrangement; do not rely on
  a generic upstream home page or arbitrary version of a source archive.
- Publish the complete corresponding source on an accessible HTTPS page
  (e.g. version-specific GitHub release assets, hosted without charge and
  without an account). Ensure the release-specific URL provides the project
  snapshot plus required third-party corresponding source and notices.
  Maintain availability as long as required by the licenses.
- Use this URL as the SourceUrl argument to the release build and include
  it in the Partner Center description/custom license. Verify that users
  can fetch the matching source freely. Do not set license_reviewed=true
  until this is done.

## 3. Build on Windows

Install x64 Python (CI currently pins 3.15.2 following the repository),
Windows SDK (including MakeAppx.exe), and Git. From a committed checkout:

```powershell
python -m venv .venv-store
.\.venv-store\Scripts\Activate.ps1
python -m pip install -r requirements-build.txt -c requirements-store-lock.txt
python -m pip check
$env:QT_QPA_PLATFORM = 'offscreen'
python -m unittest discover -s tests -v
Remove-Item Env:QT_QPA_PLATFORM

./scripts/build_store.ps1 -IdentityName 'Verba.LocalPreview' `
    -Publisher 'CN=Verba Local Preview' -PublisherDisplayName 'Verba Local Preview' `
    -Preview
```

Preview output is clearly marked and must not be published. After source
review, invoke the script with the exact Partner Center identity, reserved
display name and -SourceUrl pointing to the complete corresponding source
for the exact revision and dependency inventory (without -Preview).
Use a new -OutputDirectory each time. This produces the unsigned x64 MSIX
(the Store signs approved packages). The app's 1.1.1 version maps to 1.1.1.0.

The MSIX uses Windows.FullTrustApplication/runFullTrust because Verba is a
PyQt-based Win32 desktop app. Full trust does not mean elevation. The Store
runtime hook isolates Store settings/credentials, disables self-update and
registry startup, hides in-app donations, and registers a single OS hotkey
instead of the keyboard monitoring package (which is excluded from MSIX).
The optional legacy auto-start setting is intentionally not offered in this
first Store edition. A future release can add a user-controlled StartupTask.

The branch's workflow runs regression tests, builds/unpacks an SDK-validated
preview MSIX and smoke-tests the frozen executable. The manually dispatched
release workflow needs the true identity and corresponding source URL, plus
an affirmative license review. New workflows may need to exist on the
default branch before manual dispatch is available; local builds work without
merging. No automatic publication or secrets are configured.

## 4. Certification on a real Windows test machine

- In a disposable Windows VM, sign a *test copy* of the preview MSIX with a
  local code-signing certificate whose subject exactly matches its manifest
  publisher. Follow [Microsoft's test-signing steps](https://learn.microsoft.com/en-us/windows/msix/package/create-certificate-package-signing).
  Trust the test certificate only on that VM. Install and exercise the MSIX
  with WACK and remove the test certificate when finished. Do not submit a
  self-signed EXE installer; the Store signs the real MSIX.
- Test Windows 10 and Windows 11 x64, normal user, first launch from Start and
  Store, tray, hotkey, conflict handling and app exit. When opening Verba
  normally it must not read the clipboard. The deliberate registered shortcut
  should bring copied text into the editor; manual paste must work.
- Test no key, invalid key, provider error/rate limit, offline, cancellation
  of consent (no AI request), correct and translate with each configured
  provider, model loading only after explicit consent, clipboard result,
  Ukrainian and English, report button, and privacy link.
- Verify settings/key deletion (including all providers), reinstall/uninstall,
  Store update with higher package version, and no GitHub updater or registry
  startup registration. Confirm notifications and UI at different DPI.
- Test AI output safety and the report link; monitor reports and investigate.
  No claim of guaranteed output filtering.
- Run the app certification kit on the actual package and fix all failures.
  Frozen executable smoke tests are not a substitute for installed MSIX/WACK.

## 5. Private certification notes (draft)

Verba is a full-trust desktop application for text correction and translation.
It runs as a normal user in the Windows tray, registers Ctrl+Alt+A via the
native Windows RegisterHotKey API, and uses the clipboard only on explicit
hotkey/paste; it does not monitor global keystrokes or install drivers/services.

Internet and a separate AI-provider API key are required. Launch Verba, open
Settings, select the supplied provider, enter the working test key in the
masked API key field and choose a working model; click Save. Paste
"Pleas writ this sentence." into the editor, click Correct Text, and accept
the provider disclosure. Repeat with Translate and optionally Show answer.
The result is copied to the clipboard. The About screen links to the privacy
policy and matching source; the tray/About offer AI-content reporting.

Provide a working, separately provisioned, revocable **test** API key with
minimum necessary permissions and usage limits via Partner Center's private
Notes for certification (not in public metadata, source, Actions, screenshots
or chat). Test with a valid provider/model before submitting; monitor use and
revoke after Microsoft no longer needs it. Never ship this key.

## 6. Submission

Use the drafts in [STORE_LISTING.md](STORE_LISTING.md), fresh screenshots from
the installed Store build, a current public privacy URL and a complete source
URL. Upload the real-identity unsigned MSIX, disclose live generative AI and
the full-trust capability, fill in categories, pricing/availability, ratings,
legal and support fields, attach private test instructions and submit for
certification. Do not submit a local preview package or publish before the
license, privacy and real Windows validation checks are complete.
