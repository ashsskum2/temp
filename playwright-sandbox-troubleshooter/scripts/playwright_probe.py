#!/usr/bin/env python3
"""
Playwright URL Runner & Tunnel Troubleshooter for LangSmith Fleet Computer Use Sandboxes.

Runs a 4-phase diagnostic and browser access workflow for a target URL
(default: https://secure.verizon.com/signin) compared against an optional
baseline URL (default: https://www.verizon.com):
  1. Sandbox network, DNS, CA bundle, and proxy environment audit (credentials redacted).
  2. Raw curl -Iv HTTP CONNECT probe to expose proxy status codes hidden by Chromium (-111).
  3. Instrumented Playwright Chromium navigation with structured proxy/NO_PROXY mapping,
     console & requestfailed tracking, full-page screenshot, and Chromium NetLog capture.
  4. Automated root-cause verdict distinguishing main-document tunnel blocks, subresource
     blocks, proxy auth (407), upstream failures (502/504), TLS CA issues, and origin WAF responses.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit, urlunsplit


DEFAULT_TARGET_URL = "https://secure.verizon.com/signin"
DEFAULT_VERIZON_BASELINE = "https://www.verizon.com"

PROXY_ENV_KEYS = (
    "HTTPS_PROXY",
    "https_proxy",
    "HTTP_PROXY",
    "http_proxy",
    "ALL_PROXY",
    "all_proxy",
    "NO_PROXY",
    "no_proxy",
)

CA_ENV_KEYS = (
    "SSL_CERT_FILE",
    "SSL_CERT_DIR",
    "REQUESTS_CA_BUNDLE",
    "CURL_CA_BUNDLE",
    "NODE_EXTRA_CA_CERTS",
)

CHALLENGE_PATTERNS = (
    re.compile(r"access denied", re.I),
    re.compile(r"edgesuite\.net", re.I),
    re.compile(r"verify you are human", re.I),
    re.compile(r"captcha", re.I),
    re.compile(r"cf-turnstile|hcaptcha|g-recaptcha", re.I),
)


def redact_proxy_url(raw: str | None) -> str | None:
    """Mask any embedded credentials in a proxy URL before logging."""
    if not raw:
        return raw
    try:
         candidate = raw if "://" in raw else f"http://{raw}"
         parsed = urlsplit(candidate)
         if parsed.username or parsed.password:
             host_port = parsed.hostname or ""
             if parsed.port:
                 host_port = f"{host_port}:{parsed.port}"
             redacted_netloc = f"***:***@{host_port}"
             scheme = parsed.scheme if "://" in raw else ""
             if scheme:
                 return urlunsplit((scheme, redacted_netloc, parsed.path, parsed.query, parsed.fragment))
             return redacted_netloc
    except Exception:
        return re.sub(r"://([^/@]+)@", "://***:***@", raw)
    return raw


def build_playwright_proxy_config(extra_bypass: str | None = None) -> dict[str, str] | None:
    """
    Convert environment HTTPS_PROXY / HTTP_PROXY / NO_PROXY into Playwright's
    explicit proxy dictionary (splitting username/password out of server URL).
    """
    raw_proxy = (
        os.environ.get("HTTPS_PROXY")
        or os.environ.get("https_proxy")
        or os.environ.get("HTTP_PROXY")
        or os.environ.get("http_proxy")
        or os.environ.get("ALL_PROXY")
        or os.environ.get("all_proxy")
    )
    if not raw_proxy:
        return None

    candidate = raw_proxy if "://" in raw_proxy else f"http://{raw_proxy}"
    parsed = urlsplit(candidate)
    if not parsed.hostname:
        return None

    host_port = parsed.hostname
    if parsed.port:
        host_port = f"{host_port}:{parsed.port}"
    server = f"{parsed.scheme or 'http'}://{host_port}"

    cfg: dict[str, str] = {"server": server}
    if parsed.username:
        cfg["username"] = unquote(parsed.username)
    if parsed.password:
        cfg["password"] = unquote(parsed.password)

    no_proxy = os.environ.get("NO_PROXY") or os.environ.get("no_proxy") or ""
    bypass_items = [item.strip() for item in no_proxy.split(",") if item.strip()]
    if extra_bypass:
        bypass_items.extend([item.strip() for item in extra_bypass.split(",") if item.strip()])
    if bypass_items:
        # Deduplicate while preserving order
        seen: set[str] = set()
        deduped = [x for x in bypass_items if not (x in seen or seen.add(x))]
        cfg["bypass"] = ",".join(deduped)

    return cfg


def derive_default_baseline(target_url: str) -> str | None:
    parsed = urlsplit(target_url)
    host = (parsed.hostname or "").lower()
    if not host:
        return None
    if host.endswith(".verizon.com") or host == "verizon.com":
        if host == "www.verizon.com":
            return None
        return DEFAULT_VERIZON_BASELINE
    parts = host.split(".")
    if len(parts) >= 3 and parts[0] != "www":
        base_domain = ".".join(parts[-2:])
        return f"{parsed.scheme or 'https'}://www.{base_domain}"
    return None


def audit_environment(urls: list[str]) -> dict[str, Any]:
    proxy_env = {
        k: redact_proxy_url(os.environ.get(k))
        for k in PROXY_ENV_KEYS
        if os.environ.get(k) is not None
    }
    ca_env = {
        k: os.environ.get(k)
        for k in CA_ENV_KEYS
        if os.environ.get(k) is not None
    }

    resolv_servers: list[str] = []
    resolv_path = Path("/etc/resolv.conf")
    if resolv_path.exists():
        for line in resolv_path.read_text(errors="replace").splitlines():
            line = line.strip()
            if line.startswith("nameserver"):
                resolv_servers.append(line)

    dns_checks: dict[str, Any] = {}
    for u in urls:
        host = urlsplit(u).hostname
        if not host or host in dns_checks:
            continue
        try:
            infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
            ips = sorted({info[4][0] for info in infos})
            dns_checks[host] = {"resolved": True, "ips": ips[:6]}
        except Exception as exc:
            dns_checks[host] = {
                "resolved": False,
                "error": str(exc),
                "note": "Local DNS lookup failed (common in proxy-only sandboxes where proxy resolves CONNECT hosts).",
            }

    nss_db = Path.home() / ".pki" / "nssdb" / "cert9.db"
    sys_ca = Path("/etc/ssl/certs/ca-certificates.crt")

    return {
        "platform": platform.platform(),
        "python": sys.version.split()[0],
        "proxy_env_redacted": proxy_env,
        "ca_env": ca_env,
        "system_ca_bundle_exists": sys_ca.exists(),
        "chromium_nss_db_exists": nss_db.exists(),
        "dns_nameservers": resolv_servers,
        "dns_resolution": dns_checks,
    }


def run_curl_connect_probe(url: str, timeout_sec: int = 20) -> dict[str, Any]:
    """
    Use `curl -Iv` to expose the exact HTTP CONNECT tunnel status code and TLS issuer
    that Chromium hides behind `net::ERR_TUNNEL_CONNECTION_FAILED`.
    """
    cmd = [
        "curl",
        "-sS",
        "-I",
        "-v",
        "-L",
        "--max-redirs",
        "5",
        "--max-time",
        str(timeout_sec),
        "-A",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36",
        url,
    ]
    started = time.monotonic()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec + 5)
        elapsed_ms = int((time.monotonic() - started) * 1000)
        raw_trace = f"{proc.stderr}\n{proc.stdout}"
    except FileNotFoundError:
        return {"available": False, "error": "curl binary not installed"}
    except subprocess.TimeoutExpired:
        return {"available": True, "url": url, "timed_out": True, "return_code": -1}

    # Redact any Proxy-Authorization or Authorization lines from verbose curl output
    sanitized_lines: list[str] = []
    connect_requests: list[str] = []
    connect_responses: list[str] = []
    http_statuses: list[str] = []
    tls_issuers: list[str] = []
    proxy_hints: list[str] = []

    in_connect = False
    for raw_line in raw_trace.splitlines():
        if re.search(r"(Proxy-Authorization|Authorization):", raw_line, re.I):
            sanitized_lines.append("> [REDACTED AUTH HEADER]")
            continue
        line = redact_proxy_url(raw_line) or raw_line
        sanitized_lines.append(line)

        stripped = line.strip()
        if "Uses proxy env variable" in stripped or "Trying " in stripped:
            proxy_hints.append(stripped)
        if re.match(r"^>\s*CONNECT\s+\S+", stripped):
            connect_requests.append(stripped.lstrip("> ").strip())
            in_connect = True
        elif stripped.startswith("< HTTP/"):
            status_line = stripped.lstrip("< ").strip()
            if in_connect:
                connect_responses.append(status_line)
                in_connect = False
            else:
                http_statuses.append(status_line)
        elif "issuer:" in stripped.lower():
            tls_issuers.append(stripped.lstrip("* ").strip())

    last_connect_code: int | None = None
    if connect_responses:
        m = re.search(r"HTTP/\S+\s+(\d{3})", connect_responses[-1])
        if m:
            last_connect_code = int(m.group(1))
    if last_connect_code is None:
        m_fail = re.search(r"CONNECT tunnel failed,\s*response\s+(\d{3})", raw_trace, re.I)
        if m_fail:
            last_connect_code = int(m_fail.group(1))

    last_http_code: int | None = None
    if http_statuses:
        m = re.search(r"HTTP/\S+\s+(\d{3})", http_statuses[-1])
        if m:
            last_http_code = int(m.group(1))

    return {
        "available": True,
        "url": url,
        "return_code": proc.returncode,
        "elapsed_ms": elapsed_ms,
        "used_connect_tunnel": bool(connect_requests),
        "connect_requests": connect_requests,
        "connect_responses": connect_responses,
        "last_connect_status_code": last_connect_code,
        "origin_http_statuses": http_statuses,
        "last_origin_status_code": last_http_code,
        "tls_issuers": tls_issuers,
        "proxy_connection_hints": proxy_hints[:6],
        "trace_tail": "\n".join(sanitized_lines[-35:]),
    }


def parse_chromium_netlog(netlog_path: Path, target_host: str | None) -> dict[str, Any]:
    """Extract tunnel response headers and proxy errors from Chromium's NetLog JSON."""
    if not netlog_path.exists():
        return {"available": False}
    try:
        data = json.loads(netlog_path.read_text(errors="replace"))
    except Exception as exc:
        return {"available": False, "parse_error": str(exc)}

    constants = data.get("constants", {})
    event_types = {v: k for k, v in constants.get("logEventTypes", {}).items()}
    net_errors = {v: k for k, v in constants.get("netError", {}).items()}

    tunnel_headers: list[Any] = []
    proxy_events: list[Any] = []
    negative_111_events: list[Any] = []

    for ev in data.get("events", []):
        ev_name = event_types.get(ev.get("type"), str(ev.get("type")))
        params = ev.get("params") or {}

        if ev_name in (
            "HTTP_TRANSACTION_SEND_TUNNEL_HEADERS",
            "HTTP_TRANSACTION_READ_TUNNEL_RESPONSE_HEADERS",
        ):
            headers = params.get("headers") or []
            line1 = params.get("line") or ""
            joined = " | ".join([line1, *[str(h) for h in headers if not re.match(r"^(proxy-authorization|authorization):", str(h), re.I)]]).strip(" |")
            if not target_host or target_host.lower() in joined.lower() or ev_name == "HTTP_TRANSACTION_READ_TUNNEL_RESPONSE_HEADERS":
                tunnel_headers.append({"event": ev_name, "summary": joined[:400]})

        if ev_name in ("PROXY_SERVICE_RESOLVED_PROXY_LIST", "HTTP_STREAM_JOB_CONTROLLER_PROXY_SERVER_RESOLVED"):
            proxy_events.append({"event": ev_name, "params": params})

        net_err = params.get("net_error")
        if net_err is not None and int(net_err) in (-111, -130, -127, -336):
            negative_111_events.append(
                {
                    "event": ev_name,
                    "net_error": net_err,
                    "net_error_name": net_errors.get(net_err, "UNKNOWN"),
                    "params": {k: v for k, v in params.items() if k != "headers"},
                }
            )

    return {
        "available": True,
        "proxy_resolution_events": proxy_events[-5:],
        "tunnel_header_events": tunnel_headers[-10:],
        "tunnel_error_events": negative_111_events[-10:],
    }


