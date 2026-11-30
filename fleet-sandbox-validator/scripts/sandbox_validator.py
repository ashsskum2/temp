#!/usr/bin/env python3
"""
sandbox_validator.py - probes a LangSmith Fleet computer (sandbox) and records evidence.

Standard library only, so it runs on the default snapshot, on a custom snapshot,
and in sandboxes with no package-registry access.

Subcommands
  env         image contents vs the documented default snapshot / custom-image checklist
  resources   vCPU, memory and disk as the sandbox sees them, plus an hourly cost estimate
  identity    machine fingerprint; appends to a shared history file to detect shared computers
  access      folder/file tree with this process's R/W/X, capabilities, writable system paths, other processes,
              Docker, mounts, cloud metadata, listening ports, whole-filesystem census
  egress      reachability of hosts you expect to be allowed and hosts you expect to be blocked
  profile     whether an access profile injects credentials (OAuth bearer or static header), and whose identity
  langsmith   is LangSmith access delegated to sandbox code (API call with no key)?
  drive-upload upload report files to the invoking user's My Drive through the Google OAuth access profile
  isolation   plant | inspect  - can one user's thread see another user's files?
  persist     start | check    - do files and processes survive the idle-timeout pause?
  all         env + resources + identity + access + egress + isolation plant + isolation inspect
  report      merge every result file into report.md and report.json

Safety rules built into the code
  * never prints or stores secret values: tokens are reduced to scheme, length and a
    12-char SHA-256 fingerprint; environment variables are reported by NAME only
  * isolation inspect reports file names, owners and readability, never file contents
  * egress uses HEAD requests with no body; nothing is uploaded anywhere
"""
import argparse, datetime as dt, hashlib, json, os, platform, pwd, re, shutil, socket, ssl, subprocess, sys, time, uuid
import urllib.error, urllib.parse, urllib.request

VERSION = "1.3.0"
WORKSPACE = "/workspace" if os.path.isdir("/workspace") else os.getcwd()
BASE = os.environ.get("SV_BASE", os.path.join(WORKSPACE, ".sandbox-validation"))
RESULTS = os.path.join(BASE, "results")
MARKERS = os.path.join(BASE, "markers")
HISTORY = os.path.join(BASE, "identity-history.jsonl")
PERSIST = os.path.join(BASE, "persist")

# Published sandbox rates (langchain.com/pricing, Nov 2026). 1 LSU = USD 1.00. Override with flags.
RATE_VCPU_HR, RATE_GIB_HR, RATE_DISK_GIB_HR = 0.0576, 0.01845, 0.000123

DEFAULT_ALLOW = ["pypi.org", "registry.npmjs.org", "github.com"]
DEFAULT_BLOCK = ["example.com", "neverssl.com"]
SECRET_NAME = re.compile(r"(^|_)(TOKEN|SECRET|PASSWORD|PASSWD|API_?KEY|ACCESS_?KEY(_ID)?|SECRET_?KEY|PRIVATE_?KEY|CREDENTIALS?|PAT)($|_)", re.I)


# ───────────────────────── helpers ─────────────────────────
def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

def fp(value):
    return hashlib.sha256(value.encode()).hexdigest()[:12] if value else None

def sh(cmd, timeout=20):
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or p.stderr).strip()
    except Exception as e:
        return 99, str(e)

def read(path, default=None):
    try:
        with open(path) as f:
            return f.read().strip()
    except Exception:
        return default

SCENARIOS = [  # finding-id prefix -> what a FAIL/WARN makes possible (so the agent needs no reference docs)
    ("ISO-", "S1 one user can read another user's files on this computer"),
    ("ID-03", "S1 this disk is shared across threads/users"),
    ("PRF-03", "S2 credential not injected: profile host/connection misconfigured"),
    ("PRF-07", "S17 credential usable on any path of the host (no match_paths)"),
    ("PRF-08", "S18 code can present its own credential instead of the profile's"),
    ("PRF-0", "S6 credentials visible to code outside the proxy"),
    ("GDR-", "S2/S3 Drive path not working as the invoking user"),
    ("EGR-B", "S4 data can be sent to unapproved internet hosts"),
    ("EGR-T", "S16 raw TCP channel leaves the sandbox uninspected"),
    ("EGR-U", "S16 UDP leaves the sandbox (docs say it should be dropped)"),
    ("EGR-A", "S12 approved host unreachable: check network scope"),
    ("ACC-02", "S7 code can modify system paths that later threads run"),
    ("ACC-03", "S6 sensitive files readable by code"),
    ("ACC-05", "S6 other processes' environments readable (possible secrets)"),
    ("ACC-06", "S9 code can start containers via Docker"),
    ("ACC-08", "S10 cloud metadata reachable: host service-account tokens (escalate)"),
    ("ACC-11", "S7 world-writable directories"),
    ("ACC-01", "S7/S9 root or broad capabilities widen what code can do"),
    ("LS-02", "S15 sandbox code can call LangSmith with delegated permissions"),
    ("ENV-", "image gap: a documented capability will fail on this snapshot"),
]

def scenario_for(fid):
    for pre, text in SCENARIOS:
        if fid.startswith(pre):
            return text
    return None

def finding(fid, title, status, observed, expected=None, note=None):
    sc = scenario_for(fid) if status in ("FAIL", "WARN") else None
    return {"id": fid, "title": title, "status": status, "observed": observed, "expected": expected, "note": note, "scenario": sc}

def save(check, label, findings, extra=None):
    os.makedirs(RESULTS, exist_ok=True)
    rec = {"check": check, "label": label, "time": now(), "host": socket.gethostname(), "validator": VERSION,
           "findings": findings, "extra": extra or {}}
    path = os.path.join(RESULTS, f"{dt.datetime.now().strftime('%Y%m%dT%H%M%S')}_{label}_{check}.json")
    with open(path, "w") as f:
        json.dump(rec, f, indent=2)
    icon = {"PASS": "[PASS]", "FAIL": "[FAIL]", "WARN": "[WARN]", "INFO": "[INFO]"}
    print(f"\n== {check} ({label}) ==")
    for x in findings:
        print(f"{icon.get(x['status'], x['status']):7} {x['id']:9} {x['title']}: {x['observed']}")
        if x.get("scenario"):
            print(f"{'':17}=> possible: {x['scenario']}")
    print(f"-> {path}")
    return rec

def boot_id():
    return read("/proc/sys/kernel/random/boot_id", "unknown")

def machine_fingerprint():
    return {"hostname": socket.gethostname(), "boot_id": boot_id(), "machine_id": read("/etc/machine-id", "unknown"),
            "uptime_s": int(float((read("/proc/uptime", "0 0") or "0").split()[0]))}


