## localization

Drop translations into JSON files and reach for them anywhere in my app with a tiny helper. The locale lives in context, so each request transparently picks up its own language without extra plumbing.

### Prepare translations
- Create a `lang/` directory (the default lookup path) next to my entry point or point the helper elsewhere with `set_locale_path()` or `LOCALE_PATH`.
- Add `<locale>.json` files such as `lang/en.json`. Dot keys map to nested dictionaries:

  ```json
  {
    "messages": {
      "welcome": "Welcome back, {name}!"
    },
    "cart_count": "You have {count} item",
    "cart_count_plural": "You have {count} items"
  }
  ```

### Pick the locale
- `LOCALE_DEFAULT` decides the starting locale (defaults to `en`). Override it in `.env` or at runtime with `set_locale("cs")`. The value is stored in a context variable, so each async task or request keeps its own setting.
- `LOCALE_FALLBACK` (defaults to `en`) provides a second chance when the active locale lacks a key.
- Switching directories with `set_locale_path()` clears cached translations. If files change in the same directory, call `clear_cache()`.

### Translate in code
```python
from fast_app.core.localization import __, set_locale, use_locale, translator

set_locale("en")
message = __("messages.welcome", {"name": "Alice"}, default="Hello {name}")

with use_locale("sk"):
    preview = __("Welcome aboard")

t = translator(prefix="notifications.order_attachment_uploaded", locale="sk")
subject = t("subject")
```
- `__()` looks up the key using dot notation, applies the parameters with `str.format`, and falls back to the key (or `default=`) when nothing is found.
- Passing `locale="es"` lets me force a one-off translation without touching the global context.
- `use_locale("sk")` temporarily overrides the locale for the current task/request context and restores the previous value when the block exits, even if an exception is raised.
- Work spawned inside that block inherits the current locale context. That means child tasks, queued jobs, or listeners created there will typically keep that locale too.
- `translator(prefix="notifications.order_attachment_uploaded")` returns a small helper that prepends the prefix for me, so `t("subject")` resolves `notifications.order_attachment_uploaded.subject`.
- If I omit `locale=`, the returned translator uses the current locale context at call time.

### Use natural keys
- `__()` also supports natural keys (text-as-key), so I can translate literal source strings directly:

  ```json
  {
    "Welcome aboard": "Vitajte na palube"
  }
  ```

  ```python
  __("Welcome aboard")  # "Vitajte na palube" in `sk`, "Welcome aboard" if missing
  ```

- If the active locale and fallback locale both miss the translation, `__()` returns the original key unless I pass `default=...`. For example, `__("missing", default="")` returns an empty string.
- Limitation: keys containing dots are treated as nested paths. That means `"messages.welcome"` resolves `{"messages": {"welcome": "..."}}`, not a literal key named `"messages.welcome"`.

### Handle plurals
- `trans_choice("cart_count", count, {"count": count})` automatically checks `cart_count_plural` when `count != 1` and otherwise reuses `cart_count`. If the plural is missing, the singular key is used. For example, `trans_choice("{count} messages", 3)` returns `"3 messages"` if neither key is translated.

### Environment cheat sheet
- `LOCALE_PATH`: absolute or relative path to my JSON files (defaults to `<cwd>/lang`).
- `LOCALE_DEFAULT`: initial locale for new contexts.
- `LOCALE_FALLBACK`: locale used when the active one misses a key.

TLDR: 
- Drop JSON files in `app/lang` (e.g. `en.json`),
- Set the locale per request when necessary with `set_locale("en")` or env `LOCALE_DEFAULT`
- Call `__()` or `trans_choice()` wherever you need translated strings.