def run_playwright_navigation(
    url: str,
    out_dir: Path,
    label: str,
    proxy_cfg: dict[str, str] | None,
    timeout_ms: int = 30000,
    ignore_https_errors: bool = False,
    capture_artifacts: bool = True,
) -> dict[str, Any]:
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import sync_playwright

    netlog_path = out_dir / f"{label}_netlog.json"
    screenshot_path = out_dir / f"{label}_screenshot.png"
    html_path = out_dir / f"{label}_page.html"

    console_errors: list[dict[str, str]] = []
    failed_requests: list[dict[str, Any]] = []
    document_responses: list[dict[str, Any]] = []

    launch_args = [
        "--no-sandbox",
        "--disable-dev-shm-usage",
        f"--log-net-log={netlog_path}",
    ]

    result: dict[str, Any] = {
        "url": url,
        "label": label,
        "playwright_proxy_configured": (
            {k: ("***" if k in ("username", "password") else v) for k, v in proxy_cfg.items()}
            if proxy_cfg
            else None
        ),
        "ignore_https_errors": ignore_https_errors,
    }

    started = time.monotonic()
    with sync_playwright() as p:
        launch_kwargs: dict[str, Any] = {
            "headless": True,
            "args": launch_args,
        }
        if proxy_cfg:
            launch_kwargs["proxy"] = proxy_cfg

        browser = p.chromium.launch(**launch_kwargs)
        context = browser.new_context(
            ignore_https_errors=ignore_https_errors,
            viewport={"width": 1366, "height": 900},
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36"
            ),
        )
        page = context.new_page()

        def on_console(msg: Any) -> None:
            if msg.type in ("error", "warning"):
                loc = msg.location or {}
                console_errors.append(
                    {
                        "type": msg.type,
                        "text": msg.text[:500],
                        "location_url": str(loc.get("url") or ""),
                    }
                )

        def on_request_failed(req: Any) -> None:
            failed_requests.append(
                {
                    "url": req.url,
                    "method": req.method,
                    "resource_type": req.resource_type,
                    "is_navigation_request": req.is_navigation_request(),
                    "error_text": req.failure or "unknown",
                }
            )

        def on_response(resp: Any) -> None:
            if resp.request.is_navigation_request() or resp.request.resource_type in ("document", "iframe"):
                headers = resp.headers
                document_responses.append(
                    {
                        "url": resp.url,
                        "status": resp.status,
                        "resource_type": resp.request.resource_type,
                        "server": headers.get("server", ""),
                        "location": headers.get("location", ""),
                    }
                )

        page.on("console", on_console)
        page.on("requestfailed", on_request_failed)
        page.on("response", on_response)

        nav_error: str | None = None
        main_status: int | None = None
        try:
            response = page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            if response is not None:
                main_status = response.status
            # Brief settle window to catch post-DOM iframe/XHR tunnel failures without hanging on long-polling
            page.wait_for_timeout(2500)
        except PlaywrightError as exc:
            nav_error = str(exc)
        except Exception as exc:
            nav_error = f"{type(exc).__name__}: {exc}"

        elapsed_ms = int((time.monotonic() - started) * 1000)

        final_url = page.url
        title = ""
        text_preview = ""
        challenge_detected = False
        has_signin_fields = False

        if not nav_error or final_url not in ("about:blank", "chrome-error://chromewebdata/"):
            try:
                title = page.title()
            except Exception:
                title = ""
            try:
                body_text = page.locator("body").inner_text(timeout=3000)
                text_preview = re.sub(r"\s+", " ", body_text).strip()[:500]
            except Exception:
                text_preview = ""
            try:
                html_content = page.content()
                # Check for WAF / challenge pages (detect & report only — never interact with or bypass challenges)
                combined_check = f"{title}\n{text_preview}\n{html_content[:4000]}"
                if main_status in (403, 429, 503) or "access denied" in title.lower():
                    challenge_detected = any(p.search(combined_check) for p in CHALLENGE_PATTERNS)
                has_signin_fields = (
                    page.locator("input[type='password'], input[name*='user' i], input[id*='user' i], input[type='email']").count()
                    > 0
                )
                if capture_artifacts:
                    html_path.write_text(html_content, encoding="utf-8")
            except Exception:
                pass

            if capture_artifacts:
                try:
                    page.screenshot(path=str(screenshot_path), full_page=True)
                except Exception:
                    pass

        context.close()
        browser.close()

    netlog_summary = parse_chromium_netlog(netlog_path, urlsplit(url).hostname)

    result.update(
        {
            "navigation_succeeded": nav_error is None,
            "navigation_error": nav_error,
            "elapsed_ms": elapsed_ms,
            "http_status": main_status,
            "final_url": final_url,
            "page_title": title,
            "has_signin_form_fields": has_signin_fields,
            "origin_waf_or_challenge_detected": challenge_detected,
            "visible_text_preview": text_preview,
            "document_responses": document_responses[:15],
            "failed_requests": failed_requests[:25],
            "console_errors": console_errors[:25],
            "netlog_summary": netlog_summary,
            "artifacts": {
                "screenshot": str(screenshot_path) if screenshot_path.exists() else None,
                "html": str(html_path) if html_path.exists() else None,
                "netlog": str(netlog_path) if netlog_path.exists() else None,
            },
        }
    )
    return result


