# google-scholar-camofox

Hermes skill + small CLI for Google Scholar through a local `camofox-browser` REST server.

Google Scholar has no public API. This tool opens real Google Scholar pages in camofox-browser and extracts result data with `/tabs/:tabId/evaluate`.

## Requirements

1. Install and run `camofox-browser`.

   References:

   - https://github.com/jo-inc/camofox-browser
   - https://hermes-agent.nousresearch.com/docs/zh-Hans/user-guide/features/browser#camofox-%E6%9C%AC%E5%9C%B0%E6%A8%A1%E5%BC%8F

   Typical local check:

   ```bash
   curl http://127.0.0.1:9377/health
   ```

2. Configure `.env` from the template:

   ```bash
   cp .env.example .env
   $EDITOR .env
   ```

   Required:

   ```bash
   CAMOFOX_URL=http://127.0.0.1:9377
   CAMOFOX_API_KEY=...
   ```

   `CAMOFOX_API_KEY` must match the running camofox-browser server because this CLI uses `/evaluate`.

## Usage

Run from this repository root:

```bash
python3 scripts/gs.py --help
```

Examples:

```bash
python3 scripts/gs.py search deep learning in geoscience
python3 scripts/gs.py --format json --num 5 search deep learning in geoscience
python3 scripts/gs.py advanced cancer --publication Nature --year-from 2020
python3 scripts/gs.py cited-by 2960712678066186980
python3 scripts/gs.py cited-by 2960712678066186980 --within retrieval
python3 scripts/gs.py related 5Gohgn6QFikJ
python3 scripts/gs.py versions 2960712678066186980
python3 scripts/gs.py bibtex 5Gohgn6QFikJ
```

## IDs

Google Scholar exposes multiple IDs. Do not mix them:

| Field | Source | Use |
|---|---|---|
| `dataCid` | result DOM `data-cid` | `related`, `bibtex` |
| `citedBy.id` | `cites=` from Cited by link | `cited-by` |
| `versions.id` | `cluster=` from All versions link | `versions` |

## Hermes skill install

This repository itself is the skill directory. To use it from Hermes, symlink it into the Hermes skills tree:

```bash
ln -s /path/to/google-scholar-camofox ~/.hermes/skills/research/google-scholar-camofox
```

In this environment it is installed as:

```text
~/.hermes/skills/research/google-scholar-camofox -> /home/hermes/google-scholar-camofox
```

## Notes

- The CLI currently requires `/evaluate`; it does not implement snapshot fallback.
- Keep `GS_USER_ID` stable to reuse camofox-browser persisted cookies/storage.
- Tabs are closed after each command unless `--keep-tab` or `--tab-id` is used.
- If Scholar shows CAPTCHA, run with `--keep-tab`, solve it in the browser/VNC, then retry.
