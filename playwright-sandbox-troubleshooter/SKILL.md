---
name: playwright-sandbox-troubleshooter
description: Use when asked to access, render, or test a URL (defaulting to https://secure.verizon.com/signin or any user-specified URL) with Playwright inside a LangSmith Fleet Computer Use sandbox, or when troubleshooting browser/Playwright/MCP network errors such as net::ERR_TUNNEL_CONNECTION_FAILED, proxy CONNECT failures (403/407/502), subdomain egress blocks, or sandbox TLS certificate issues. Automatically installs Playwright, Chromium, Linux shared libraries, and NSS CA certificates on initialization.
---

# Playwright Sandbox Runner & Tunnel Troubleshooter

Run headless Playwright (Chromium) inside a **LangSmith Fleet Computer Use** Linux sandbox (`Ubuntu 22.04 / 24.04 / 26.04` or `Debian`) to load a target URL (default: `https://secure.verizon.com/signin`, or any specified URL) and diagnose proxy/tunnel failures such as `net::ERR_TUNNEL_CONNECTION_FAILED`.

## Guardrails

- **Never expose secrets:** Always redact any `username:password@` credentials or `Authorization` / `Proxy-Authorization` headers before printing environment variables or `curl` traces.
- **Respect sandbox & origin boundaries:** Do not attempt to bypass sandbox egress restrictions, proxy access controls, CAPTCHAs, or anti-bot challenges. If an egress proxy blocks `CONNECT` (`403`) or an origin presents a WAF/CAPTCHA challenge, stop and report the exact layer, HTTP status code, and sanctioned configuration fix.

---

## Workflow

Execute these steps in order using your Computer Use bash/shell execution tool.

### Step 1: Initialize Playwright, Chromium, System Libraries & NSS CA Store

First, check if the bundled `scripts/init_playwright.sh` exists next to this `SKILL.md`. If this skill was pasted directly into the LangSmith Fleet UI without auxiliary files, materialize `/opt/playwright-skill/init_playwright.sh` and run it.

Initialization is **idempotent**: the first run on a fresh computer installs Ubuntu/Debian shared libraries (`t64`-aware for Ubuntu 24.04/26.04), creates `/opt/playwright-skill/.venv`, installs `playwright` + Chromium into `/opt/playwright-skill/ms-playwright`, and imports any sandbox proxy CA certificates into Chromium's Linux NSS database (`$HOME/.pki/nssdb`). Subsequent runs complete in under 1 second.

```bash
set -euo pipefail

# Locate bundled script if mounted with skill directory, otherwise create /opt/playwright-skill/scripts/init_playwright.sh
SKILL_INIT=""
for candidate in \
  "./scripts/init_playwright.sh" \
  "./skills/playwright-sandbox-troubleshooter/scripts/init_playwright.sh" \
  "/skills/playwright-sandbox-troubleshooter/scripts/init_playwright.sh" \
  "$HOME/.agents/skills/playwright-sandbox-troubleshooter/scripts/init_playwright.sh" \
  "/app/skills/playwright-sandbox-troubleshooter/scripts/init_playwright.sh"; do
  if [ -f "$candidate" ]; then
    SKILL_INIT="$candidate"
    break
  fi
done
if [ -z "$SKILL_INIT" ]; then
  SKILL_INIT="$(find /skills /app /workspace "$HOME" . -maxdepth 5 -path "*/playwright-sandbox-troubleshooter/scripts/init_playwright.sh" 2>/dev/null | head -n 1 || true)"
fi

if [ -z "$SKILL_INIT" ]; then
  mkdir -p /opt/playwright-skill/scripts 2>/dev/null || sudo mkdir -p /opt/playwright-skill/scripts
  SKILL_INIT="/opt/playwright-skill/scripts/init_playwright.sh"
  cat <<'EOF_INIT' > "$SKILL_INIT"
#!/usr/bin/env bash
set -euo pipefail

SKILL_RUNTIME_DIR="${PLAYWRIGHT_SKILL_DIR:-/opt/playwright-skill}"
if [ "$(id -u)" -ne 0 ] && [ ! -w "/opt" ] && ! command -v sudo >/dev/null 2>&1; then
  SKILL_RUNTIME_DIR="${HOME}/.cache/playwright-skill"
fi

VENV_DIR="${SKILL_RUNTIME_DIR}/.venv"
BROWSERS_DIR="${PLAYWRIGHT_BROWSERS_PATH:-${SKILL_RUNTIME_DIR}/ms-playwright}"
export PLAYWRIGHT_BROWSERS_PATH="${BROWSERS_DIR}"

run_privileged() {
  if [ "$(id -u)" -eq 0 ]; then "$@"; elif command -v sudo >/dev/null 2>&1; then sudo -E "$@"; else "$@"; fi
}

check_ready() {
  [ -x "${VENV_DIR}/bin/python" ] || return 1
  local chromium_bin
  chromium_bin="$(
    PLAYWRIGHT_BROWSERS_PATH="${BROWSERS_DIR}" "${VENV_DIR}/bin/python" - <<'PY' 2>/dev/null || true
import os, sys
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    exe = p.chromium.executable_path
    if os.path.exists(exe):
        print(exe)
        sys.exit(0)
sys.exit(1)
PY
  )"
  [ -n "${chromium_bin}" ] && [ -x "${chromium_bin}" ] || return 1
  if command -v ldd >/dev/null 2>&1 && ldd "${chromium_bin}" 2>/dev/null | grep -q "not found"; then
    return 1
  fi
  return 0
}

sync_nss_ca_store() {
  command -v certutil >/dev/null 2>&1 || return 0
  local nss_dir="${HOME:-/root}/.pki/nssdb"
  mkdir -p "${nss_dir}"
  [ -f "${nss_dir}/cert9.db" ] || certutil -d "sql:${nss_dir}" -N --empty-password >/dev/null 2>&1 || true

  local cert_candidates=()
  if [ -d "/usr/local/share/ca-certificates" ]; then
    while IFS= read -r -d '' crt; do cert_candidates+=("${crt}"); done < <(
      find /usr/local/share/ca-certificates -type f \( -name "*.crt" -o -name "*.pem" \) -print0 2>/dev/null || true
    )
  fi
  for env_var in SSL_CERT_FILE REQUESTS_CA_BUNDLE NODE_EXTRA_CA_CERTS; do
    local val
    val="$(printenv "${env_var}" 2>/dev/null || true)"
    if [ -n "${val}" ] && [ -f "${val}" ] && [ "${val}" != "/etc/ssl/certs/ca-certificates.crt" ]; then
      cert_candidates+=("${val}")
    fi
  done
  if [ "${#cert_candidates[@]}" -gt 0 ]; then
    for crt in "${cert_candidates[@]}"; do
      [ -f "${crt}" ] || continue
      local nick="sandbox-ca-$(basename "${crt}")"
      certutil -d "sql:${nss_dir}" -D -n "${nick}" >/dev/null 2>&1 || true
      certutil -d "sql:${nss_dir}" -A -t "CT,C,C" -n "${nick}" -i "${crt}" >/dev/null 2>&1 || true
    done
  fi
}

install_apt_packages() {
  command -v apt-get >/dev/null 2>&1 || return 0
  export DEBIAN_FRONTEND=noninteractive
  run_privileged apt-get update -qq
  pick_pkg() {
    for c in "$@"; do if apt-cache show "$c" >/dev/null 2>&1; then echo "$c"; return 0; fi; done
  }
  local pkgs=(
    ca-certificates curl dnsutils openssl libnss3 libnss3-tools libnspr4 libdrm2
    libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1
    libpango-1.0-0 libcairo2 libxshmfence1 libx11-xcb1 libxcb-dri3-0 fonts-liberation
  )
  for pair in \
    "libatk1.0-0t64 libatk1.0-0" "libatk-bridge2.0-0t64 libatk-bridge2.0-0" \
    "libcups2t64 libcups2" "libasound2t64 libasound2" \
    "libatspi2.0-0t64 libatspi2.0-0" "libgtk-3-0t64 libgtk-3-0"; do
    chosen="$(pick_pkg $pair)"
    [ -n "$chosen" ] && pkgs+=("$chosen")
  done
  local valid=()
  for p in "${pkgs[@]}"; do apt-cache show "$p" >/dev/null 2>&1 && valid+=("$p"); done
  [ "${#valid[@]}" -gt 0 ] && run_privileged apt-get install -y -qq --no-install-recommends "${valid[@]}"
}

if check_ready; then
  sync_nss_ca_store
  echo "[init_playwright] READY (cached): ${VENV_DIR}/bin/python"
  exit 0
fi

run_privileged mkdir -p "${SKILL_RUNTIME_DIR}" "${BROWSERS_DIR}"
[ "$(id -u)" -ne 0 ] && run_privileged chown -R "$(id -u):$(id -g)" "${SKILL_RUNTIME_DIR}" || true
install_apt_packages

if command -v uv >/dev/null 2>&1; then
  uv venv --allow-existing "${VENV_DIR}"
  uv pip install --python "${VENV_DIR}/bin/python" --quiet "playwright>=1.49.0" "certifi"
else
  python3 -m venv "${VENV_DIR}"
  "${VENV_DIR}/bin/pip" install --quiet --upgrade pip "playwright>=1.49.0" "certifi"
fi

PLAYWRIGHT_BROWSERS_PATH="${BROWSERS_DIR}" "${VENV_DIR}/bin/playwright" install chromium
run_privileged env PLAYWRIGHT_BROWSERS_PATH="${BROWSERS_DIR}" "${VENV_DIR}/bin/playwright" install-deps chromium >/dev/null 2>&1 || true
sync_nss_ca_store
check_ready && echo "[init_playwright] SUCCESS: ${VENV_DIR}/bin/python"
EOF_INIT
  chmod +x "$SKILL_INIT"
fi

bash "$SKILL_INIT"
```

---

### Step 2: Run Playwright Navigation & Multi-Layer Tunnel Diagnostics

Run `scripts/playwright_probe.py` against the requested URL (defaults to `https://secure.verizon.com/signin` and compares against baseline `https://www.verizon.com` to isolate subdomain-specific proxy behavior).

If `scripts/playwright_probe.py` is already mounted with this skill, execute it directly; otherwise write it to `/opt/playwright-skill/scripts/playwright_probe.py` first.

**CLI Arguments:**
- `--url "<target_url>"` — URL to open and diagnose (default: `https://secure.verizon.com/signin`).
- `--baseline-url "<url>"` — Comparison URL on the main domain (auto-derived if omitted, e.g., `https://www.verizon.com`; pass `--no-baseline` to skip).
- `--proxy-bypass "<hosts>"` — Optional comma-separated hosts to append to `NO_PROXY` in Playwright's `proxy.bypass` config.
- `--ignore-https-errors` — Diagnostic-only flag to check whether an untrusted proxy MITM CA certificate is causing TLS failure after `CONNECT 200`.
- `--out-dir /tmp/pw_diagnostics` — Output folder for `report.json`, `target_screenshot.png`, `target_page.html`, and `target_netlog.json`.

**Execution command (when `scripts/playwright_probe.py` is bundled):**
```bash
PY_BIN="/opt/playwright-skill/.venv/bin/python"
[ -x "$PY_BIN" ] || PY_BIN="$HOME/.cache/playwright-skill/.venv/bin/python"
export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-$(dirname "$(dirname "$PY_BIN")")/ms-playwright}"

PROBE_SCRIPT=""
for candidate in \
  "./scripts/playwright_probe.py" \
  "./skills/playwright-sandbox-troubleshooter/scripts/playwright_probe.py" \
  "/skills/playwright-sandbox-troubleshooter/scripts/playwright_probe.py" \
  "$HOME/.agents/skills/playwright-sandbox-troubleshooter/scripts/playwright_probe.py" \
  "/app/skills/playwright-sandbox-troubleshooter/scripts/playwright_probe.py" \
  "/opt/playwright-skill/scripts/playwright_probe.py"; do
  if [ -f "$candidate" ]; then
    PROBE_SCRIPT="$candidate"
    break
  fi
done
if [ -z "$PROBE_SCRIPT" ]; then
  PROBE_SCRIPT="$(find /skills /app /workspace "$HOME" . -maxdepth 5 -path "*/playwright-sandbox-troubleshooter/scripts/playwright_probe.py" 2>/dev/null | head -n 1 || true)"
fi

"$PY_BIN" "$PROBE_SCRIPT" --url "${TARGET_URL:-https://secure.verizon.com/signin}" --out-dir /tmp/pw_diagnostics
```

*(Fallback if `PROBE_SCRIPT` is empty because `SKILL.md` was pasted standalone without `scripts/`):* Write a Python probe script to `/opt/playwright-skill/scripts/playwright_probe.py` that performs:
1. **Redacted Env & DNS Check:** Log `HTTPS_PROXY`, `HTTP_PROXY`, `NO_PROXY`, `SSL_CERT_FILE` (masking any `user:pass@`), and `socket.getaddrinfo(host, 443)`.
2. **Raw `curl -sS -I -v` Probe:** Run against baseline and target URLs to extract the raw `CONNECT <host>:443` HTTP status code (`200`, `403`, `407`, `502`, `504`) that Chromium hides behind `net::ERR_TUNNEL_CONNECTION_FAILED` (`-111`).
3. **Instrumented Playwright Run:** Parse `HTTPS_PROXY`/`HTTP_PROXY` + `NO_PROXY` into Playwright's structured `proxy={"server": ..., "username": ..., "password": ..., "bypass": ...}` launch option (never leave credentials inline in `server`), pass `args=["--no-sandbox", "--disable-dev-shm-usage", "--log-net-log=/tmp/pw_diagnostics/target_netlog.json"]`, attach `page.on("console")`, `page.on("requestfailed")` (recording `is_navigation_request()` and `resource_type`), and `page.on("response")`, call `page.goto(url, wait_until="domcontentloaded")`, wait `2500ms`, and save `/tmp/pw_diagnostics/target_screenshot.png` and `/tmp/pw_diagnostics/report.json`.

---

### Step 3: Interpret the Diagnostic Verdict & Report Findings

Inspect the JSON summary printed to `stdout` (and `/tmp/pw_diagnostics/report.json` + `/tmp/pw_diagnostics/target_screenshot.png` if needed) and present a clear root-cause report:

| Verdict Code | What Happened | Recommended Action |
| :--- | :--- | :--- |
| `REACHABLE_OK` | Target URL loaded cleanly in Playwright inside the Fleet sandbox. | If `@playwright/mcp` previously failed on this URL, `@playwright/mcp` was missing structured proxy config (`--config` JSON splitting `username`/`password`/`bypass`) or Linux NSS CA certs (`$HOME/.pki/nssdb`). |
| `MAIN_PAGE_OK_SUBRESOURCE_TUNNEL_BLOCKED` | The main page (`https://secure.verizon.com/signin`) loaded (`200`), and `ERR_TUNNEL_CONNECTION_FAILED` came from an embedded 3rd-party iframe/script/beacon. | Inspect `target_screenshot.png`. If the sign-in UI rendered, the blocked beacon is non-fatal. If required login assets are missing, allowlist the specific secondary hosts listed in `tunnel_failed_requests`. |
| `SANDBOX_OR_CORPORATE_PROXY_CONNECT_403` | `curl` and Chromium show the proxy returned **`HTTP 403 Forbidden` on `CONNECT <host>:443`** (while baseline `www.*` returned `200`). | Add the subdomain (e.g. `secure.verizon.com` or `*.verizon.com`) to the **LangSmith Sandbox Auth Proxy / Fleet access profile** or corporate forward-proxy egress allowlist, or verify whether auth subdomains (`secure.*`, `login.*`) are blocked by policy. |
| `PROXY_AUTHENTICATION_REQUIRED_407` | Proxy returned **`HTTP 407`** on `CONNECT <host>:443`. | Configure proxy credentials in the sandbox forward-proxy config or Playwright `launchOptions.proxy` (`username`/`password`). |
| `PROXY_UPSTREAM_UNREACHABLE_OR_EDGE_DROP` | Proxy accepted the `CONNECT` attempt but returned **`502`/`503`/`504`** or dropped the socket. | Either the proxy cannot resolve split-horizon DNS for `<host>` (needs `NO_PROXY` / internal routing in self-hosted setups) or `<host>`'s hardened auth edge dropped the cloud sandbox egress IP at TCP connect time. |
| `PLAYWRIGHT_PROXY_CONFIG_MISMATCH` | `curl` reached `<host>` (`CONNECT 200`), while Chromium failed with `ERR_TUNNEL_CONNECTION_FAILED`. | Inspect `netlog_summary.tunnel_header_events` in `report.json`; align Playwright's `proxy.server` and `proxy.bypass` with the shell's `HTTPS_PROXY` and `NO_PROXY`. |
| `TLS_CERTIFICATE_TRUST_FAILURE` | `CONNECT 200` succeeded, followed by `ERR_CERT_AUTHORITY_INVALID`. | Ensure the sandbox/corporate proxy root CA is installed in `/usr/local/share/ca-certificates/` and imported into `$HOME/.pki/nssdb` via `certutil`. |
| `TUNNEL_OK_ORIGIN_WAF_OR_CHALLENGE` | Proxy tunnel and TLS succeeded, and the origin server returned `403 Access Denied` / bot challenge. | Report that proxy tunneling works and the block is at the origin WAF/CDN layer (e.g. cloud IP reputation). Stop cleanly without attempting to solve or bypass any challenge. |