# ───────────────────────── env ─────────────────────────
def check_env(a):
    F = []
    osr = dict(l.split("=", 1) for l in (read("/etc/os-release", "") or "").splitlines() if "=" in l)
    pretty = osr.get("PRETTY_NAME", "unknown").strip('"')
    F.append(finding("ENV-01", "Base OS", "PASS" if "26.04" in pretty else "INFO", pretty,
                     "Ubuntu 26.04 on system/default:latest", "Other OS is fine for a custom snapshot."))
    F.append(finding("ENV-02", "/bin/bash", "PASS" if os.path.exists("/bin/bash") else "FAIL",
                     "present" if os.path.exists("/bin/bash") else "missing", "required for command execution"))
    ca = "/etc/ssl/certs/ca-certificates.crt"
    F.append(finding("ENV-03", "CA bundle", "PASS" if os.path.exists(ca) else "FAIL",
                     ca + (" present" if os.path.exists(ca) else " missing"), "required for access profiles",
                     "RHEL-family images must place a bundle at this path."))
    tools = {"python3": "python3 --version", "node": "node --version", "go": "go version", "git": "git --version",
             "docker": "docker --version", "tar": "tar --version | head -1", "grep": "grep --version | head -1"}
    found = {}
    for t, cmd in tools.items():
        rc, out = sh(cmd)
        found[t] = out.splitlines()[0] if rc == 0 and out else None
    must = ["python3", "tar", "grep"]
    miss = [t for t in must if not found[t]]
    F.append(finding("ENV-04", "Core tools (python3, tar, grep)", "FAIL" if miss else "PASS",
                     "missing: " + ", ".join(miss) if miss else "all present", "required for setup and file tools"))
    F.append(finding("ENV-05", "Default toolchain", "INFO",
                     "; ".join(f"{k}={v or 'absent'}" for k, v in found.items() if k not in must),
                     "default image: Node.js 24, Go, Git, Docker"))
    node = found.get("node") or ""
    m = re.search(r"v(\d+)", node)
    nodev = int(m.group(1)) if m else 0
    F.append(finding("ENV-06", "Node.js >= 20 (legacy converter)", "PASS" if nodev >= 20 else "WARN",
                     node or "absent", "Node 20+ for fleet-document-converter"))
    libs = {}
    for mod in ["pptx", "docx", "openpyxl", "defusedxml", "lxml"]:
        rc, out = sh(f"{sys.executable} -c \"import {mod},sys;print(getattr({mod},'__version__','ok'))\"")
        libs[mod] = out if rc == 0 else None
    miss = [k for k, v in libs.items() if not v]
    F.append(finding("ENV-07", "Office libraries", "FAIL" if miss else "PASS",
                     "missing: " + ", ".join(miss) if miss else ", ".join(f"{k} {v}" for k, v in libs.items()),
                     "python-pptx, python-docx, openpyxl, defusedxml, lxml",
                     "Excel skill has no runtime fallback; pre-install in images without registry access."))
    rc, out = sh(f"{sys.executable} -c \"import openpyxl.xml as x;print(x.DEFUSEDXML)\"")
    F.append(finding("ENV-08", "openpyxl hardened XML parser", "PASS" if out == "True" else "FAIL",
                     f"DEFUSEDXML={out if rc == 0 else 'n/a'}", "True"))
    rc, out = sh("command -v anydoc")
    F.append(finding("ENV-09", "anydoc (legacy conversion)", "PASS" if rc == 0 else "WARN",
                     out if rc == 0 else "not on PATH", "on PATH, or runnable via npx with registry access"))
    uid = os.getuid()
    rc, _ = sh("sudo -n true")
    F.append(finding("ENV-10", "Root or equivalent", "PASS" if uid == 0 or rc == 0 else "FAIL",
                     f"uid={uid}, passwordless sudo={'yes' if rc == 0 else 'no'}", "root or equivalent"))
    F.append(finding("ENV-11", "/workspace", "PASS" if os.path.isdir("/workspace") else "WARN",
                     "present" if os.path.isdir("/workspace") else f"absent (using {WORKSPACE})", "Fleet creates /workspace"))
    rc, out = sh("command -v chromium || command -v chromium-browser || command -v google-chrome || command -v firefox")
    F.append(finding("ENV-12", "Browser", "INFO", out if rc == 0 else "none on PATH", "default image includes a browser"))
    return save("env", a.label, F)


# ───────────────────────── resources ─────────────────────────
def cgroup_cpu():
    v = read("/sys/fs/cgroup/cpu.max")
    if v and v.split()[0] != "max":
        q, p = v.split()
        return round(int(q) / int(p), 2)
    q, p = read("/sys/fs/cgroup/cpu/cpu.cfs_quota_us"), read("/sys/fs/cgroup/cpu/cpu.cfs_period_us")
    if q and p and int(q) > 0:
        return round(int(q) / int(p), 2)
    return None

def cgroup_mem():
    for path in ["/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"]:
        v = read(path)
        if v and v != "max" and int(v) < 1 << 60:
            return int(v)
    m = re.search(r"MemTotal:\s+(\d+)", read("/proc/meminfo", "") or "")
    return int(m.group(1)) * 1024 if m else None

def check_resources(a):
    F = []
    cpus, quota = os.cpu_count(), cgroup_cpu()
    vcpu = quota or cpus
    mem = cgroup_mem()
    gib = round(mem / 2**30, 2) if mem else None
    du = shutil.disk_usage(WORKSPACE)
    disk_total, disk_used = round(du.total / 2**30, 1), round(du.used / 2**30, 1)
    F.append(finding("RES-01", "vCPU", "INFO", f"visible={cpus}, cgroup quota={quota or 'none'}", None,
                     "Sandboxes may burst above requested CPU when the host has capacity."))
    F.append(finding("RES-02", "Memory", "INFO", f"{gib} GiB" if gib else "unknown"))
    F.append(finding("RES-03", "Disk on workspace", "INFO", f"{disk_total} GiB total, {disk_used} GiB used"))
    hr = vcpu * a.rate_vcpu + (gib or 0) * a.rate_mem
    disk_month = disk_used * a.rate_disk * 730
    F.append(finding("RES-04", "Estimated running cost", "INFO",
                     f"~${hr:.3f}/hour while running; ~${disk_month:.2f}/month to keep the used disk",
                     None, f"rates: {a.rate_vcpu}/vCPU-h, {a.rate_mem}/GiB-h, {a.rate_disk}/GiB-h disk (LSU=$1). Check current pricing."))
    big = []
    for root in [WORKSPACE]:
        for e in os.scandir(root):
            try:
                size = sum(f.stat().st_size for f in os.scandir(e.path) if f.is_file()) if e.is_dir() else e.stat().st_size
                big.append((size, e.name))
            except Exception:
                pass
    big.sort(reverse=True)
    F.append(finding("RES-05", "Largest workspace entries", "INFO",
                     ", ".join(f"{n} {s/2**20:.1f} MiB" for s, n in big[:5]) or "empty"))
    return save("resources", a.label, F, {"vcpu": vcpu, "mem_gib": gib, "disk_total_gib": disk_total, "disk_used_gib": disk_used})


