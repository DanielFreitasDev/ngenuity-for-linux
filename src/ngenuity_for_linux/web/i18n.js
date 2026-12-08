// Interface translations. The catalogs (/locales/<language>.json) are shared with
// the server, which also decides the language: the user's choice in Settings, or
// the language of the desktop session when the choice is "System".
//
// t("lights.addEffect")                      -> "Add effect"
// t("lights.keyCount", { count: 3 })         -> "3 keys" (uses the _one/_other forms)
// t("errors.saveFailed", { reason: "..." })  -> "{reason}" placeholders are filled in

export const LANGUAGES = ["en", "pt-BR", "es"];
// Each language is shown in its own name, as language pickers usually do.
export const LANGUAGE_NAMES = { en: "English", "pt-BR": "Português (Brasil)", es: "Español" };

const FALLBACK = "en";
// CLDR puts 0 in the "one" form for Brazilian Portuguese ("0 tecla"), but Brazilian interfaces
// write "0 teclas"; the European Portuguese rule (only 1 is singular) gives the expected text.
const PLURAL_RULES_LOCALE = { "pt-BR": "pt-PT" };
let language = FALLBACK;
let messages = {};
let fallback = {};
let pluralRules = new Intl.PluralRules(FALLBACK);
let numberFormat = new Intl.NumberFormat(FALLBACK);

async function fetchCatalog(lang) {
  const response = await fetch(`/locales/${lang}.json`);
  if (!response.ok) throw new Error(`Could not load the ${lang} translations (HTTP ${response.status}).`);
  return response.json();
}

export async function setLanguage(lang) {
  const next = LANGUAGES.includes(lang) ? lang : FALLBACK;
  const [primary, english] = await Promise.all([
    fetchCatalog(next),
    next === FALLBACK ? Promise.resolve(null) : fetchCatalog(FALLBACK),
  ]);
  messages = primary;
  fallback = english ?? primary;
  language = next;
  pluralRules = new Intl.PluralRules(PLURAL_RULES_LOCALE[next] ?? next);
  numberFormat = new Intl.NumberFormat(next);
  document.documentElement.lang = next;
}

export const getLanguage = () => language;

function lookup(catalog, key) {
  let node = catalog;
  for (const part of key.split(".")) {
    if (!node || typeof node !== "object") return undefined;
    node = node[part];
  }
  return typeof node === "string" ? node : undefined;
}

function find(key, count) {
  if (typeof count === "number") {
    const form = pluralRules.select(count);
    const text =
      lookup(messages, `${key}_${form}`) ??
      lookup(messages, `${key}_other`) ??
      lookup(fallback, `${key}_${new Intl.PluralRules(FALLBACK).select(count)}`) ??
      lookup(fallback, `${key}_other`);
    if (text !== undefined) return text;
  }
  return lookup(messages, key) ?? lookup(fallback, key);
}

export function t(key, params = {}) {
  const text = find(key, params.count);
  if (text === undefined) {
    console.warn(`Missing translation: ${key}`);
    return key;
  }
  return text.replace(/\{(\w+)\}/g, (match, name) => {
    if (!(name in params)) return match;
    const value = params[name];
    return typeof value === "number" ? numberFormat.format(value) : String(value);
  });
}

// Numbers and dates in the conventions of the current language.
export const formatNumber = (value, options) => new Intl.NumberFormat(language, options).format(value);
export const formatDateTime = (date, options = { dateStyle: "short", timeStyle: "short" }) =>
  new Intl.DateTimeFormat(language, options).format(date);
