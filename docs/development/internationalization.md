# Interface translations

[Development guide](README.md) · [Settings](../user/README.md#settings) · [Browser checks](testing.md#browser-checks)

## Adding a language

Translate Raw view controls and clipboard feedback. Preserve the API keys and original messages in the [JSON and JSONL text](../user/README.md#copy-log-events) in every language.

1. Add a JSON dictionary under [`src/web-ui/app/locales/`](../../src/web-ui/app/locales/) named for the language's BCP 47 code. Use `en.json` as the reference for keys and preserve interpolation tokens such as `{title}`. Set `language.name` to the name used by speakers of that language.
2. Import the dictionary in [`i18n.js`](../../src/web-ui/app/i18n.js) and add it to `dictionaries` under that code. The shared selector lists it automatically. Missing entries use English.
3. Build the UI and check the dashboard, standalone details, media tasks, optional Logs and settings in English and the new language. Translate `logs.message.*` for display and text search. Keep event codes, stored category identifiers, filter values and user text independent of translated labels.