def classify_verdict(
    target_url: str,
    baseline_curl: dict[str, Any] | None,
    target_curl: dict[str, Any],
    baseline_pw: dict[str, Any] | None,
    target_pw: dict[str, Any],
) -> dict[str, Any]:
    target_host = urlsplit(target_url).hostname or target_url
    baseline_ok = bool(baseline_pw and baseline_pw.get("navigation_succeeded"))
    nav_err = target_pw.get("navigation_error") or ""
    failed_reqs = target_pw.get("failed_requests") or []
    tunnel_failed_reqs = [
        r for r in failed_reqs if "ERR_TUNNEL_CONNECTION_FAILED" in (r.get("error_text") or "")
    ]
    connect_code = target_curl.get("last_connect_status_code")

    # Case 1: Main navigation failed with ERR_TUNNEL_CONNECTION_FAILED
    if "ERR_TUNNEL_CONNECTION_FAILED" in nav_err:
        if target_curl.get("return_code") == 0 and connect_code in (200, None):
            return {
                "code": "PLAYWRIGHT_PROXY_CONFIG_MISMATCH",
                "summary": (
                    f"curl reached {target_host} cleanly, but Chromium failed with ERR_TUNNEL_CONNECTION_FAILED."
                ),
                "recommended_actions": [
                    "Check Playwright MCP flags: inline credentials in `--proxy-server=http://user:pass@host:port` fail in Chromium; move `server`, `username`, `password`, and `bypass` to a `--config` JSON file.",
                    "Ensure `NO_PROXY` / `--proxy-bypass` rules in Playwright match your shell environment.",
                    "Inspect `netlog_summary.tunnel_header_events` in report.json for Chromium's exact CONNECT response.",
                ],
            }
        if connect_code == 403:
            return {
                "code": "SANDBOX_OR_CORPORATE_PROXY_CONNECT_403",
                "summary": (
                    f"The egress/forward proxy explicitly returned HTTP 403 Forbidden on `CONNECT {target_host}:443`"
                    + (" while allowing the baseline host." if baseline_ok else ".")
                ),
                "recommended_actions": [
                    f"In LangSmith Fleet / Sandbox Auth Proxy or corporate egress settings, add `{target_host}` (or wildcard `*.{'.'.join(target_host.split('.')[-2:])}`) to the outbound domain allowlist.",
                    "Check whether your sandbox access profile restricts authentication subdomains (`secure.*`, `login.*`).",
                    "If running on a self-hosted corporate network where this host is internal/DMZ, add it to the proxy bypass (`NO_PROXY`) configuration.",
                ],
            }
        if connect_code == 407:
            return {
                "code": "PROXY_AUTHENTICATION_REQUIRED_407",
                "summary": f"The proxy returned HTTP 407 Proxy Authentication Required for `CONNECT {target_host}:443`.",
                "recommended_actions": [
                    "Configure proxy credentials in your sandbox forward-proxy configuration or Playwright `proxy` launch options (`username` and `password` fields).",
                ],
            }
        if connect_code in (502, 503, 504):
            return {
                "code": "PROXY_UPSTREAM_UNREACHABLE_OR_EDGE_DROP",
                "summary": (
                    f"The proxy accepted the CONNECT request attempt for `{target_host}:443` but returned HTTP {connect_code} "
                    "(upstream DNS failure at the proxy, or the destination auth edge reset/dropped the sandbox egress IP)."
                ),
                "recommended_actions": [
                    f"Verify whether `{target_host}` uses split-horizon DNS requiring direct/VPN routing rather than the external forward proxy.",
                    f"Verify whether `{target_host}` blocks datacenter/cloud sandbox egress IPs at the TCP/TLS edge while public `www` CDN edges allow them.",
                ],
            }
        return {
            "code": "MAIN_NAVIGATION_TUNNEL_FAILED",
            "summary": (
                f"Chromium failed to establish a CONNECT proxy tunnel to `{target_host}:443` "
                f"(curl return_code={target_curl.get('return_code')}, connect_status={connect_code})."
            ),
            "recommended_actions": [
                "Inspect `target_curl.trace_tail` and `target_playwright.netlog_summary` in report.json to see whether the proxy closed the TCP socket or rejected the host.",
                f"Confirm `{target_host}:443` is permitted by your LangSmith Fleet Computer Use network egress policy.",
            ],
        }

    # Case 2: TLS / Certificate interception error
    if any(tok in nav_err for tok in ("ERR_CERT_", "SSL_", "SEC_ERROR_")):
        return {
            "code": "TLS_CERTIFICATE_TRUST_FAILURE",
            "summary": f"Proxy tunnel succeeded, but Chromium rejected the TLS certificate for `{target_host}` ({nav_err.splitlines()[0]}).",
            "recommended_actions": [
                "Import the sandbox/corporate proxy root CA into `/usr/local/share/ca-certificates/` and Chromium's NSS DB (`$HOME/.pki/nssdb`) via `init_playwright.sh`.",
                "For diagnostic verification only, test with `--ignore-https-errors`.",
            ],
        }

    # Case 3: Other main navigation failure
    if not target_pw.get("navigation_succeeded"):
        return {
            "code": "NAVIGATION_FAILED",
            "summary": f"Playwright navigation to `{target_url}` failed: {nav_err.splitlines()[0] if nav_err else 'unknown error'}.",
            "recommended_actions": [
                "Review `target_curl` and `target_playwright.failed_requests` in report.json for the exact network error.",
            ],
        }

    # Case 4: Main page loaded, but origin returned WAF / anti-bot challenge / 403
    if target_pw.get("origin_waf_or_challenge_detected") or target_pw.get("http_status") in (403, 429):
        return {
            "code": "TUNNEL_OK_ORIGIN_WAF_OR_CHALLENGE",
            "summary": (
                f"The proxy CONNECT tunnel to `{target_host}` SUCCEEDED, and the origin responded with HTTP {target_pw.get('http_status')} "
                "(WAF / bot-protection / challenge page). Stopped cleanly without interacting with any challenge."
            ),
            "recommended_actions": [
                "Note that `ERR_TUNNEL_CONNECTION_FAILED` did NOT block the main document here—network/proxy connectivity to the host is working.",
                "If testing an enterprise login flow from a cloud sandbox, coordinate with the site/security team to allowlist the sandbox egress IP or use a sanctioned test/staging environment.",
            ],
        }

    # Case 5: Main page loaded cleanly, but secondary subresources hit ERR_TUNNEL_CONNECTION_FAILED
    if tunnel_failed_reqs:
        blocked_hosts = sorted({urlsplit(r["url"]).hostname or r["url"] for r in tunnel_failed_reqs})
        return {
            "code": "MAIN_PAGE_OK_SUBRESOURCE_TUNNEL_BLOCKED",
            "summary": (
                f"Main page `{target_url}` loaded (HTTP {target_pw.get('http_status')}), "
                f"but {len(tunnel_failed_reqs)} embedded subresource request(s) failed with `ERR_TUNNEL_CONNECTION_FAILED` "
                f"across host(s): {', '.join(blocked_hosts[:8])}."
            ),
            "recommended_actions": [
                "Check `target_screenshot.png`—if the sign-in form rendered, the blocked subresources may be non-essential analytics/telemetry beacons.",
                "If sign-in scripts/iframes failed to render, add the required secondary host(s) listed above to the sandbox egress allowlist.",
            ],
        }

    # Case 6: Full success
    return {
        "code": "REACHABLE_OK",
        "summary": (
            f"Successfully loaded `{target_url}` in Playwright inside the sandbox "
            f"(HTTP {target_pw.get('http_status')}, title={target_pw.get('page_title')!r})."
        ),
        "recommended_actions": [
            "If Playwright MCP previously failed on this URL while this probe succeeded, compare Playwright MCP's `--proxy-server` / `--proxy-bypass` / NSS CA setup against `environment` and `playwright_proxy_configured` in report.json."
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run Playwright and troubleshoot ERR_TUNNEL_CONNECTION_FAILED in a LangSmith Fleet sandbox."
    )
    parser.add_argument(
        "--url",
        default=DEFAULT_TARGET_URL,
        help=f"Target URL to access and diagnose (default: {DEFAULT_TARGET_URL})",
    )
    parser.add_argument(
        "--baseline-url",
        default=None,
        help="Optional baseline URL to compare proxy behavior against (auto-derived if omitted).",
    )
    parser.add_argument(
        "--no-baseline",
        action="store_true",
        help="Skip baseline URL comparison.",
    )
    parser.add_argument(
        "--out-dir",
        default="/tmp/pw_diagnostics",
        help="Directory for report.json, screenshots, HTML, and Chromium NetLog (default: /tmp/pw_diagnostics).",
    )
    parser.add_argument(
        "--timeout-ms",
        type=int,
        default=30000,
        help="Playwright navigation timeout in milliseconds (default: 30000).",
    )
    parser.add_argument(
        "--proxy-bypass",
        default=None,
        help="Optional comma-separated hosts to append to NO_PROXY for Playwright's proxy bypass list.",
    )
    parser.add_argument(
        "--ignore-https-errors",
        action="store_true",
        help="Allow Chromium to proceed past TLS certificate errors (diagnostic check for proxy MITM CAs).",
    )
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    baseline_url: str | None = None
    if not args.no_baseline:
        baseline_url = args.baseline_url or derive_default_baseline(args.url)
        if baseline_url and baseline_url.rstrip("/") == args.url.rstrip("/"):
            baseline_url = None

    urls_to_check = [u for u in (baseline_url, args.url) if u]
    env_audit = audit_environment(urls_to_check)
    proxy_cfg = build_playwright_proxy_config(extra_bypass=args.proxy_bypass)

    baseline_curl: dict[str, Any] | None = None
    baseline_pw: dict[str, Any] | None = None
    if baseline_url:
        baseline_curl = run_curl_connect_probe(baseline_url)
        baseline_pw = run_playwright_navigation(
            url=baseline_url,
            out_dir=out_dir,
            label="baseline",
            proxy_cfg=proxy_cfg,
            timeout_ms=args.timeout_ms,
            ignore_https_errors=args.ignore_https_errors,
            capture_artifacts=False,
        )

    target_curl = run_curl_connect_probe(args.url)
    target_pw = run_playwright_navigation(
        url=args.url,
        out_dir=out_dir,
        label="target",
        proxy_cfg=proxy_cfg,
        timeout_ms=args.timeout_ms,
        ignore_https_errors=args.ignore_https_errors,
        capture_artifacts=True,
    )

    verdict = classify_verdict(
        target_url=args.url,
        baseline_curl=baseline_curl,
        target_curl=target_curl,
        baseline_pw=baseline_pw,
        target_pw=target_pw,
    )

    report = {
        "target_url": args.url,
        "baseline_url": baseline_url,
        "verdict": verdict,
        "environment": env_audit,
        "baseline_curl": baseline_curl,
        "baseline_playwright": baseline_pw,
        "target_curl": target_curl,
        "target_playwright": target_pw,
    }

    report_path = out_dir / "report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Print concise structured summary to stdout for the Fleet agent
    summary_output = {
        "report_path": str(report_path),
        "target_url": args.url,
        "baseline_url": baseline_url,
        "verdict": verdict,
        "baseline_result": (
            {
                "curl_connect_status": baseline_curl.get("last_connect_status_code") if baseline_curl else None,
                "playwright_ok": baseline_pw.get("navigation_succeeded") if baseline_pw else None,
                "playwright_http_status": baseline_pw.get("http_status") if baseline_pw else None,
            }
            if baseline_url
            else None
        ),
        "target_result": {
            "curl_return_code": target_curl.get("return_code"),
            "curl_connect_status": target_curl.get("last_connect_status_code"),
            "curl_origin_status": target_curl.get("last_origin_status_code"),
            "playwright_ok": target_pw.get("navigation_succeeded"),
            "playwright_http_status": target_pw.get("http_status"),
            "final_url": target_pw.get("final_url"),
            "page_title": target_pw.get("page_title"),
            "has_signin_form_fields": target_pw.get("has_signin_form_fields"),
            "navigation_error": target_pw.get("navigation_error"),
            "failed_requests_count": len(target_pw.get("failed_requests") or []),
            "tunnel_failed_requests": [
                r
                for r in (target_pw.get("failed_requests") or [])
                if "ERR_TUNNEL_CONNECTION_FAILED" in (r.get("error_text") or "")
            ],
            "artifacts": target_pw.get("artifacts"),
        },
    }
    print(json.dumps(summary_output, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
