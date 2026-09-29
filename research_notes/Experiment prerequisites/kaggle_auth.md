# Kaggle API authentication (checked 2026-09-28)

| Fact | Status | Source |
|---|---|---|
| Create credentials at https://www.kaggle.com/settings/api ("Generate New Token") | VERIFIED | github.com/Kaggle/kaggle-api docs/README.md |
| Options: `kaggle auth login` (browser OAuth, recommended); env var `KAGGLE_API_TOKEN`; token file `~/.kaggle/access_token`; legacy `~/.kaggle/kaggle.json` | VERIFIED | same |
| File permissions are not specified by the docs; we use `chmod 600` anyway | VERIFIED (not in the docs) / our rule | same |
| The Kaggle CLI needs Python 3.11+ (our .venv is 3.12) | VERIFIED | same |

Rule: the token lives only in `~/.kaggle/` (outside the project). It is never logged, never copied into `data/`, experiments or the Candor export. The builder checks it with a harmless call (e.g. listing the dataset's files) and never prints the token.