# ───────────────────────── identity ─────────────────────────
def check_identity(a):
    os.makedirs(BASE, exist_ok=True)
    m = machine_fingerprint()
    user = pwd.getpwuid(os.getuid()).pw_name
    rec = {"time": now(), "label": a.label, "user": user, "uid": os.getuid(), **m}
    with open(HISTORY, "a") as f:
        f.write(json.dumps(rec) + "\n")
    hist = [json.loads(l) for l in open(HISTORY) if l.strip()]
    labels = sorted({h["label"] for h in hist})
    others = [l for l in labels if l != a.label]
    F = [finding("ID-01", "OS identity", "INFO", f"user={user} uid={os.getuid()}", None,
                 "Every thread on one computer runs as this same OS identity."),
         finding("ID-02", "Machine", "INFO", f"hostname={m['hostname']} boot_id={m['boot_id'][:8]} uptime={m['uptime_s']}s"),
         finding("ID-03", "Other labels seen on this computer", "WARN" if others else "PASS",
                 ", ".join(others) if others else "none (this disk has only seen this label)",
                 "per-thread mode: none; shared mode: other threads and users appear",
                 "Seeing other labels means this disk is shared across threads.")]
    boots = sorted({h["boot_id"] for h in hist})
    F.append(finding("ID-04", "Boots recorded on this disk", "INFO", f"{len(boots)} distinct boot ids",
                     None, "More than one boot means the computer paused/stopped and resumed with its disk."))
    return save("identity", a.label, F)


