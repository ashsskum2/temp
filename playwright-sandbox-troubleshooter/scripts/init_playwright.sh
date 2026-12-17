#!/usr/bin/env bash
# Idempotent Playwright + Chromium initializer for LangSmith Fleet Computer Use sandboxes
# Supports Ubuntu 22.04 / 24.04 / 26.04 (Fleet system/default:latest) and Debian 11/12.

set -euo pipefail

SKILL_RUNTIME_DIR="${PLAYWRIGHT_SKILL_DIR:-/opt/playwright-skill}"
# Fallback to user cache directory if /opt is not writable and sudo is unavailable
if [ "$(id -u)" -ne 0 ] && [ ! -w "/opt" ] && ! command -v sudo >/dev/null 2>&1; then
  SKILL_RUNTIME_DIR="${HOME}/.cache/playwright-skill"
fi

VENV_DIR="${SKILL_RUNTIME_DIR}/.venv"
BROWSERS_DIR="${PLAYWRIGHT_BROWSERS_PATH:-${SKILL_RUNTIME_DIR}/ms-playwright}"
export PLAYWRIGHT_BROWSERS_PATH="${BROWSERS_DIR}"

run_privileged() {
  if [ "$(id -u)" -eq 0 ]; then
    "$@"
  elif command -v sudo >/dev/null 2>&1; then
    sudo -E "$@"
  else
    "$@"
  fi
}

check_ready() {
  if [ ! -x "${VENV_DIR}/bin/python" ]; then
    return 1
  fi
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
  if [ -z "${chromium_bin}" ] || [ ! -x "${chromium_bin}" ]; then
    return 1
  fi
  if command -v ldd >/dev/null 2>&1; then
    if ldd "${chromium_bin}" 2>/dev/null | grep -q "not found"; then
      return 1
    fi
  fi
  return 0
}

sync_nss_ca_store() {
  # Linux Chromium reads trusted root CAs from sql:$HOME/.pki/nssdb rather than
  # /etc/ssl/certs/ca-certificates.crt. Import any custom sandbox/corporate proxy CAs.
  if ! command -v certutil >/dev/null 2>&1; then
    return 0
  fi
  local nss_dir="${HOME:-/root}/.pki/nssdb"
  mkdir -p "${nss_dir}"
  if [ ! -f "${nss_dir}/cert9.db" ]; then
    certutil -d "sql:${nss_dir}" -N --empty-password >/dev/null 2>&1 || true
  fi

  local cert_candidates=()
  if [ -d "/usr/local/share/ca-certificates" ]; then
    while IFS= read -r -d '' crt; do
      cert_candidates+=("${crt}")
    done < <(find /usr/local/share/ca-certificates -type f \( -name "*.crt" -o -name "*.pem" \) -print0 2>/dev/null || true)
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
      local nick
      nick="sandbox-ca-$(basename "${crt}")"
      certutil -d "sql:${nss_dir}" -D -n "${nick}" >/dev/null 2>&1 || true
      certutil -d "sql:${nss_dir}" -A -t "CT,C,C" -n "${nick}" -i "${crt}" >/dev/null 2>&1 || true
    done
  fi
}

install_apt_packages() {
  if ! command -v apt-get >/dev/null 2>&1; then
    return 0
  fi
  export DEBIAN_FRONTEND=noninteractive
  run_privileged apt-get update -qq

  # Pick t64 package variant on Ubuntu 24.04 / 26.04 when present, otherwise standard package name
  pick_pkg() {
    for candidate in "$@"; do
      if apt-cache show "${candidate}" >/dev/null 2>&1; then
        echo "${candidate}"
        return 0
      fi
    done
    return 0
  }

  local pkgs=(
    ca-certificates
    curl
    dnsutils
    openssl
    libnss3
    libnss3-tools
    libnspr4
    libdrm2
    libxkbcommon0
    libxcomposite1
    libxdamage1
    libxfixes3
    libxrandr2
    libgbm1
    libpango-1.0-0
    libcairo2
    libxshmfence1
    libx11-xcb1
    libxcb-dri3-0
    fonts-liberation
  )

  for pair in \
    "libatk1.0-0t64 libatk1.0-0" \
    "libatk-bridge2.0-0t64 libatk-bridge2.0-0" \
    "libcups2t64 libcups2" \
    "libasound2t64 libasound2" \
    "libatspi2.0-0t64 libatspi2.0-0" \
    "libgtk-3-0t64 libgtk-3-0"; do
    # shellcheck disable=SC2086
    chosen="$(pick_pkg ${pair})"
    if [ -n "${chosen}" ]; then
      pkgs+=("${chosen}")
    fi
  done

  local valid_pkgs=()
  for p in "${pkgs[@]}"; do
    if apt-cache show "${p}" >/dev/null 2>&1; then
      valid_pkgs+=("${p}")
    fi
  done

  if [ "${#valid_pkgs[@]}" -gt 0 ]; then
    run_privileged apt-get install -y -qq --no-install-recommends "${valid_pkgs[@]}"
  fi
}

echo "[init_playwright] Checking existing Playwright runtime in ${SKILL_RUNTIME_DIR}..."
if check_ready; then
  sync_nss_ca_store
  echo "[init_playwright] READY (cached). Python: ${VENV_DIR}/bin/python"
  exit 0
fi

echo "[init_playwright] Installing system packages & Chromium dependencies..."
run_privileged mkdir -p "${SKILL_RUNTIME_DIR}" "${BROWSERS_DIR}"
if [ "$(id -u)" -ne 0 ]; then
  run_privileged chown -R "$(id -u):$(id -g)" "${SKILL_RUNTIME_DIR}" || true
fi

install_apt_packages

echo "[init_playwright] Creating isolated Python virtual environment at ${VENV_DIR}..."
if command -v uv >/dev/null 2>&1; then
  uv venv --allow-existing "${VENV_DIR}"
  uv pip install --python "${VENV_DIR}/bin/python" --quiet "playwright>=1.49.0" "certifi"
else
  python3 -m venv "${VENV_DIR}"
  "${VENV_DIR}/bin/pip" install --quiet --upgrade pip
  "${VENV_DIR}/bin/pip" install --quiet "playwright>=1.49.0" "certifi"
fi

echo "[init_playwright] Downloading Playwright Chromium binary into ${BROWSERS_DIR}..."
PLAYWRIGHT_BROWSERS_PATH="${BROWSERS_DIR}" "${VENV_DIR}/bin/playwright" install chromium

# Attempt Playwright's built-in install-deps as an extra safeguard (non-fatal on Ubuntu 26.04)
run_privileged env PLAYWRIGHT_BROWSERS_PATH="${BROWSERS_DIR}" "${VENV_DIR}/bin/playwright" install-deps chromium >/dev/null 2>&1 || true

sync_nss_ca_store

if check_ready; then
  echo "[init_playwright] SUCCESS. Playwright + Chromium initialized."
  echo "[init_playwright] Python executable: ${VENV_DIR}/bin/python"
  echo "[init_playwright] PLAYWRIGHT_BROWSERS_PATH: ${BROWSERS_DIR}"
else
  echo "[init_playwright] ERROR: Chromium binary or shared libraries failed post-install check." >&2
  exit 1
fi
