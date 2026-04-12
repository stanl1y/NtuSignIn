# NTU Auto Sign-in/out

Automated attendance system for NTU (台大) using Playwright to handle SSO login and sign-in/out via the university portal.

## Project structure

| File | Purpose |
|------|---------|
| `ntu_sign_playwright.py` | **Main script** — Playwright-based, handles SSO login automatically |
| `ntu_sign.py` | Lightweight requests-based version (requires manual cookie) |
| `ntu_sign.sh` | Shell/curl version (requires manual cookie) |
| `capture_requests.js` | Browser console helper — intercepts AJAX calls for debugging |
| `setup_ubuntu_headless.sh` | System dependency installer for headless Ubuntu |
| `skip_dates.txt` | One date per line (YYYY-MM-DD) — cron skips these days |
| `crontab.txt` | Cron job definitions — restore with `crontab crontab.txt` |
| `.env` | Credentials (NTU_USERNAME, NTU_PASSWORD) — gitignored |
| `ntu_signout_analysis.md` | API reverse-engineering notes |

## Environment setup

```bash
conda create -n ntu_signin python=3.12 -y
conda activate ntu_signin
pip install -r requirements.txt
playwright install chromium
playwright install-deps chromium  # system libs (Ubuntu)
cp .env.example .env              # then fill in credentials
```

## Running

```bash
conda activate ntu_signin
python ntu_sign_playwright.py signin    # sign in
python ntu_sign_playwright.py signout   # sign out (with overtime confirmation)
python ntu_sign_playwright.py status    # check status
```

## Cron automation

The cron jobs run Mon-Fri at 08:00 (signin) and 17:00 (signout), skipping dates in `skip_dates.txt`. Restore with:

```bash
crontab crontab.txt
```

## Network requirement

Must run from NTU campus wired network (no Wi-Fi, no VPN).

## Key API endpoint

All operations POST to `https://my.ntu.edu.tw/attend/ajax/signInR2.ashx` with different `type` values (1=signin, 6=signout, OTC=overtime confirm, 3=query time, 4=query records).

## When modifying

- `handle_sso_login()` has multiple selector fallbacks for SSO page changes — update selectors if NTU changes their login page
- `.ntu_auth_state/` stores Playwright browser state to avoid re-login — gitignored, regenerated automatically
- The `--headed` flag is useful for debugging SSO login issues
