"""Interface languages: English, Brazilian Portuguese and Spanish.

The catalogs live in ``locales/<language>.json`` and are shared with the web
interface, which loads them from ``/locales/<language>.json``. The server
uses the same files for the messages it produces itself (errors, toasts and
default names), so each text has a single source.

The language preference is ``"system"`` by default: the language of the
desktop session, read from the POSIX locale variables, with English as the
fallback when the session uses another language or none.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping
from functools import cache
from importlib.resources import files

LANGUAGES = ("en", "pt-BR", "es")
DEFAULT_LANGUAGE = "en"
SYSTEM = "system"
PREFERENCES = (SYSTEM, *LANGUAGES)

_PLACEHOLDER = re.compile(r"\{(\w+)\}")


def language_of_locale(value: str) -> str | None:
    """Maps a POSIX locale name such as ``pt_BR.UTF-8`` to a supported language."""
    code = value.split(".", 1)[0].split("@", 1)[0].lower()
    if code.startswith("pt"):
        return "pt-BR"
    if code.startswith("es"):
        return "es"
    if code.startswith("en"):
        return "en"
    return None


def system_language(environ: Mapping[str, str] = os.environ) -> str | None:
    """Language of the desktop session, following the gettext precedence.

    ``LANGUAGE`` is a priority list (``pt_BR:en``) and wins over the other
    variables unless the locale is ``C``; then ``LC_ALL``, ``LC_MESSAGES`` and
    ``LANG``. Returns None when none of them names a supported language.
    """
    locale = environ.get("LC_ALL") or environ.get("LC_MESSAGES") or environ.get("LANG") or ""
    candidates = []
    if locale and locale not in ("C", "POSIX") and not locale.startswith("C."):
        candidates += environ.get("LANGUAGE", "").split(":")
    candidates.append(locale)
    for candidate in candidates:
        language = language_of_locale(candidate) if candidate else None
        if language:
            return language
    return None


def resolve(preference: str, environ: Mapping[str, str] = os.environ) -> str:
    """The language to show for a saved preference (``"system"`` or a language)."""
    if preference in LANGUAGES:
        return preference
    return system_language(environ) or DEFAULT_LANGUAGE


@cache
def catalog(language: str) -> dict:
    if language not in LANGUAGES:
        raise ValueError(f"unsupported language: {language!r}")
    return json.loads(files(__package__).joinpath("locales", f"{language}.json").read_text(encoding="utf-8"))


def _lookup(messages: dict, key: str) -> str | None:
    node = messages
    for part in key.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node if isinstance(node, str) else None


class Term(str):
    """A catalog key passed as a message parameter, translated together with the message.

    ``translate("errors.outOfRange", "pt-BR", field=Term("fields.delay"), ...)``
    puts the Portuguese word for "delay" in the Portuguese sentence.
    """


def translate(key: str, language: str = DEFAULT_LANGUAGE, /, **params) -> str:
    """Message ``key`` in ``language``, with ``{name}`` placeholders filled in.

    Falls back to English and then to the key itself, so a missing text never
    breaks the program (the catalog tests keep the three languages complete).
    ``key`` and ``language`` are positional-only so that a message can have a
    ``{language}`` placeholder of its own.
    """
    text = _lookup(catalog(language), key) if language in LANGUAGES else None
    if text is None:
        text = _lookup(catalog(DEFAULT_LANGUAGE), key) or key

    def fill(match: re.Match) -> str:
        if match.group(1) not in params:
            return match.group(0)
        value = params[match.group(1)]
        return translate(value, language) if isinstance(value, Term) else str(value)

    return _PLACEHOLDER.sub(fill, text)


class LocalizedError(Exception):
    """An error whose message comes from the catalogs.

    ``str(error)`` is the English text (for logs); ``localized(language)`` is
    the text shown to the user.
    """

    def __init__(self, key: str, **params):
        self.key = key
        self.params = params
        super().__init__(translate(key, DEFAULT_LANGUAGE, **params))

    def localized(self, language: str) -> str:
        return translate(self.key, language, **self.params)
