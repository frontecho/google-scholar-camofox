---
name: google-scholar-camofox
description: "Use when searching Google Scholar through a local camofox-browser REST server: keyword/advanced search, cited-by pages, related articles, versions, and BibTeX export."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [research, google-scholar, camofox, literature-search]
    related_skills: [research-workflows, browser-automation-troubleshooting]
---

# Google Scholar via camofox-browser

## Overview

This skill is a small CLI wrapper around a local `camofox-browser` REST server. Google Scholar has no public API; the CLI opens real Scholar pages and extracts DOM data with `/tabs/:tabId/evaluate`.

Run commands from this skill directory:

```bash
cd /path/to/google-scholar-camofox
python3 scripts/gs.py --help
```

## Files

```text
SKILL.md
.env                         # local config
.env.example                 # config template
scripts/gs.py                # CLI
references/design-notes.md   # implementation rules and ID semantics
```

## Config

`.env` is read relative to `scripts/gs.py`:

```bash
CAMOFOX_URL=http://127.0.0.1:9377
CAMOFOX_API_KEY=...
GS_USER_ID=google-scholar-camofox
GS_SESSION_KEY=google-scholar
GS_HL=en
GS_NUM=10
GS_DELAY=1
GS_TIMEOUT=45
```

Notes:

- `CAMOFOX_API_KEY` is required because extraction uses `/evaluate`.
- `GS_USER_ID` controls cookie/storage persistence in camofox-browser. Keep it stable.
- `GS_SESSION_KEY` only groups tabs.
- The CLI creates a tab per command and closes it unless `--keep-tab` or `--tab-id` is used.

## Commands

Keyword search:

```bash
python3 scripts/gs.py search deep learning in geoscience
python3 scripts/gs.py --format json --num 5 search deep learning in geoscience
```

Advanced search:

```bash
python3 scripts/gs.py advanced cancer --publication Nature --year-from 2020
python3 scripts/gs.py --sort date advanced transformer --author Vaswani
```

Cited-by, related, versions, BibTeX:

```bash
python3 scripts/gs.py cited-by 2960712678066186980
python3 scripts/gs.py cited-by 2960712678066186980 --within retrieval
python3 scripts/gs.py related 5Gohgn6QFikJ
python3 scripts/gs.py versions 2960712678066186980
python3 scripts/gs.py bibtex 5Gohgn6QFikJ
```

Global options:

| Option | Meaning |
|---|---|
| `--format text|json` | Output format; default `text`. |
| `--num N` | Scholar `num` parameter. |
| `--start N` | Scholar result offset; page 2 is usually `--start 10`. |
| `--sort date` | Adds `scisbd=1`. |
| `--hl LANG` | Scholar UI language, e.g. `en`, `zh-CN`. |
| `--keep-tab` | Do not close the new tab. Useful for CAPTCHA/debugging. |
| `--tab-id ID` | Reuse an existing camofox tab. |

Advanced-search options:

| Option | Scholar parameter |
|---|---|
| positional query | `q` |
| `--author` | `as_sauthors` |
| `--publication` | `as_publication` |
| `--year-from` | `as_ylo` |
| `--year-to` | `as_yhi` |
| `--exact` | `as_epq` |
| `--or-words` | `as_oq` |
| `--exclude` | `as_eq` |
| `--title-only` | `as_occt=title` |

## Scholar URLs Used

```text
Search:     /scholar?q=...&as_sdt=0,5
Advanced:   /scholar?q=...&as_sauthors=...&as_publication=...&as_ylo=...
Cited-by:   /scholar?cites=<citesId>&as_sdt=2005&sciodt=0,5
Within:     /scholar?cites=<citesId>&q=<term>&as_sdt=2005&sciodt=0,5
Related:    /scholar?q=related:<dataCid>:scholar.google.com/&as_sdt=0,5
Versions:   /scholar?cluster=<clusterId>&as_sdt=0,5
BibTeX:     /scholar?q=info:<dataCid>:scholar.google.com/&output=cite
```

## IDs

Do not treat Google Scholar IDs as interchangeable:

| Field | Source | Use |
|---|---|---|
| `dataCid` | result DOM attribute `data-cid` | `related`, `bibtex` |
| `citedBy.id` | `cites=` from the Cited by link | `cited-by` |
| `versions.id` | `cluster=` from the All versions link | `versions` |
| `related.id` | `related:<id>:scholar.google.com` | usually same as `dataCid` |

`related` and `bibtex` need `dataCid` such as `5Gohgn6QFikJ`. `cited-by` and `versions` need numeric IDs such as `2960712678066186980`.

## Extracted Fields

JSON output contains:

```text
url, totalText, parentTitle, start, count, tabId, results[]
results[]: n, title, url, meta, snippet, dataCid, fullText, citedBy, related, versions
```

`fullText.url` is only the PDF/HTML link Scholar shows on the result page. Absence of this field does not prove no PDF exists.

## Camofox API Used

| Step | Endpoint |
|---|---|
| Create tab | `POST /tabs` |
| Navigate existing tab | `POST /tabs/:tabId/navigate` |
| Extract DOM | `POST /tabs/:tabId/evaluate` |
| Close tab | `DELETE /tabs/:tabId?userId=...` |

`snapshot` is not used by this CLI. It is useful for debugging page structure, but current extraction requires `/evaluate`.

## CAPTCHA

If Scholar asks for verification, run with `--keep-tab`, solve CAPTCHA in the browser/VNC, then retry. Keep `GS_USER_ID` unchanged so cookies/storage persist.

## Smoke Test

```bash
cd /path/to/google-scholar-camofox
python3 -m py_compile scripts/gs.py
python3 scripts/gs.py --num 1 search attention is all you need
python3 scripts/gs.py --format json --num 1 cited-by 2960712678066186980
python3 scripts/gs.py bibtex 5Gohgn6QFikJ
```