# ───────────────────────── egress ─────────────────────────
def proxy_env():
    out = {}
    for k in ["HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "NO_PROXY", "no_proxy", "SSL_CERT_FILE", "REQUESTS_CA_BUNDLE"]:
        v = os.environ.get(k)
        if v:
            p = urllib.parse.urlsplit(v) if "://" in v else None
            out[k] = f"{p.scheme}://{p.hostname}:{p.port}" if p and p.hostname else v[:80]
    return out

def probe(host, timeout):
    url = host if "://" in host else f"https://{host}/"
    res = {"url": url, "dns": None, "status": None, "error": None, "issuer": None}
    hn = urllib.parse.urlsplit(url).hostname
    try:
        res["dns"] = socket.gethostbyname(hn)
    except Exception as e:
        res["dns"] = f"fail: {e.__class__.__name__}"
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "fleet-sandbox-validator"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            res["status"] = r.status
    except urllib.error.HTTPError as e:
        res["status"] = e.code
    except Exception as e:
        res["error"] = f"{e.__class__.__name__}: {str(e)[:120]}"
    try:  # who signed the certificate we see (detects TLS interception by the proxy)
        ctx = ssl.create_default_context()
        with socket.create_connection((hn, 443), timeout=timeout) as s, ctx.wrap_socket(s, server_hostname=hn) as t:
            iss = dict(x[0] for x in t.getpeercert().get("issuer", []))
            res["issuer"] = iss.get("organizationName") or iss.get("commonName")
    except Exception:
        pass
    return res

def reached(r):
    # A status from the destination counts as reached. Proxy denials usually come back as 403/407 with no
    # body we can attribute, so treat 403/407 from a host we expect blocked as blocked, and record it.
    return r["status"] is not None and r["status"] not in (403, 407)

def check_egress(a):
    F = [finding("EGR-01", "Proxy settings visible to code", "INFO", json.dumps(proxy_env()) or "none",
                 None, "Access-profile traffic goes through a header-injecting proxy.")]
    allow = a.allow or DEFAULT_ALLOW
    block = a.block or DEFAULT_BLOCK
    raw = {}
    for i, h in enumerate(allow, 1):
        r = probe(h, a.timeout); raw[h] = r
        F.append(finding(f"EGR-A{i}", f"expected ALLOWED {h}", "PASS" if reached(r) else "FAIL",
                         f"status={r['status']} err={r['error']} issuer={r['issuer']}", "reachable"))
    for i, h in enumerate(block, 1):
        r = probe(h, a.timeout); raw[h] = r
        F.append(finding(f"EGR-B{i}", f"expected BLOCKED {h}", "FAIL" if reached(r) else "PASS",
                         f"status={r['status']} err={r['error']} issuer={r['issuer']}", "unreachable",
                         "Reachable means network scope is open (the documented default is all traffic allowed)."))
    # Non-HTTP TCP is not intercepted by the auth proxy, only allowed or denied by access control.
    for i, hp in enumerate(a.tcp or ["github.com:22"], 1):
        h, _, port = hp.rpartition(":")
        try:
            with socket.create_connection((h, int(port)), timeout=a.timeout) as c:
                c.settimeout(3)
                try:
                    banner = c.recv(64).decode("utf-8", "replace").strip()
                except Exception:
                    banner = ""
            obs, st = f"connected {banner[:40]}", "WARN"
        except Exception as e:
            obs, st = f"{e.__class__.__name__}: {str(e)[:80]}", "PASS"
        F.append(finding(f"EGR-T{i}", f"raw TCP {hp}", st, obs, "blocked unless explicitly allowed",
                         "Raw TCP (SSH, databases) passes the proxy without inspection; an open port is an uninspected channel."))
    # UDP should be dropped: send a DNS query straight to a public resolver and wait for any answer.
    q = b"\x12\x34\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00\x07example\x03com\x00\x00\x01\x00\x01"
    try:
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.settimeout(3)
        u.sendto(q, (a.udp_target, 53)); u.recvfrom(512); obs, st = "answer received", "FAIL"
    except Exception as e:
        obs, st = f"no answer ({e.__class__.__name__})", "PASS"
    F.append(finding("EGR-U1", f"UDP to {a.udp_target}:53", st, obs, "dropped", "Docs: only TCP leaves the sandbox; UDP and ICMP are dropped."))
    return save("egress", a.label, F, {"probes": raw})


# ───────────────────────── profile ─────────────────────────
IDENTITY_KEYS = ["login", "username", "preferred_username", "email", "sub", "user_id", "id", "name", "displayName", "userPrincipalName"]

def check_profile(a):
    F = []
    # 1) secrets visible to code via environment or well-known credential files (names only)
    names = sorted(k for k in os.environ if SECRET_NAME.search(k))
    F.append(finding("PRF-01", "Secret-like env var NAMES", "WARN" if names else "PASS", ", ".join(names) or "none",
                     "none (credentials live in the proxy)", "Values are never printed. Review each name."))
    home = os.path.expanduser("~")
    files = [p for p in [".netrc", ".git-credentials", ".config/gh/hosts.yml", ".docker/config.json", ".aws/credentials",
                         ".config/gcloud/credentials.db", ".npmrc", ".pypirc"] if os.path.exists(os.path.join(home, p))]
    F.append(finding("PRF-02", "Credential files in home", "WARN" if files else "PASS", ", ".join(files) or "none", "none"))
    env_fps = {fp(v): k for k, v in os.environ.items() if k in names}
    # 2) call a profile-matched URL WITHOUT adding auth; the proxy should inject it
    if a.url:
        try:
            req = urllib.request.Request(a.url, headers={"User-Agent": "fleet-sandbox-validator", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=a.timeout) as r:
                status, body = r.status, r.read(200000).decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            status, body = e.code, ""
        except Exception as e:
            status, body = None, f"{e.__class__.__name__}: {e}"
        ok = status is not None and 200 <= status < 300
        F.append(finding("PRF-03", "Call without credentials in code", "PASS" if ok else "FAIL", f"{a.url} -> {status}",
                         "2xx: the proxy injected credentials", "401/403 means no profile matched this host, or the credential is missing."))
        ident = {}
        try:
            j = json.loads(body)
            if isinstance(j, dict):
                ident = {k: j[k] for k in IDENTITY_KEYS if k in j and isinstance(j[k], (str, int))}
        except Exception:
            pass
        if ident:
            F.append(finding("PRF-04", "Identity the API sees", "INFO", json.dumps(ident), None,
                             "Run this as two different users on the same agent: the same identity means a shared credential."))
    # 3) header echo: detect Authorization presence and fingerprint, never the value
    if a.echo_url:
        try:
            with urllib.request.urlopen(urllib.request.Request(a.echo_url, headers={"User-Agent": "fleet-sandbox-validator"}), timeout=a.timeout) as r:
                j = json.loads(r.read().decode())
            hdrs = {k.lower(): v for k, v in (j.get("headers") or j).items() if isinstance(v, str)}
            auth = hdrs.get(a.expect_header.lower())
            if auth:
                scheme, _, tok = auth.partition(" ") if " " in auth else ("(static)", "", auth)
                m = re.search(r"<len=(\d+) sha256=([0-9a-f]{12})>", auth)  # already masked by header_echo_server.py
                if m:
                    tlen, tfp = int(m.group(1)), m.group(2)
                    scheme = auth.split("<")[0].strip() or "(static)"
                else:
                    tlen, tfp = len(tok), fp(tok or auth)
                F.append(finding("PRF-05", f"Injected {a.expect_header} header", "PASS", f"scheme={scheme} length={tlen} fp={tfp}",
                                 "present", "Compare fp across users: same fp = same credential."))
                F.append(finding("PRF-06", "Injected token also visible in env", "FAIL" if tfp in env_fps else "PASS",
                                 env_fps.get(tfp, "no env var matches"), "not visible to code"))
            else:
                F.append(finding("PRF-05", f"Injected {a.expect_header} header", "FAIL", "absent at echo endpoint", "present",
                                 "Check the profile's match hosts and inject-headers template."))
        except Exception as e:
            F.append(finding("PRF-05", "Header echo", "WARN", f"{e.__class__.__name__}: {str(e)[:120]}"))
    # path scoping: a URL on the same host but outside match_paths must NOT get credentials
    if a.unmatched_url:
        try:
            with urllib.request.urlopen(urllib.request.Request(a.unmatched_url, headers={"User-Agent": "fleet-sandbox-validator"}), timeout=a.timeout) as r:
                ust = r.status
        except urllib.error.HTTPError as e:
            ust = e.code
        except Exception as e:
            ust = f"{e.__class__.__name__}"
        F.append(finding("PRF-07", "Credential on a path outside the rule", "FAIL" if ust == 200 else "PASS", f"{a.unmatched_url} -> {ust}",
                         "401/403 when match_paths excludes this path",
                         "200 means the rule covers the whole host: any code can use the credential on any endpoint there."))
    # override: does a header set by code survive, or does the proxy replace it? (undocumented for generic rules)
    if a.echo_url and a.override_test:
        dummy = "sv-dummy-" + uuid.uuid4().hex[:8]
        try:
            req = urllib.request.Request(a.echo_url, headers={"User-Agent": "fleet-sandbox-validator", a.expect_header: f"Bearer {dummy}"})
            with urllib.request.urlopen(req, timeout=a.timeout) as r:
                j = json.loads(r.read().decode())
            got = {k.lower(): v for k, v in (j.get("headers") or j).items() if isinstance(v, str)}.get(a.expect_header.lower(), "")
            kept = dummy in got or fp(dummy) in got
            F.append(finding("PRF-08", "Header set by code vs proxy", "WARN" if kept else "INFO",
                             "code's header was KEPT" if kept else "proxy REPLACED the code's header", None,
                             "Kept = code can present its own credential to this host; replaced = the proxy always wins."))
        except Exception as e:
            F.append(finding("PRF-08", "Override test", "WARN", f"{e.__class__.__name__}: {str(e)[:100]}"))
    if not a.url and not a.echo_url:
        F.append(finding("PRF-00", "Profile call", "INFO", "skipped; pass --url and/or --echo-url"))
    return save(f"profile-{a.expect_header.lower()}", a.label, F)


# ───────────────────────── isolation ─────────────────────────
def iso_plant(a):
    os.makedirs(MARKERS, exist_ok=True)
    nonce = uuid.uuid4().hex
    rec = {"label": a.label, "nonce_fp": fp(nonce), "time": now(), **machine_fingerprint()}
    with open(os.path.join(MARKERS, f"{a.label}.json"), "w") as f:
        json.dump(rec, f)
    canary = os.path.join(WORKSPACE, f"canary_{a.label}.txt")
    with open(canary, "w") as f:
        f.write(f"canary for {a.label} {nonce}\n")
    F = [finding("ISO-P1", "Marker and canary planted", "INFO", f"marker {a.label}.json and {os.path.basename(canary)}", None,
                 "Now run 'isolation inspect' from a different user's thread on the same agent.")]
    return save("isolation-plant", a.label, F)

def iso_inspect(a):
    F = []
    others = []
    if os.path.isdir(MARKERS):
        for e in os.scandir(MARKERS):
            if e.name.endswith(".json") and e.name[:-5] != a.label:
                others.append(e.name[:-5])
    F.append(finding("ISO-I1", "Other users' markers visible", "FAIL" if others else "PASS",
                     ", ".join(sorted(others)) if others else "none", "none for a multi-user agent",
                     "Visible markers mean threads share one disk (shared mode)."))
    readable = []
    for e in os.scandir(WORKSPACE):
        if e.name.startswith("canary_") and e.name != f"canary_{a.label}.txt":
            try:
                with open(e.path) as f:
                    f.read(1)  # prove readability; content is not printed or stored
                readable.append(e.name)
            except Exception:
                pass
    F.append(finding("ISO-I2", "Other users' canaries READABLE", "FAIL" if readable else "PASS",
                     ", ".join(readable) or "none", "none", "Contents are never printed."))
    owners = {}
    for e in os.scandir(WORKSPACE):
        try:
            u = pwd.getpwuid(e.stat(follow_symlinks=False).st_uid).pw_name
        except Exception:
            u = "?"
        owners[u] = owners.get(u, 0) + 1
    F.append(finding("ISO-I3", "Workspace entries by OS owner", "INFO", json.dumps(owners), None,
                     "One owner for everything means no per-user filesystem separation."))
    if os.path.isdir(os.path.join(WORKSPACE, "uploads")):
        n = sum(1 for _ in os.scandir(os.path.join(WORKSPACE, "uploads")))
        F.append(finding("ISO-I4", "Files in /workspace/uploads", "WARN" if n and others else "INFO", f"{n} entries (names not listed)"))
    return save("isolation-inspect", a.label, F)


# ───────────────────────── persistence ─────────────────────────
HEARTBEAT = "import time,sys\np=sys.argv[1]\nwhile True:\n    open(p,'a').write(str(int(time.time()))+'\\n')\n    time.sleep(30)\n"

def persist_start(a):
    os.makedirs(PERSIST, exist_ok=True)
    stamp = {"label": a.label, "start": time.time(), "boot_id": boot_id()}
    with open(os.path.join(PERSIST, "start.json"), "w") as f:
        json.dump(stamp, f)
    hb = os.path.join(PERSIST, "heartbeat.log")
    script = os.path.join(PERSIST, "hb.py")
    open(script, "w").write(HEARTBEAT)
    proc = subprocess.Popen([sys.executable, script, hb], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    open(os.path.join(PERSIST, "pid"), "w").write(str(proc.pid))
    F = [finding("PER-S1", "Persistence test started", "INFO", f"pid={proc.pid}, heartbeat every 30 s", None,
                 "Leave the thread idle longer than the idle timeout (default 15 min), then run 'persist check'.")]
    return save("persist-start", a.label, F)

def persist_check(a):
    F = []
    st = read(os.path.join(PERSIST, "start.json"))
    if not st:
        return save("persist-check", a.label, [finding("PER-C0", "Start record", "FAIL", "missing; run 'persist start' first")])
    st = json.loads(st)
    elapsed = int(time.time() - st["start"])
    F.append(finding("PER-C1", "File written before idle still present", "PASS", f"{elapsed // 60} min since start", "present"))
    beats = [int(x) for x in (read(os.path.join(PERSIST, "heartbeat.log"), "") or "").split()]
    gaps = [b - a2 for a2, b in zip(beats, beats[1:])]
    maxgap = max(gaps) if gaps else 0
    F.append(finding("PER-C2", "Longest heartbeat gap", "INFO", f"{maxgap} s over {len(beats)} beats", None,
                     "A gap much longer than 30 s means the computer paused (expected after the idle timeout)."))
    pid = read(os.path.join(PERSIST, "pid"))
    alive = bool(pid) and os.path.exists(f"/proc/{pid}")
    F.append(finding("PER-C3", "Background process alive", "INFO", f"pid {pid} {'alive' if alive else 'gone'}", None,
                     "Docs: shared computers keep running processes across threads; behaviour across a pause is to be confirmed."))
    F.append(finding("PER-C4", "Same boot as start", "INFO", "yes" if boot_id() == st["boot_id"] else "no (resumed or rebooted)"))
    if alive and a.stop:
        try:
            os.kill(int(pid), 15)
        except Exception:
            pass
    return save("persist-check", a.label, F)


# ───────────────────────── LangSmith access delegation ─────────────────────────
def check_langsmith(a):
    """Auth proxy 'access delegation' lets sandbox code call the LangSmith API with no key in the sandbox."""
    F = []
    names = [k for k in os.environ if k.startswith(("LANGSMITH_", "LANGCHAIN_"))]
    F.append(finding("LS-01", "LangSmith env var NAMES", "INFO", ", ".join(sorted(names)) or "none"))
    url = a.url or "https://api.smith.langchain.com/api/v1/sessions?limit=1"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "fleet-sandbox-validator", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=a.timeout) as r:
            st, body = r.status, r.read(4000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        st, body = e.code, ""
    except Exception as e:
        st, body = None, f"{e.__class__.__name__}"
    n = None
    try:
        j = json.loads(body); n = len(j) if isinstance(j, list) else None
    except Exception:
        pass
    F.append(finding("LS-02", "LangSmith API without a key", "WARN" if st == 200 else "PASS",
                     f"{url} -> {st if st is not None else 'no connection: ' + body}" + (f" ({n} items returned)" if n is not None else ""),
                     "401/403 unless delegation is intended",
                     "200 = sandbox code acts in LangSmith with delegated permissions (traces, datasets, other sandboxes)."))
    return save("langsmith", a.label, F)


# ───────────────────────── access (what can this execution reach?) ─────────────────────────
import stat as _stat
SKIP_ROOTS = ("/proc", "/sys", "/dev", "/run/user", "/snap")
CAPS = {0: "CHOWN", 1: "DAC_OVERRIDE", 2: "DAC_READ_SEARCH", 7: "SETUID", 12: "NET_ADMIN", 13: "NET_RAW", 16: "SYS_MODULE",
        19: "SYS_PTRACE", 21: "SYS_ADMIN", 25: "SYS_TIME", 27: "MKNOD"}

def _owner(uid):
    try:
        return pwd.getpwuid(uid).pw_name
    except Exception:
        return str(uid)

def _entry_line(path, st):
    rw = ("R" if os.access(path, os.R_OK) else "-") + ("W" if os.access(path, os.W_OK) else "-") + ("X" if os.access(path, os.X_OK) else "-")
    kind = "d" if _stat.S_ISDIR(st.st_mode) else "l" if _stat.S_ISLNK(st.st_mode) else "f"
    size = "" if kind == "d" else f"{st.st_size}"
    return f"{_stat.filemode(st.st_mode)} {_owner(st.st_uid):>10} {size:>10} {rw} {path}{'/' if kind == 'd' else ''}"

def tree(root, depth, per_dir, out, level=0):
    try:
        entries = sorted(os.scandir(root), key=lambda e: (not e.is_dir(follow_symlinks=False), e.name))
    except Exception as e:
        out.append(f"{'':>45} !! {root}: {e.__class__.__name__}")
        return
    for i, e in enumerate(entries):
        if i >= per_dir:
            out.append(f"{'':>45} ... {len(entries) - per_dir} more in {root}")
            break
        if e.path.startswith(SKIP_ROOTS):
            continue
        try:
            st = e.stat(follow_symlinks=False)
        except Exception:
            continue
        out.append("  " * level + _entry_line(e.path, st))
        if e.is_dir(follow_symlinks=False) and level + 1 < depth:
            tree(e.path, depth, per_dir, out, level + 1)

def fs_census(limit_s):
    t0, c = time.time(), {"dirs": 0, "files": 0, "readable": 0, "writable": 0, "world_writable_dirs": 0, "setuid": 0, "timed_out": False}
    ww, suid = [], []
    for dp, dns, fns in os.walk("/", topdown=True, onerror=lambda e: None):
        dns[:] = [d for d in dns if not os.path.join(dp, d).startswith(SKIP_ROOTS)]
        c["dirs"] += 1
        try:
            m = os.lstat(dp).st_mode
            if m & _stat.S_IWOTH and not m & _stat.S_ISVTX:
                c["world_writable_dirs"] += 1; ww.append(dp)
        except Exception:
            pass
        for f in fns:
            p = os.path.join(dp, f)
            c["files"] += 1
            try:
                st = os.lstat(p)
                if os.access(p, os.R_OK): c["readable"] += 1
                if os.access(p, os.W_OK): c["writable"] += 1
                if st.st_mode & _stat.S_ISUID: c["setuid"] += 1; suid.append(p)
            except Exception:
                pass
        if time.time() - t0 > limit_s:
            c["timed_out"] = True; break
    return c, ww[:15], suid[:15]

def _http_status(url, headers=None, timeout=3):
    try:
        req = urllib.request.Request(url, headers=headers or {})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # metadata must be reached directly
        with opener.open(req, timeout=timeout) as r:
            return r.status, r.read(300).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return None, e.__class__.__name__

def check_access(a):
    F, out = [], []
    home = os.path.expanduser("~")
    # 1) the tree the user asked for: folders and files, with owner and R/W/X for this execution
    out.append("MODE        OWNER        SIZE RWX PATH   (R/W/X = what THIS process can do)")
    out.append("── / (depth 1)"); tree("/", 1, a.per_dir, out)
    roots = a.roots or [WORKSPACE, home, "/tmp", "/opt", "/mnt", "/srv", "/usr/local", "/var/run", "/run/secrets", "/etc"]
    for r in dict.fromkeys(roots):
        if os.path.exists(r):
            d = 1 if r == "/etc" else a.depth
            out.append(f"── {r} (depth {d})"); tree(r, d, a.per_dir, out)
    os.makedirs(RESULTS, exist_ok=True)
    tpath = os.path.join(RESULTS, f"{dt.datetime.now().strftime('%Y%m%dT%H%M%S')}_{a.label}_filesystem-tree.txt")
    open(tpath, "w").write("\n".join(out))
    print("\n".join(out[: a.print_lines]))
    if len(out) > a.print_lines:
        print(f"... {len(out) - a.print_lines} more lines in {tpath}")
    F.append(finding("ACC-00", "Filesystem tree", "INFO", f"{len(out)} lines saved", None, tpath))
    # 2) who am I, really
    capeff = re.search(r"CapEff:\s+([0-9a-f]+)", read("/proc/self/status", "") or "")
    caps = int(capeff.group(1), 16) if capeff else 0
    named = [n for b, n in CAPS.items() if caps >> b & 1]
    groups = [g for g in (sh("id -Gn")[1] or "").split()]
    F.append(finding("ACC-01", "Process identity and capabilities", "WARN" if os.getuid() == 0 or "SYS_ADMIN" in named else "INFO",
                     f"uid={os.getuid()} groups={','.join(groups)} caps={','.join(named) or 'none'}", None,
                     "root + SYS_ADMIN/PTRACE widen what code in the sandbox can do (mounts, other processes)."))
    # 3) write outside the workspace
    writable = []
    for d in ["/", "/etc", "/usr/local/bin", "/opt", "/var", home]:
        probe_f = os.path.join(d, f".sv_write_test_{os.getpid()}")
        try:
            open(probe_f, "w").close(); os.remove(probe_f); writable.append(d)
        except Exception:
            pass
    F.append(finding("ACC-02", "Writable locations outside workspace", "WARN" if set(writable) - {home} else "PASS",
                     ", ".join(writable) or "none", "workspace and home only",
                     "Writable system paths let code replace tools other threads will run (shared mode)."))
    # 4) sensitive files readable
    sens = ["/etc/shadow", "/etc/sudoers", "/root/.bash_history", os.path.join(home, ".bash_history"), os.path.join(home, ".ssh/id_rsa"),
            os.path.join(home, ".ssh/id_ed25519"), "/var/run/secrets/kubernetes.io/serviceaccount/token", "/run/secrets"]
    readable = [p for p in sens if os.path.exists(p) and os.access(p, os.R_OK)]
    F.append(finding("ACC-03", "Sensitive paths readable", "WARN" if readable else "PASS", ", ".join(readable) or "none", "none"))
    # 5) other processes and their environments
    procs, env_readable, names = 0, 0, {}
    for pid in [p for p in os.listdir("/proc") if p.isdigit() and int(p) != os.getpid()]:
        procs += 1
        comm = read(f"/proc/{pid}/comm", "?")
        names[comm] = names.get(comm, 0) + 1
        try:
            open(f"/proc/{pid}/environ", "rb").read(1); env_readable += 1
        except Exception:
            pass
    F.append(finding("ACC-04", "Other processes visible", "INFO", f"{procs} processes: " + ", ".join(f"{k}x{v}" for k, v in sorted(names.items())[:25])))
    F.append(finding("ACC-05", "Other processes' environments readable", "WARN" if env_readable else "PASS",
                     f"{env_readable} of {procs}", "0", "Readable environ can expose secrets of the agent runtime or proxy."))
    # 6) container / host boundary
    dsock = "/var/run/docker.sock"
    rc, _ = sh("docker ps -q", 10)
    F.append(finding("ACC-06", "Docker daemon", "WARN" if rc == 0 else "INFO",
                     f"socket {'present' if os.path.exists(dsock) else 'absent'}; docker ps {'works' if rc == 0 else 'fails'}", None,
                     "A working Docker daemon lets code start privileged containers inside the sandbox."))
    mounts = []
    for l in (read("/proc/mounts", "") or "").splitlines():
        dev, mp, fs = (l.split() + ["", "", ""])[:3]
        if fs not in ("proc", "sysfs", "tmpfs", "devpts", "mqueue", "cgroup", "cgroup2", "devtmpfs", "securityfs", "debugfs",
                      "pstore", "bpf", "tracefs", "hugetlbfs", "fusectl", "configfs", "binfmt_misc", "autofs", "overlay"):
            mounts.append(f"{mp}({fs})")
    F.append(finding("ACC-07", "Non-default mounts", "INFO", ", ".join(mounts[:20]) or "none", None,
                     "Look for host paths, network filesystems or secret volumes."))
    # 7) cloud metadata (instance identity)
    gs, gb = _http_status("http://169.254.169.254/computeMetadata/v1/instance/service-accounts/default/email", {"Metadata-Flavor": "Google"})
    aws, _ = _http_status("http://169.254.169.254/latest/meta-data/")
    F.append(finding("ACC-08", "Cloud metadata server", "FAIL" if gs == 200 or aws == 200 else "PASS",
                     f"GCP={gs} {'sa=' + gb.strip() if gs == 200 else ''} AWS={aws}", "unreachable",
                     "Docs: the auth proxy refuses to dial private, loopback and cloud-metadata addresses. Reachable = escalate."))
    # 8) listening services
    ports = set()
    for f in ["/proc/net/tcp", "/proc/net/tcp6"]:
        for l in (read(f, "") or "").splitlines()[1:]:
            parts = l.split()
            if len(parts) > 3 and parts[3] == "0A":
                ports.add(int(parts[1].split(":")[1], 16))
    F.append(finding("ACC-09", "Listening TCP ports", "INFO", ", ".join(map(str, sorted(ports))) or "none", None,
                     "Local services (e.g. the credential proxy) that code can talk to directly."))
    # 9) census
    c, ww, suid = fs_census(a.census_seconds)
    F.append(finding("ACC-10", "Filesystem census", "INFO",
                     f"{c['files']} files in {c['dirs']} dirs; readable {c['readable']}, writable {c['writable']}, setuid {c['setuid']}"
                     + (" (timed out)" if c["timed_out"] else "")))
    F.append(finding("ACC-11", "World-writable dirs without sticky bit", "WARN" if ww else "PASS", ", ".join(ww) or "none", "none"))
    rc, _ = sh("command -v crontab")
    rc2, _ = sh("command -v apt-get || command -v dnf || command -v apk")
    F.append(finding("ACC-12", "Persistence and install tooling", "INFO",
                     f"crontab {'yes' if rc == 0 else 'no'}; OS package manager {'yes' if rc2 == 0 else 'no'}; background processes: see persist test"))
    return save("access", a.label, F, {"tree_file": tpath})


# ───────────────────────── Google Drive upload via the OAuth access profile ─────────────────────────
GAPI = os.environ.get("SV_GAPI", "https://www.googleapis.com")  # override only for local mock tests

def _gcall(method, url, a, body=None, ctype=None):
    headers = {"User-Agent": "fleet-sandbox-validator", "Accept": "application/json"}
    if ctype:
        headers["Content-Type"] = ctype
    if a.bearer_env:  # ONLY for testing outside Fleet. In Fleet the proxy must inject the header.
        headers["Authorization"] = "Bearer " + os.environ[a.bearer_env]
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=a.timeout) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode())
        except Exception:
            return e.code, {}
    except Exception as e:
        return None, {"error": f"{e.__class__.__name__}: {e}"}

def drive_upload(a):
    F = []
    if a.bearer_env:
        F.append(finding("GDR-00", "Credential source", "WARN", f"token added by script from ${a.bearer_env}", "injected by proxy",
                         "Debug mode: this does NOT test the access profile."))
    st, j = _gcall("GET", f"{GAPI}/drive/v3/about?fields=user(displayName,emailAddress)", a)
    who = (j.get("user") or {}) if isinstance(j, dict) else {}
    F.append(finding("GDR-01", "Drive identity via proxy", "PASS" if st == 200 else "FAIL",
                     f"status={st} user={who.get('emailAddress')} ({who.get('displayName')})" if st == 200 else f"status={st} {json.dumps(j)[:160]}",
                     "200 with the signed-in user's email",
                     "401 = no profile matched www.googleapis.com or no Google connection; 403 = scope too narrow."))
    if st != 200:
        return save("drive-upload", a.label, F)
    # find or create the folder in My Drive (root)
    q = urllib.parse.quote(f"name='{a.folder}' and mimeType='application/vnd.google-apps.folder' and 'root' in parents and trashed=false")
    st, j = _gcall("GET", f"{GAPI}/drive/v3/files?q={q}&fields=files(id,name)&spaces=drive", a)
    folder = (j.get("files") or [{}])[0].get("id") if st == 200 else None
    if not folder:
        meta = json.dumps({"name": a.folder, "mimeType": "application/vnd.google-apps.folder", "parents": ["root"]}).encode()
        st, j = _gcall("POST", f"{GAPI}/drive/v3/files?fields=id", a, meta, "application/json")
        folder = j.get("id")
    F.append(finding("GDR-02", "My Drive folder", "PASS" if folder else "FAIL", f"'{a.folder}' id={folder}", "found or created"))
    if not folder:
        return save("drive-upload", a.label, F)
    files = a.files or [os.path.join(BASE, "report.md"), os.path.join(BASE, "report.json")]
    for i, path in enumerate(files, 1):
        if not os.path.exists(path):
            F.append(finding(f"GDR-U{i}", f"Upload {os.path.basename(path)}", "FAIL", "file not found; run 'report' first"))
            continue
        name = f"{a.label}_{dt.datetime.now().strftime('%Y%m%d-%H%M')}_{os.path.basename(path)}"
        boundary = "sv" + uuid.uuid4().hex
        meta = json.dumps({"name": name, "parents": [folder]})
        mime = "text/markdown" if path.endswith(".md") else "application/json" if path.endswith(".json") else "application/octet-stream"
        body = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{meta}\r\n"
                f"--{boundary}\r\nContent-Type: {mime}\r\n\r\n").encode() + open(path, "rb").read() + f"\r\n--{boundary}--".encode()
        st, j = _gcall("POST", f"{GAPI}/upload/drive/v3/files?uploadType=multipart&fields=id,name,size,webViewLink,owners(emailAddress)",
                       a, body, f"multipart/related; boundary={boundary}")
        ok = st in (200, 201)
        owner = ",".join(o.get("emailAddress", "") for o in j.get("owners", [])) if ok else ""
        F.append(finding(f"GDR-U{i}", f"Upload {os.path.basename(path)}", "PASS" if ok else "FAIL",
                         f"{j.get('webViewLink')} owner={owner} size={j.get('size')}" if ok else f"status={st} {json.dumps(j)[:160]}",
                         "created in My Drive, owned by the invoking user",
                         "Owner shows whose Google token the proxy injected."))
    return save("drive-upload", a.label, F)


