"""Interface languages: catalog completeness, system language detection and translated errors."""

import json
import re
import unittest
from importlib.resources import files

from ngenuity_for_linux import i18n
from ngenuity_for_linux.i18n import LocalizedError, Term, resolve, system_language, translate
from ngenuity_for_linux.keycodes import assignable_keys, key_label

PLACEHOLDER = re.compile(r"\{(\w+)\}")


def flatten(node: dict, prefix: str = "") -> dict[str, str]:
    out = {}
    for key, value in node.items():
        if isinstance(value, dict):
            out.update(flatten(value, f"{prefix}{key}."))
        else:
            out[f"{prefix}{key}"] = value
    return out


def load(language: str) -> dict[str, str]:
    text = files("ngenuity_for_linux").joinpath("locales", f"{language}.json").read_text(encoding="utf-8")
    return flatten(json.loads(text))


class CatalogTest(unittest.TestCase):
    def test_every_language_has_the_same_keys(self):
        english = set(load("en"))
        for language in i18n.LANGUAGES:
            with self.subTest(language=language):
                self.assertEqual(set(load(language)) ^ english, set())

    def test_translations_keep_the_placeholders(self):
        english = load("en")
        for language in i18n.LANGUAGES:
            for key, text in load(language).items():
                with self.subTest(language=language, key=key):
                    self.assertEqual(set(PLACEHOLDER.findall(text)), set(PLACEHOLDER.findall(english[key])))

    def test_no_empty_texts(self):
        for language in i18n.LANGUAGES:
            for key, text in load(language).items():
                with self.subTest(language=language, key=key):
                    self.assertIsInstance(text, str)
                    self.assertTrue(text.strip())

    def test_plural_forms_come_in_pairs(self):
        keys = set(load("en"))
        for key in keys:
            if key.endswith("_one"):
                self.assertIn(key[: -len("_one")] + "_other", keys)


class SystemLanguageTest(unittest.TestCase):
    def test_lang_variable(self):
        self.assertEqual(system_language({"LANG": "pt_BR.UTF-8"}), "pt-BR")
        self.assertEqual(system_language({"LANG": "es_MX.UTF-8"}), "es")
        self.assertEqual(system_language({"LANG": "en_GB.UTF-8"}), "en")

    def test_portuguese_from_portugal_uses_brazilian_portuguese(self):
        self.assertEqual(system_language({"LANG": "pt_PT.UTF-8"}), "pt-BR")

    def test_unsupported_language_falls_back_to_english(self):
        self.assertIsNone(system_language({"LANG": "de_DE.UTF-8"}))
        self.assertEqual(resolve("system", {"LANG": "de_DE.UTF-8"}), "en")

    def test_language_list_wins(self):
        self.assertEqual(system_language({"LANG": "en_US.UTF-8", "LANGUAGE": "es_ES:en"}), "es")

    def test_language_list_is_ignored_with_the_c_locale(self):
        self.assertIsNone(system_language({"LANG": "C.UTF-8", "LANGUAGE": "pt_BR"}))
        self.assertIsNone(system_language({"LANGUAGE": "pt_BR"}))

    def test_lc_all_wins_over_lang(self):
        self.assertEqual(system_language({"LANG": "en_US.UTF-8", "LC_ALL": "pt_BR.UTF-8"}), "pt-BR")

    def test_saved_choice_wins_over_the_system(self):
        self.assertEqual(resolve("es", {"LANG": "pt_BR.UTF-8"}), "es")
        self.assertEqual(resolve("system", {"LANG": "pt_BR.UTF-8"}), "pt-BR")


class TranslateTest(unittest.TestCase):
    def test_placeholders_and_terms(self):
        text = translate("errors.outOfRange", "pt-BR", field=Term("fields.delay"), number=70000, low=0, high=65535)
        self.assertEqual(text, "atraso: 70000 fora do intervalo 0–65535.")  # noqa: RUF001

    def test_unknown_key_and_language_fall_back(self):
        self.assertEqual(translate("nothing.here", "pt-BR"), "nothing.here")
        self.assertEqual(translate("errors.notFound", "xx"), translate("errors.notFound", "en"))

    def test_localized_error(self):
        error = LocalizedError("errors.presetNotFound")
        self.assertEqual(str(error), "Preset not found.")
        self.assertEqual(error.localized("pt-BR"), "Predefinição não encontrada.")

    def test_key_names(self):
        self.assertEqual(key_label(44, 106, "pt-BR"), "Espaço")
        self.assertEqual(key_label(44, 104, "en"), "Space")
        self.assertEqual(key_label(51, 106, "en"), "Ç")
        self.assertEqual(key_label(300, 104, "en"), "Key 300")
        self.assertNotIn(255, [k["code"] for k in assignable_keys(106, "en")])


if __name__ == "__main__":
    unittest.main()
