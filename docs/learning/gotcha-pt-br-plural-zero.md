---
name: Brazilian Portuguese plural rules put zero in "one"
description: Intl.PluralRules("pt-BR") returns "one" for 0, giving "0 tecla"; the app uses the pt-PT rules
type: project
category: gotcha
date: 2026-12-08
---

CLDR's Brazilian Portuguese rule makes 0 singular (`one`), so `t("lights.keyCount", { count: 0 })`
would print "0 tecla". Brazilian interfaces write "0 teclas".

**Problem/Context:** plural texts use `_one`/`_other` keys chosen by `Intl.PluralRules`.
**Why it matters:** every count shown in Portuguese would read wrong at zero.
**How to apply:** `web/i18n.js` maps `pt-BR` to the `pt-PT` plural rules (only 1 is singular). Keep it
when adding languages; check a new language's rule at 0, 1 and 2 with Node.
**Evidence:** `node -e` with `Intl.PluralRules`: pt-BR gives one,one,other for 0,1,2; pt-PT gives
other,one,other.