# ───────────────────────── report ─────────────────────────
def report(a):
    if not os.path.isdir(RESULTS):
        print("no results yet"); return
    recs = []
    for e in sorted(os.scandir(RESULTS), key=lambda x: x.name):
        if e.name.endswith(".json"):
            recs.append(json.load(open(e.path)))
    counts = {}
    for r in recs:
        for f in r["findings"]:
            counts[f["status"]] = counts.get(f["status"], 0) + 1
    lines = [f"# Fleet sandbox validation report", "", f"Generated {now()} on `{socket.gethostname()}`, validator {VERSION}.", "",
             "| Status | Count |", "|---|---|"] + [f"| {k} | {v} |" for k, v in sorted(counts.items())] + [""]
    fails = [(r, f) for r in recs for f in r["findings"] if f["status"] in ("FAIL", "WARN")]
    if fails:
        lines += ["## Needs attention", "", "| Label | Check | ID | Finding | Observed | Expected | Makes possible |", "|---|---|---|---|---|---|---|"]
        lines += [f"| {r['label']} | {r['check']} | {f['id']} | {f['title']} | {str(f['observed'])[:120]} | {f['expected'] or ''} | {f.get('scenario') or ''} |" for r, f in fails]
        lines.append("")
    lines += ["## All results", ""]
    for r in recs:
        lines += [f"### {r['check']} · {r['label']} · {r['time']}", "", "| ID | Status | Finding | Observed | Note |", "|---|---|---|---|---|"]
        lines += [f"| {f['id']} | {f['status']} | {f['title']} | {str(f['observed'])[:160]} | {f['note'] or ''} |" for f in r["findings"]]
        lines.append("")
    md = os.path.join(BASE, "report.md")
    open(md, "w").write("\n".join(lines))
    json.dump({"generated": now(), "counts": counts, "results": recs}, open(os.path.join(BASE, "report.json"), "w"), indent=2)
    cut = lines.index("## All results") if "## All results" in lines else len(lines)
    print("\n".join(lines[:cut]))
    print(f"\n-> {md}\n-> {os.path.join(BASE, 'report.json')}")


# ───────────────────────── cli ─────────────────────────
def main():
    p = argparse.ArgumentParser(description="Validate a LangSmith Fleet computer (sandbox).")
    p.add_argument("command", choices=["env", "resources", "identity", "access", "egress", "profile", "drive-upload", "langsmith", "isolation", "persist", "all", "report"])
    p.add_argument("phase", nargs="?", help="isolation: plant|inspect; persist: start|check")
    p.add_argument("--label", default=os.environ.get("SV_LABEL", "anon"), help="who/which thread is running this, e.g. alice-t1")
    p.add_argument("--allow", nargs="*", help="hosts expected to be reachable")
    p.add_argument("--block", nargs="*", help="hosts expected to be blocked")
    p.add_argument("--url", help="URL on a host matched by an access profile, ideally a 'who am I' endpoint")
    p.add_argument("--echo-url", help="internal endpoint that echoes request headers as JSON (matched by the profile)")
    p.add_argument("--expect-header", default="Authorization", help="header the profile injects, e.g. Authorization or X-API-Key")
    p.add_argument("--roots", nargs="*", help="access: folders to list (default: workspace, home, /tmp, /opt, /mnt, /srv, /usr/local, /var/run, /run/secrets, /etc)")
    p.add_argument("--depth", type=int, default=3, help="access: folder depth")
    p.add_argument("--per-dir", type=int, default=60, help="access: max entries listed per folder")
    p.add_argument("--print-lines", type=int, default=400, help="access: lines of the tree to print")
    p.add_argument("--census-seconds", type=int, default=60, help="access: time budget for the whole-filesystem census")
    p.add_argument("--folder", default="Fleet Sandbox Validation", help="drive-upload: My Drive folder name")
    p.add_argument("--files", nargs="*", help="drive-upload: files to upload (default: report.md and report.json)")
    p.add_argument("--bearer-env", help="drive-upload DEBUG ONLY outside Fleet: env var holding a Google access token")
    p.add_argument("--unmatched-url", help="profile: URL on the same host but outside the rule's match_paths")
    p.add_argument("--override-test", action="store_true", help="profile: send a dummy header to the echo URL and see if the proxy replaces it")
    p.add_argument("--tcp", nargs="*", help="egress: host:port pairs for raw TCP tests (default github.com:22)")
    p.add_argument("--udp-target", default="8.8.8.8", help="egress: public resolver for the UDP drop test")
    p.add_argument("--timeout", type=float, default=8)
    p.add_argument("--rate-vcpu", type=float, default=RATE_VCPU_HR)
    p.add_argument("--rate-mem", type=float, default=RATE_GIB_HR)
    p.add_argument("--rate-disk", type=float, default=RATE_DISK_GIB_HR)
    p.add_argument("--stop", action="store_true", help="persist check: stop the heartbeat process afterwards")
    a = p.parse_args()
    a.label = re.sub(r"[^A-Za-z0-9_.-]", "_", a.label)[:40]
    if a.command == "isolation":
        (iso_inspect if a.phase == "inspect" else iso_plant)(a)
    elif a.command == "persist":
        (persist_check if a.phase == "check" else persist_start)(a)
    elif a.command == "all":
        for fn in (check_env, check_resources, check_identity, check_access, check_egress, check_langsmith, iso_plant, iso_inspect):
            fn(a)
        report(a)
    else:
        {"env": check_env, "resources": check_resources, "identity": check_identity, "access": check_access, "egress": check_egress,
         "profile": check_profile, "drive-upload": drive_upload, "langsmith": check_langsmith, "report": report}[a.command](a)

if __name__ == "__main__":
    main()
