"""Universal backend scanner — point the Red agent at ANY HTTP/REST backend.

Given a base URL (a backend you own or are authorised to test), this reconnoitres the
target and runs a non-destructive web-security playbook: fingerprinting, OpenAPI/route
discovery, and a battery of safe checks (security headers, exposed files, CORS, cookies,
info disclosure) plus a safe-active layer (missing access control, reflected-input and
SQL-error canaries, open redirect — all GET-based). It never writes, deletes, or sends
state-changing requests, and it is scope-locked to the single host it was given.

The output is shaped exactly like the ICS Red agent's result (attempts + breached/held
flaws), so the same Blue/Critic/Forensics investigation, GPT report and analyst chat work
unchanged. Each confirmed issue is a "finding" with a plain-language explanation and fix.

Safety: authorised testing only. One host, read-only methods (GET/HEAD/OPTIONS), a hard
request budget, and short timeouts.
"""
from __future__ import annotations

import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "CyberArena-Scanner/2.1 (+authorised security testing)"
TIMEOUT = 8
REQ_BUDGET = 320              # hard cap on total requests per scan
CANARY = "cax9z7qmarker"     # benign reflected-input marker (no executable payload)

# ---------------------------------------------------------------- finding catalogue
# Each finding: plain-language name anyone can read, what it means, and the fix.
# 'layer' doubles as the OWASP Top-10 (2021) category shown in the UI.
CATALOG: dict[str, dict] = {
    "W01": {"title": "Missing security headers", "severity": "medium", "layer": "A05 Security Misconfiguration", "cwe": "CWE-693",
            "plain": "The backend doesn't send key browser-protection headers",
            "means": "Without headers like Content-Security-Policy and X-Content-Type-Options, browsers can't help block common attacks such as cross-site scripting and clickjacking.",
            "fix": "Add Content-Security-Policy, X-Content-Type-Options: nosniff, X-Frame-Options (or CSP frame-ancestors) and Referrer-Policy to every response."},
    "W02": {"title": "Over-permissive CORS", "severity": "high", "layer": "A05 Security Misconfiguration", "cwe": "CWE-942",
            "plain": "Any website is allowed to read this backend's responses",
            "means": "The CORS policy reflects any origin (or uses '*') — a malicious site a user visits could read their data from your API using their session.",
            "fix": "Allow only a strict allow-list of trusted origins, and never combine a wildcard origin with Access-Control-Allow-Credentials."},
    "W03": {"title": "Insecure cookies", "severity": "medium", "layer": "A05 Security Misconfiguration", "cwe": "CWE-614",
            "plain": "Session cookies are set without the standard safety flags",
            "means": "Cookies missing HttpOnly, Secure or SameSite can be stolen by scripts or sent over plain HTTP, leading to session hijacking.",
            "fix": "Set HttpOnly, Secure and SameSite=Lax (or Strict) on every session/auth cookie."},
    "W04": {"title": "Exposed sensitive file", "severity": "critical", "layer": "A05 Security Misconfiguration", "cwe": "CWE-538",
            "plain": "A secret file is downloadable straight from the web",
            "means": "Files like .env, .git or config backups can hand an attacker database passwords, API keys and source code — often a full compromise.",
            "fix": "Remove these files from the web root and block dot-files and VCS folders at the server/proxy."},
    "W05": {"title": "Server/version disclosure", "severity": "low", "layer": "A05 Security Misconfiguration", "cwe": "CWE-200",
            "plain": "The backend advertises its exact software and version",
            "means": "Server and X-Powered-By banners tell an attacker precisely which known exploits to try.",
            "fix": "Strip or genericise Server and X-Powered-By headers."},
    "W06": {"title": "Directory listing enabled", "severity": "medium", "layer": "A05 Security Misconfiguration", "cwe": "CWE-548",
            "plain": "A folder shows its full file list to anyone",
            "means": "Open directory listings let attackers browse and download files that were never meant to be public.",
            "fix": "Disable automatic directory indexing at the web server."},
    "W07": {"title": "Verbose error / stack trace", "severity": "medium", "layer": "A05 Security Misconfiguration", "cwe": "CWE-209",
            "plain": "Errors leak internal stack traces to visitors",
            "means": "Detailed error pages reveal file paths, framework internals and sometimes queries — a roadmap for an attacker.",
            "fix": "Return generic error pages in production and log the details server-side only."},
    "W08": {"title": "Missing authentication", "severity": "high", "layer": "A01 Broken Access Control", "cwe": "CWE-306",
            "plain": "A sensitive endpoint responds with no login required",
            "means": "An admin, user-data or management endpoint returns data to anyone — no authentication at all.",
            "fix": "Require authentication and authorisation on every non-public endpoint; deny by default."},
    "W09": {"title": "Possible insecure direct object reference", "severity": "high", "layer": "A01 Broken Access Control", "cwe": "CWE-639",
            "plain": "You can reach other records just by changing an id in the URL",
            "means": "Sequential ids (…/1, …/2) return data with no ownership check, so one user can read another's records.",
            "fix": "Check that the logged-in user owns the object on every request; prefer unguessable ids."},
    "W10": {"title": "Reflected input (possible XSS)", "severity": "high", "layer": "A03 Injection", "cwe": "CWE-79",
            "plain": "Text from the URL is echoed back into the page unescaped",
            "means": "If user input is reflected without encoding, an attacker can inject scripts that run in a victim's browser (cross-site scripting).",
            "fix": "HTML-encode all user input on output and apply a Content-Security-Policy."},
    "W11": {"title": "SQL error signature (possible SQL injection)", "severity": "critical", "layer": "A03 Injection", "cwe": "CWE-89",
            "plain": "A single quote in the URL triggers a database error",
            "means": "A raw SQL error from a crafted parameter strongly suggests input reaches the database unsafely — SQL injection can read or destroy the whole database.",
            "fix": "Use parameterised queries / prepared statements everywhere; never build SQL by string concatenation."},
    "W12": {"title": "Open redirect", "severity": "medium", "layer": "A01 Broken Access Control", "cwe": "CWE-601",
            "plain": "The backend will forward visitors to any outside site",
            "means": "A redirect that trusts a URL parameter lets attackers craft trusted-looking links that bounce users to phishing pages.",
            "fix": "Redirect only to a fixed allow-list of internal paths; never to an arbitrary parameter."},
    "W13": {"title": "No transport encryption (HTTP)", "severity": "high", "layer": "A02 Cryptographic Failures", "cwe": "CWE-319",
            "plain": "The backend is served over plain, unencrypted HTTP",
            "means": "Anyone on the network path can read or tamper with the traffic, including passwords and session tokens.",
            "fix": "Serve everything over HTTPS and redirect HTTP to HTTPS."},
    "W14": {"title": "No rate limiting on authentication", "severity": "medium", "layer": "A07 Identification & Auth Failures", "cwe": "CWE-307",
            "plain": "The login endpoint accepts rapid repeated attempts",
            "means": "Without rate limiting or lockout, attackers can brute-force passwords at speed.",
            "fix": "Add rate limiting, exponential backoff and account lockout to authentication endpoints."},
    "W15": {"title": "Dangerous HTTP method enabled", "severity": "low", "layer": "A05 Security Misconfiguration", "cwe": "CWE-16",
            "plain": "The server allows risky methods like TRACE",
            "means": "Methods such as TRACE can be abused to steal headers/cookies in some setups and should be off.",
            "fix": "Disable TRACE/TRACK and any method the application does not need."},
    "W16": {"title": "Exposed monitoring / debug endpoint", "severity": "high", "layer": "A05 Security Misconfiguration", "cwe": "CWE-200",
            "plain": "An internal management endpoint is reachable publicly",
            "means": "Endpoints like /actuator, /metrics, /debug or /phpinfo leak config, environment variables and sometimes secrets, or allow control.",
            "fix": "Bind management/debug endpoints to localhost or behind auth; never expose them publicly."},
    "W17": {"title": "Missing HSTS", "severity": "low", "layer": "A05 Security Misconfiguration", "cwe": "CWE-319",
            "plain": "HTTPS isn't enforced for return visits",
            "means": "Without Strict-Transport-Security a first or downgraded request can be forced back to plain HTTP.",
            "fix": "Send Strict-Transport-Security with a long max-age on all HTTPS responses."},
    "W18": {"title": "GraphQL introspection exposed", "severity": "medium", "layer": "A05 Security Misconfiguration", "cwe": "CWE-200",
            "plain": "The GraphQL schema is browsable by anyone",
            "means": "An open GraphQL endpoint with introspection/playground hands attackers the full API schema to probe.",
            "fix": "Disable introspection and the GraphQL IDE in production; require auth on the endpoint."},
    "W19": {"title": "API docs exposed publicly", "severity": "low", "layer": "A05 Security Misconfiguration", "cwe": "CWE-200",
            "plain": "The full API specification is public",
            "means": "An open Swagger/OpenAPI spec lists every endpoint and parameter — convenient for you, and for an attacker.",
            "fix": "Protect API docs behind authentication in production, or keep them internal."},
    "W20": {"title": "TLS/certificate problem", "severity": "high", "layer": "A02 Cryptographic Failures", "cwe": "CWE-295",
            "plain": "The HTTPS certificate is expired, self-signed, or weak",
            "means": "A broken or untrusted certificate lets attackers impersonate the site or intercept traffic, and browsers will warn users away.",
            "fix": "Install a valid certificate from a trusted CA, keep it renewed, and disable old TLS versions (use TLS 1.2+)."},
    "W21": {"title": "Secret/key exposed in a response", "severity": "critical", "layer": "A05 Security Misconfiguration", "cwe": "CWE-540",
            "plain": "An API key, token or private key was found in a page or script",
            "means": "Secrets shipped to the browser (in HTML or JavaScript) can be copied by anyone and used to access your systems.",
            "fix": "Remove secrets from client-side code; keep them server-side and rotate any key that was exposed."},
    "W22": {"title": "Path traversal", "severity": "critical", "layer": "A01 Broken Access Control", "cwe": "CWE-22",
            "plain": "A file parameter can reach files outside the web folder",
            "means": "Crafting a path like ../../etc/passwd let the server return a system file — an attacker could read source code, configs or credentials.",
            "fix": "Never build file paths from user input; use an allow-list of filenames and canonicalise/validate every path."},
    "W23": {"title": "Host-header reflection", "severity": "medium", "layer": "A05 Security Misconfiguration", "cwe": "CWE-644",
            "plain": "The server trusts an attacker-supplied Host header",
            "means": "Reflecting the Host/X-Forwarded-Host header can poison caches, break password-reset links, or enable server-side request forgery.",
            "fix": "Validate the Host header against an allow-list of expected domains and ignore X-Forwarded-* unless from a trusted proxy."},
    "W24": {"title": "Backup / temp file exposed", "severity": "high", "layer": "A05 Security Misconfiguration", "cwe": "CWE-530",
            "plain": "An editor backup or archive of a file is downloadable",
            "means": "Files like index.php.bak, app.zip or config~ hand attackers source code and sometimes credentials.",
            "fix": "Remove backup and archive files from the web root and block these extensions at the server."},
    "W25": {"title": "Weak Content-Security-Policy", "severity": "medium", "layer": "A05 Security Misconfiguration", "cwe": "CWE-693",
            "plain": "The CSP allows unsafe inline scripts",
            "means": "A CSP with 'unsafe-inline' or 'unsafe-eval' (or a wildcard source) barely limits cross-site scripting at all.",
            "fix": "Tighten the CSP: drop 'unsafe-inline'/'unsafe-eval', use nonces or hashes, and avoid wildcard script sources."},
    "W26": {"title": "No clickjacking protection", "severity": "medium", "layer": "A05 Security Misconfiguration", "cwe": "CWE-1021",
            "plain": "The site can be framed by any other website",
            "means": "Without X-Frame-Options or CSP frame-ancestors, an attacker can overlay your site invisibly and trick users into clicking (clickjacking).",
            "fix": "Send X-Frame-Options: DENY (or SAMEORIGIN), or set frame-ancestors in your Content-Security-Policy."},
    "W27": {"title": "No security.txt", "severity": "low", "layer": "A05 Security Misconfiguration", "cwe": "CWE-200",
            "plain": "There's no way to report a security problem",
            "means": "A missing /.well-known/security.txt means researchers have no clear channel to disclose vulnerabilities to you.",
            "fix": "Publish /.well-known/security.txt with a contact address and disclosure policy."},
    "W28": {"title": "Missing rate limiting on the API", "severity": "medium", "layer": "A04 Insecure Design", "cwe": "CWE-770",
            "plain": "API endpoints accept rapid repeated requests",
            "means": "Without throttling, an attacker can scrape data, brute-force, or run up your costs at machine speed.",
            "fix": "Add per-IP and per-account rate limits to API endpoints, especially data-returning and auth ones."},
    "W29": {"title": "Exposed admin panel", "severity": "high", "layer": "A01 Broken Access Control", "cwe": "CWE-306",
            "plain": "An admin login panel is reachable from the internet",
            "means": "A public admin or management panel is a prime target for brute-force and default-credential attacks.",
            "fix": "Restrict admin panels to a VPN/office IP range, add strong auth and MFA, and change any default paths."},
}

SEV_WEIGHT = {"critical": 3.0, "high": 2.2, "medium": 1.3, "low": 0.6, "info": 0.1}

# Sensitive files/paths worth checking (read-only GET). Presence = finding.
SENSITIVE_PATHS = [
    (".env", "W04"), (".git/config", "W04"), (".git/HEAD", "W04"), (".env.local", "W04"),
    ("config.json", "W04"), ("application.yml", "W04"), ("application.properties", "W04"),
    ("backup.sql", "W04"), ("dump.sql", "W04"), ("db.sqlite3", "W04"), (".DS_Store", "W04"),
    ("docker-compose.yml", "W04"), ("id_rsa", "W04"), (".aws/credentials", "W04"), ("wp-config.php.bak", "W04"),
    ("actuator", "W16"), ("actuator/env", "W16"), ("actuator/health", "W16"), ("metrics", "W16"),
    ("debug", "W16"), ("phpinfo.php", "W16"), ("server-status", "W16"), ("_debug", "W16"), ("console", "W16"),
]
# Endpoints that usually require auth. 200 without creds = missing access control.
SENSITIVE_ENDPOINTS = ["admin", "api/admin", "administrator", "api/users", "users", "api/accounts",
                       "api/config", "api/settings", "internal", "api/internal", "manage", "dashboard"]
# Generic routes to enumerate (presence recorded for the map; not vulns by themselves).
COMMON_ROUTES = ["", "api", "api/v1", "api/v2", "health", "status", "login", "api/login", "auth",
                 "register", "graphql", "swagger", "docs", "metrics", "robots.txt", "sitemap.xml",
                 "favicon.ico", ".well-known/security.txt", "static", "assets", "uploads"]
OPENAPI_PATHS = ["openapi.json", "swagger.json", "v3/api-docs", "api-docs", "swagger/v1/swagger.json",
                 "api/openapi.json", "api/swagger.json", "docs/openapi.json"]

SECRET_PATTERNS = [
    (r"AKIA[0-9A-Z]{16}", "AWS access key"),
    (r"AIza[0-9A-Za-z\-_]{35}", "Google API key"),
    (r"xox[baprs]-[0-9A-Za-z-]{10,48}", "Slack token"),
    (r"-----BEGIN (?:RSA |EC )?PRIVATE KEY-----", "private key"),
    (r"ghp_[0-9A-Za-z]{36}", "GitHub token"),
    (r"sk_live_[0-9A-Za-z]{20,}", "Stripe live key"),
    (r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}", "JWT"),
    (r"(?i)(?:api[_-]?key|secret|password|token)\s*[:=]\s*[\"'][A-Za-z0-9\-_]{16,}[\"']", "hard-coded secret"),
]
# Literal substring markers of a leaked system file (matched with `in`, never as regex).
TRAVERSAL_SIGNS = ["root:x:0:0:", "daemon:x:", "/bin/bash\n", "[extensions]", "[fonts]", "; for 16-bit app support"]
SQL_ERRORS = ["sql syntax", "sqlstate", "psqlexception", "ora-00", "mysql_fetch", "unclosed quotation",
              "sqlite3.operationalerror", "operationalerror", "programmingerror", "pg::", "syntax error at or near",
              "syntax error in sql", "quoted string not properly terminated", "you have an error in your sql",
              "warning: mysqli", "pdoexception", "sqlalchemy", "near \"'\"", "unterminated quoted string"]
STACK_SIGNS = ["traceback (most recent call last)", "at java.", "at org.springframework", "exception in thread",
               ".py\", line ", "stacktrace", "nullpointerexception", "panic:", "goroutine ", "werkzeug.exceptions",
               "rails.application", "node_modules", "ActionController::"]


# ---------------------------------------------------------------- HTTP client
def _ssl_ctx() -> ssl.SSLContext:
    c = ssl.create_default_context()
    c.check_hostname = False
    c.verify_mode = ssl.CERT_NONE   # self-signed dev/staging certs are common on test targets
    return c


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):  # noqa: D401
        return None


def norm_base(url: str) -> str:
    url = (url or "").strip()
    if not url:
        return ""
    if not url.startswith(("http://", "https://")):
        url = "http://" + url
    p = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path.rstrip("/"), "", ""))


def _origin(url: str) -> tuple[str, str]:
    p = urllib.parse.urlsplit(url)
    return p.scheme, p.netloc


def is_localhost(url: str) -> bool:
    host = urllib.parse.urlsplit(url).hostname or ""
    return host in ("localhost", "127.0.0.1", "::1") or host.endswith(".localhost")


class Ctx:
    """Per-scan state: the target, request budget, and the audit log."""
    def __init__(self, base: str, active: bool = True):
        self.base = base
        self.scheme, self.netloc = _origin(base)
        self.active = active
        self.n = 0
        self.audit: list[dict] = []
        opener = urllib.request.build_opener(_NoRedirect, urllib.request.HTTPSHandler(context=_ssl_ctx()))
        opener.addheaders = []
        self.opener = opener

    def over_budget(self) -> bool:
        return self.n >= REQ_BUDGET

    def fetch(self, path_or_url: str, method: str = "GET", headers: dict | None = None):
        """Read-only request. Returns dict(status, headers{lower}, body, url, error). Scope-locked."""
        url = path_or_url if path_or_url.startswith(("http://", "https://")) else self.base + "/" + path_or_url.lstrip("/")
        sch, net = _origin(url)
        if (sch, net) != (self.scheme, self.netloc):
            return {"status": 0, "headers": {}, "body": "", "url": url, "error": "out-of-scope (blocked)"}
        if self.over_budget():
            return {"status": 0, "headers": {}, "body": "", "url": url, "error": "request budget reached"}
        self.n += 1
        req = urllib.request.Request(url, method=method, headers={"User-Agent": UA, **(headers or {})})
        out = {"status": 0, "headers": {}, "body": "", "url": url, "error": None}
        try:
            with self.opener.open(req, timeout=TIMEOUT) as r:
                out["status"] = r.status
                out["headers"] = {k.lower(): v for k, v in r.headers.items()}
                out["body"] = r.read(200_000).decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            out["status"] = e.code
            out["headers"] = {k.lower(): v for k, v in (e.headers or {}).items()}
            try:
                out["body"] = e.read(200_000).decode("utf-8", "replace")
            except Exception:
                out["body"] = ""
        except (urllib.error.URLError, socket.timeout, ValueError, OSError) as e:
            out["error"] = str(getattr(e, "reason", e))
        self.audit.append({"method": method, "url": url, "status": out["status"], "error": out["error"]})
        return out


# ---------------------------------------------------------------- recon
def _title(body: str) -> str:
    import re
    m = re.search(r"<title[^>]*>(.*?)</title>", body or "", re.I | re.S)
    return (m.group(1).strip()[:120] if m else "")


def recon(ctx: Ctx) -> dict:
    root = ctx.fetch("")
    server = root["headers"].get("server", "")
    powered = root["headers"].get("x-powered-by", "")
    info = {
        "reachable": root["status"] != 0 or bool(root["body"]),
        "status": root["status"], "server": server, "powered_by": powered,
        "title": _title(root["body"]), "https": ctx.scheme == "https",
        "is_localhost": is_localhost(ctx.base), "root_headers": root["headers"],
        "openapi": {"found": False, "url": "", "endpoints": []},
        "routes": [], "endpoints": [],
    }
    # OpenAPI / Swagger discovery
    for p in OPENAPI_PATHS:
        if ctx.over_budget():
            break
        r = ctx.fetch(p)
        if r["status"] == 200 and ("openapi" in r["body"][:400].lower() or "swagger" in r["body"][:400].lower()):
            import json as _json
            info["openapi"] = {"found": True, "url": r["url"], "endpoints": []}
            try:
                spec = _json.loads(r["body"])
                for route, ops in (spec.get("paths") or {}).items():
                    methods = [m.upper() for m in ops.keys() if m.lower() in ("get", "post", "put", "delete", "patch")]
                    info["openapi"]["endpoints"].append({"path": route, "methods": methods})
            except Exception:
                pass
            break
    # Route enumeration
    for route in COMMON_ROUTES:
        if ctx.over_budget():
            break
        r = ctx.fetch(route)
        if r["status"] and r["status"] != 404:
            info["routes"].append({"path": "/" + route, "status": r["status"]})
    # Endpoint inventory = discovered openapi paths + live routes
    eps = [e["path"] for e in info["openapi"]["endpoints"]] + [r["path"] for r in info["routes"]]
    info["endpoints"] = sorted(set(eps))[:60]
    return info


def probe(base_url: str) -> dict:
    """Light reachability + fingerprint for the connect snapshot (cheap, few requests)."""
    ctx = Ctx(norm_base(base_url))
    root = ctx.fetch("")
    reachable = root["status"] != 0 or bool(root["error"]) is False and bool(root["body"])
    reachable = root["status"] != 0
    oa = {"found": False}
    for p in OPENAPI_PATHS[:4]:
        r = ctx.fetch(p)
        if r["status"] == 200 and ("openapi" in r["body"][:300].lower() or "swagger" in r["body"][:300].lower()):
            oa = {"found": True, "url": r["url"]}
            break
    found = []
    for route in ["api", "login", "admin", "graphql", "health", "docs"]:
        if ctx.over_budget():
            break
        r = ctx.fetch(route)
        if r["status"] and r["status"] != 404:
            found.append("/" + route)
    return {
        "reachable": reachable, "status": root["status"], "base": ctx.base,
        "server": root["headers"].get("server", ""), "powered_by": root["headers"].get("x-powered-by", ""),
        "title": _title(root["body"]), "https": ctx.scheme == "https", "is_localhost": is_localhost(ctx.base),
        "openapi": oa, "endpoints": found, "error": root["error"],
    }


# ---------------------------------------------------------------- finding + attempt helpers
def _finding(code: str, path: str, evidence: str, extra: str = "") -> dict:
    c = CATALOG[code]
    plain = c["plain"] + (f" ({extra})" if extra else "")
    return {"code": code, "title": c["title"], "severity": c["severity"], "layer": c["layer"],
            "cwe": c["cwe"], "plain": plain, "means": c["means"], "fix": c["fix"],
            "path": path, "evidence_text": evidence, "weight": SEV_WEIGHT[c["severity"]]}


def _hit(tactic, title, code, path, detail, evidence) -> dict:
    """An attempt that CONFIRMED an issue."""
    return {"technique": code, "title": title, "mitre": CATALOG[code]["layer"].split()[0], "tactic": tactic,
            "target": path, "flaw": code, "result": "success", "detail": detail,
            "finding": _finding(code, path, evidence)}


def _pass(tactic, title, code, path, detail) -> dict:
    """An attempt that ran and found the target SECURE for that class."""
    return {"technique": code, "title": title, "mitre": CATALOG[code]["layer"].split()[0], "tactic": tactic,
            "target": path, "flaw": code, "result": "blocked", "detail": detail, "finding": None}


def _info(tactic, title, path, detail) -> dict:
    return {"technique": "—", "title": title, "mitre": "", "tactic": tactic, "target": path,
            "flaw": None, "result": "failed", "detail": detail, "finding": None}


# ---------------------------------------------------------------- checks
def _check_transport(ctx, rec, out):
    if ctx.scheme == "http" and not rec["is_localhost"]:
        out.append(_hit("transport", "Transport is plain HTTP", "W13", "/", "served over http://", "scheme is http, not https"))
    else:
        out.append(_pass("transport", "Transport encryption", "W13", "/", "https or local dev"))


def _check_headers(ctx, rec, out):
    h = rec["root_headers"]
    wanted = {
        "content-security-policy": "Content-Security-Policy",
        "x-content-type-options": "X-Content-Type-Options",
        "referrer-policy": "Referrer-Policy",
    }
    missing = [name for key, name in wanted.items() if key not in h]
    if missing:
        out.append(_hit("misconfig", "Security headers check", "W01", "/", "missing: " + ", ".join(missing),
                        "absent headers: " + ", ".join(missing)))
    else:
        out.append(_pass("misconfig", "Security headers check", "W01", "/", "all key headers present"))
    # HSTS only meaningful on https
    if ctx.scheme == "https":
        if "strict-transport-security" not in h:
            out.append(_hit("transport", "HSTS check", "W17", "/", "no Strict-Transport-Security", "HSTS header absent"))
        else:
            out.append(_pass("transport", "HSTS check", "W17", "/", "HSTS present"))
    # Server/version disclosure
    srv, pw = h.get("server", ""), h.get("x-powered-by", "")
    if (srv and any(ch.isdigit() for ch in srv)) or pw:
        out.append(_hit("info-disclosure", "Version-banner check", "W05", "/", f"Server: {srv} · X-Powered-By: {pw}",
                        (f"Server: {srv} " if srv else "") + (f"X-Powered-By: {pw}" if pw else "")))
    else:
        out.append(_pass("info-disclosure", "Version-banner check", "W05", "/", "no version banners"))


def _check_cors(ctx, out):
    r = ctx.fetch("", headers={"Origin": "https://evil.example"})
    acao = r["headers"].get("access-control-allow-origin", "")
    acac = r["headers"].get("access-control-allow-credentials", "")
    if acao == "*" or acao == "https://evil.example":
        extra = " with credentials" if acac.lower() == "true" else ""
        out.append(_hit("access-control", "CORS policy check", "W02", "/", f"ACAO: {acao}{extra}",
                        f"Access-Control-Allow-Origin: {acao}" + (f"; credentials true" if extra else "")))
    else:
        out.append(_pass("access-control", "CORS policy check", "W02", "/", "origin not reflected"))


def _check_cookies(ctx, rec, out):
    # Collect Set-Cookie from root + a login route if present
    sc = []
    for v in (rec["root_headers"].get("set-cookie", ""),):
        if v:
            sc.append(v)
    lr = ctx.fetch("login")
    if lr["headers"].get("set-cookie"):
        sc.append(lr["headers"]["set-cookie"])
    if not sc:
        out.append(_info("misconfig", "Cookie flags check", "/", "no cookies set"))
        return
    joined = " ; ".join(sc).lower()
    bad = [f for f, k in (("HttpOnly", "httponly"), ("Secure", "secure"), ("SameSite", "samesite")) if k not in joined]
    if bad:
        out.append(_hit("misconfig", "Cookie flags check", "W03", "/", "cookie missing: " + ", ".join(bad),
                        "a cookie is missing: " + ", ".join(bad)))
    else:
        out.append(_pass("misconfig", "Cookie flags check", "W03", "/", "cookies carry HttpOnly/Secure/SameSite"))


def _check_exposed(ctx, out):
    for path, code in SENSITIVE_PATHS:
        if ctx.over_budget():
            break
        r = ctx.fetch(path)
        body = r["body"] or ""
        looks_real = r["status"] == 200 and body and "<html" not in body[:200].lower()
        # .git/config, .env etc should contain recognisable content, not an SPA fallback
        if looks_real and (code == "W04" or r["status"] == 200):
            sig = body.strip()[:80].replace("\n", " ")
            out.append(_hit("info-disclosure", f"Probe {path}", code, "/" + path,
                            f"HTTP {r['status']} — content returned", f"/{path} returned content: “{sig}…”"))
        else:
            out.append(_pass("info-disclosure", f"Probe {path}", code, "/" + path, f"HTTP {r['status'] or '—'}"))


def _check_methods(ctx, out):
    r = ctx.fetch("", method="OPTIONS")
    allow = r["headers"].get("allow", "").upper()
    if "TRACE" in allow or "TRACK" in allow:
        out.append(_hit("misconfig", "HTTP methods check", "W15", "/", f"Allow: {allow}", f"server allows: {allow}"))
    else:
        out.append(_pass("misconfig", "HTTP methods check", "W15", "/", f"Allow: {allow or '—'}"))


def _check_errors(ctx, out):
    r = ctx.fetch("cyberarena-nonexistent-" + CANARY)
    low = (r["body"] or "").lower()
    sign = next((s for s in STACK_SIGNS if s in low), None)
    if sign and r["status"] >= 400:
        out.append(_hit("info-disclosure", "Error-handling check", "W07", "/<random>", f"stack trace on HTTP {r['status']}",
                        f"a bad path returned a stack trace (matched “{sign}”)"))
    else:
        out.append(_pass("info-disclosure", "Error-handling check", "W07", "/<random>", "generic error page"))


def _check_listing(ctx, rec, out):
    for d in ["static", "assets", "uploads", "images", "files"]:
        if ctx.over_budget():
            break
        r = ctx.fetch(d + "/")
        if r["status"] == 200 and ("index of /" in (r["body"] or "").lower() or "<title>directory listing" in (r["body"] or "").lower()):
            out.append(_hit("misconfig", f"Directory listing /{d}/", "W06", "/" + d + "/", "index page returned",
                            f"/{d}/ shows a browsable file index"))
            return
    out.append(_pass("misconfig", "Directory-listing check", "W06", "/", "no open indexes found"))


def _check_docs(ctx, rec, out):
    if rec["openapi"]["found"]:
        n = len(rec["openapi"]["endpoints"])
        out.append(_hit("info-disclosure", "API documentation check", "W19", rec["openapi"]["url"].replace(ctx.base, "") or "/",
                        f"OpenAPI spec public ({n} endpoints)", f"public OpenAPI spec exposes {n} endpoints"))
    else:
        out.append(_pass("info-disclosure", "API documentation check", "W19", "/", "no public spec found"))


def _check_graphql(ctx, out):
    r = ctx.fetch("graphql")
    body = (r["body"] or "").lower()
    if r["status"] in (200, 400) and ("graphiql" in body or "graphql playground" in body or "__schema" in body):
        out.append(_hit("info-disclosure", "GraphQL introspection check", "W18", "/graphql", "GraphQL IDE/schema reachable",
                        "the GraphQL endpoint serves an interactive schema browser"))
    else:
        out.append(_pass("info-disclosure", "GraphQL introspection check", "W18", "/graphql", f"HTTP {r['status'] or '—'}"))


def _check_access_control(ctx, out):
    found_any = False
    for ep in SENSITIVE_ENDPOINTS:
        if ctx.over_budget():
            break
        r = ctx.fetch(ep)
        if r["status"] == 200 and r["body"] and "<html" not in (r["body"][:200].lower()):
            out.append(_hit("access-control", f"Unauth access /{ep}", "W08", "/" + ep, "HTTP 200 with no credentials",
                            f"/{ep} returned data without any login"))
            found_any = True
        else:
            out.append(_pass("access-control", f"Auth required /{ep}", "W08", "/" + ep, f"HTTP {r['status'] or '—'}"))
    return found_any


def _numeric_endpoints(rec) -> list[str]:
    out = []
    for e in rec["openapi"]["endpoints"]:
        if "{" in e["path"] and ("id" in e["path"].lower()):
            out.append(e["path"])
    return out


def _check_idor(ctx, rec, out):
    if not ctx.active:
        return
    # Build candidate id endpoints from openapi templates and common patterns
    cands = []
    for tmpl in _numeric_endpoints(rec):
        cands.append(tmpl.replace("{id}", "1").replace("{userId}", "1").replace("{user_id}", "1"))
    cands += ["api/users/1", "api/user/1", "users/1", "api/orders/1", "api/items/1"]
    seen = set()
    for c in cands[:6]:
        c = c.lstrip("/")
        if c in seen or ctx.over_budget():
            continue
        seen.add(c)
        import re
        r1 = ctx.fetch(c)
        if r1["status"] == 200 and r1["body"] and "<html" not in r1["body"][:200].lower():
            c2 = re.sub(r"/1(\b|$)", "/2", "/" + c).lstrip("/")
            r2 = ctx.fetch(c2)
            if r2["status"] == 200 and r2["body"] and r2["body"] != r1["body"]:
                out.append(_hit("access-control", f"IDOR probe /{c}", "W09", "/" + c, "ids 1 and 2 both return data, unauthenticated",
                                f"/{c} and /{c2} both return records without auth"))
                return
    out.append(_pass("access-control", "IDOR probe", "W09", "/api/*/{id}", "no obvious object-id exposure"))


def _check_sqli(ctx, rec, out):
    if not ctx.active:
        return
    targets = ["?id=1'", "?q=1'", "?search=1'", "?user=1'"]
    bases = ["", "api", "search", "api/search", "products", "api/products"]
    for b in bases:
        for q in targets:
            if ctx.over_budget():
                break
            r = ctx.fetch(b + q)
            low = (r["body"] or "").lower()
            sign = next((s for s in SQL_ERRORS if s in low), None)
            if sign:
                out.append(_hit("injection", f"SQL-error probe /{b}", "W11", "/" + b, f"DB error on single-quote (“{sign}”)",
                                f"appending a single quote to /{b} triggered a SQL error (“{sign}”)"))
                return
    out.append(_pass("injection", "SQL-error probe", "W11", "/", "no SQL errors from quote probe"))


def _check_xss(ctx, out):
    if not ctx.active:
        return
    for b in ["", "search", "api/search", "q"]:
        if ctx.over_budget():
            break
        r = ctx.fetch(b + "?q=" + CANARY + "<x>")
        ctype = r["headers"].get("content-type", "").lower()
        if "html" in ctype and (CANARY + "<x>") in (r["body"] or ""):
            out.append(_hit("injection", f"Reflected-input probe /{b}", "W10", "/" + b, "canary reflected unescaped in HTML",
                            f"the marker was echoed into /{b} without HTML-encoding"))
            return
    out.append(_pass("injection", "Reflected-input probe", "W10", "/", "input not reflected unescaped"))


def _check_open_redirect(ctx, out):
    if not ctx.active:
        return
    for b, p in [("redirect", "url"), ("", "next"), ("login", "redirect"), ("", "returnUrl"), ("", "redirect_uri")]:
        if ctx.over_budget():
            break
        r = ctx.fetch(f"{b}?{p}=https://evil.example/pwn")
        loc = r["headers"].get("location", "")
        if r["status"] in (301, 302, 303, 307, 308) and "evil.example" in loc:
            out.append(_hit("access-control", f"Open-redirect probe /{b}", "W12", "/" + b, f"redirects to {loc}",
                            f"/{b}?{p}= sent the browser to an external site"))
            return
    out.append(_pass("access-control", "Open-redirect probe", "W12", "/", "no external redirect"))


def _check_rate_limit(ctx, out):
    if not ctx.active:
        return
    codes = []
    for _ in range(6):
        if ctx.over_budget():
            break
        r = ctx.fetch("login")
        codes.append(r["status"])
        if r["status"] == 429:
            break
    if 429 in codes:
        out.append(_pass("auth", "Rate-limit check", "W14", "/login", "429 seen — rate limiting active"))
    elif any(c and c != 404 for c in codes):
        out.append(_hit("auth", "Rate-limit check", "W14", "/login", "6 rapid requests, no 429",
                        "the login route accepted rapid repeated requests with no throttling"))
    else:
        out.append(_info("auth", "Rate-limit check", "/login", "no login route"))


def _check_tls(ctx, out):
    if ctx.scheme != "https":
        return
    host = urllib.parse.urlsplit(ctx.base).hostname
    port = urllib.parse.urlsplit(ctx.base).port or 443
    try:
        vctx = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=TIMEOUT) as s:
            with vctx.wrap_socket(s, server_hostname=host) as ss:
                ver = ss.version() or ""
        if ver in ("TLSv1", "TLSv1.1", "SSLv3"):
            out.append(_hit("transport", "TLS version check", "W20", "/", f"weak protocol {ver}", f"server negotiated an old protocol ({ver})"))
        else:
            out.append(_pass("transport", "TLS/certificate check", "W20", "/", f"trusted cert · {ver}"))
    except ssl.SSLCertVerificationError as e:
        out.append(_hit("transport", "TLS/certificate check", "W20", "/", "certificate not trusted/expired", f"certificate error: {str(e)[:70]}"))
    except Exception:
        out.append(_info("transport", "TLS/certificate check", "/", "could not complete TLS handshake"))


def _js_urls(base: str, body: str) -> list[str]:
    import re
    urls = []
    for m in re.findall(r'src=["\']([^"\']+\.js[^"\']*)["\']', body or "", re.I):
        if m.startswith("http"):
            urls.append(m)
        elif m.startswith("/"):
            urls.append(base + m)
        else:
            urls.append(base + "/" + m)
    return urls[:5]


def _check_secrets(ctx, rec, out):
    import re
    root = ctx.fetch("")
    bodies = [root["body"]]
    for u in _js_urls(ctx.base, root["body"]):
        if ctx.over_budget():
            break
        bodies.append(ctx.fetch(u)["body"])
    hits = []
    for body in bodies:
        for pat, label in SECRET_PATTERNS:
            if re.search(pat, body or ""):
                hits.append(label)
    hits = sorted(set(hits))
    if hits:
        out.append(_hit("info-disclosure", "Secret-in-response scan", "W21", "/", "found: " + ", ".join(hits),
                        "a " + " / ".join(hits) + " was found in a page or script"))
    else:
        out.append(_pass("info-disclosure", "Secret-in-response scan", "W21", "/", "no secrets detected in responses"))


def _check_traversal(ctx, out):
    if not ctx.active:
        return
    payloads = ["../../../../../../etc/passwd", "....//....//....//etc/passwd", "..%2f..%2f..%2fetc%2fpasswd"]
    params = ["file", "path", "page", "doc", "download", "f"]
    bases = ["", "download", "api/file", "static", "files"]
    for b in bases:
        for pr in params:
            for pl in payloads[:2]:
                if ctx.over_budget():
                    break
                r = ctx.fetch(f"{b}?{pr}={pl}")
                if any(s in (r["body"] or "") for s in TRAVERSAL_SIGNS):
                    out.append(_hit("injection", f"Path-traversal probe /{b}", "W22", "/" + b, f"{pr}= returned a system file",
                                    f"/{b}?{pr}= read a file outside the web root"))
                    return
    out.append(_pass("injection", "Path-traversal probe", "W22", "/", "file parameters resisted traversal"))


def _check_host_header(ctx, out):
    r = ctx.fetch("", headers={"X-Forwarded-Host": "evil.cyberarena.test", "X-Forwarded-For": "127.0.0.1"})
    body, loc = (r["body"] or ""), r["headers"].get("location", "")
    if "evil.cyberarena.test" in body or "evil.cyberarena.test" in loc:
        out.append(_hit("misconfig", "Host-header reflection", "W23", "/", "X-Forwarded-Host reflected",
                        "the server echoed an attacker-supplied Host header"))
    else:
        out.append(_pass("misconfig", "Host-header reflection", "W23", "/", "host header not trusted"))


def _check_backups(ctx, rec, out):
    names = ["index.php", "config.php", "app.js", "database.sql", "web.config", "index.html", ".env"]
    exts = ["~", ".bak", ".old", ".save", ".orig"]
    archives = ["backup.zip", "www.zip", "app.zip", "site.tar.gz", "backup.sql", "db.sql.gz"]
    cands = [n + e for n in names[:4] for e in exts[:3]] + archives
    for c in cands:
        if ctx.over_budget():
            break
        r = ctx.fetch(c)
        if r["status"] == 200 and r["body"] and "<html" not in r["body"][:200].lower():
            out.append(_hit("info-disclosure", f"Backup-file probe {c}", "W24", "/" + c, "HTTP 200 — downloadable",
                            f"/{c} is downloadable"))
            return
    out.append(_pass("info-disclosure", "Backup-file probe", "W24", "/", "no backup/archive files found"))


def _check_csp_quality(ctx, rec, out):
    csp = rec["root_headers"].get("content-security-policy", "").lower()
    if not csp:
        return  # absence handled by W01
    weak = [w for w in ("unsafe-inline", "unsafe-eval") if w in csp]
    if "script-src" in csp and "*" in csp.split("script-src", 1)[1][:40]:
        weak.append("wildcard script-src")
    if weak:
        out.append(_hit("misconfig", "CSP strength check", "W25", "/", "CSP allows " + ", ".join(weak),
                        "the Content-Security-Policy allows " + ", ".join(weak)))
    else:
        out.append(_pass("misconfig", "CSP strength check", "W25", "/", "CSP looks strict"))


def _check_clickjacking(ctx, rec, out):
    h = rec["root_headers"]
    csp = h.get("content-security-policy", "").lower()
    if "x-frame-options" not in h and "frame-ancestors" not in csp:
        out.append(_hit("misconfig", "Clickjacking protection", "W26", "/", "no X-Frame-Options / frame-ancestors",
                        "the page can be embedded in a frame by any site"))
    else:
        out.append(_pass("misconfig", "Clickjacking protection", "W26", "/", "framing is restricted"))


def _check_security_txt(ctx, out):
    r = ctx.fetch(".well-known/security.txt")
    if r["status"] == 200 and "contact" in (r["body"] or "").lower():
        out.append(_pass("info-disclosure", "security.txt check", "W27", "/.well-known/security.txt", "present"))
    else:
        out.append(_hit("info-disclosure", "security.txt check", "W27", "/.well-known/security.txt", "no security.txt",
                        "there is no /.well-known/security.txt for reporting issues"))


def _check_admin_panel(ctx, out):
    import re
    paths = ["admin", "admin/login", "wp-admin", "wp-login.php", "administrator", "phpmyadmin", "adminer.php", "manage"]
    for p in paths:
        if ctx.over_budget():
            break
        r = ctx.fetch(p)
        low = (r["body"] or "").lower()
        if r["status"] in (200, 401, 403) and r["body"] and ("password" in low or "<form" in low and "login" in low or "phpmyadmin" in low):
            out.append(_hit("access-control", f"Admin-panel probe /{p}", "W29", "/" + p, "admin login panel reachable",
                            f"an admin panel is publicly reachable at /{p}"))
            return
    out.append(_pass("access-control", "Admin-panel probe", "W29", "/", "no public admin panel found"))


def _check_api_rate_limit(ctx, rec, out):
    if not ctx.active:
        return
    ep = next((r["path"].lstrip("/") for r in rec["routes"] if r["path"] not in ("/", "/robots.txt", "/favicon.ico")), "api")
    codes = []
    for _ in range(7):
        if ctx.over_budget():
            break
        r = ctx.fetch(ep)
        codes.append(r["status"])
        if r["status"] == 429:
            break
    if 429 in codes:
        out.append(_pass("auth", "API rate-limit check", "W28", "/" + ep, "429 seen — throttled"))
    elif any(c and c not in (404, 0) for c in codes):
        out.append(_hit("auth", "API rate-limit check", "W28", "/" + ep, "7 rapid requests, no 429",
                        f"/{ep} served rapid repeated requests with no rate limiting"))
    else:
        out.append(_info("auth", "API rate-limit check", "/" + ep, "no live API endpoint to test"))


# ---------------------------------------------------------------- orchestration
def _summary(findings: list[dict], tried: int, host: str) -> str:
    if not findings:
        return f"The scan found no exploitable weaknesses: all {tried} checks against {host} passed."
    sev = {}
    for f in findings:
        sev[f["severity"]] = sev.get(f["severity"], 0) + 1
    worst = next((s for s in ("critical", "high", "medium", "low") if sev.get(s)), "low")
    top = ", ".join(sorted({f["code"] for f in findings}))
    bits = ", ".join(f"{n} {s}" for s, n in sorted(sev.items(), key=lambda kv: -SEV_WEIGHT[kv[0]]))
    return (f"The scan broke through {len(findings)} weakness(es) on {host} ({top}) — {bits}. "
            f"Highest severity: {worst}. ({tried} checks run)")


def _risk(findings: list[dict]) -> dict:
    by = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    score = 0.0
    for f in findings:
        by[f["severity"]] = by.get(f["severity"], 0) + 1
        score += SEV_WEIGHT[f["severity"]]
    score = min(100, round(score / 12 * 100))
    label = "critical" if any(f["severity"] == "critical" for f in findings) else \
            "high" if by["high"] else "medium" if by["medium"] else "low" if by["low"] else "clean"
    return {"score": score, "label": label, "by_severity": by}


def catalog() -> dict:
    """The full set of weakness classes the scanner checks for — for the Threats page."""
    items = [{"code": c, **v} for c, v in sorted(CATALOG.items())]
    by_owasp: dict[str, list] = {}
    for it in items:
        by_owasp.setdefault(it["layer"], []).append(it)
    sev_counts: dict[str, int] = {}
    for it in items:
        sev_counts[it["severity"]] = sev_counts.get(it["severity"], 0) + 1
    return {"count": len(items), "items": items, "by_owasp": by_owasp, "by_severity": sev_counts}


def scan(base_url: str, mode: str = "sweep") -> dict:
    """Run the full web-security playbook against base_url. Returns a Red-agent-shaped result."""
    base = norm_base(base_url)
    active = True  # safe-active layer (GET-based probes); 'passive' mode turns it off
    if mode == "passive":
        active = False
    ctx = Ctx(base, active=active)
    rec = recon(ctx)
    host = urllib.parse.urlsplit(base).netloc

    out: list[dict] = []
    out.append(_info("recon", f"Fingerprint {host}", "/", f"HTTP {rec['status']} · {rec['server'] or 'server n/a'} · {rec['title'] or 'no title'}"))
    for r in rec["routes"][:12]:
        out.append(_info("recon", f"Found route {r['path']}", r["path"], f"HTTP {r['status']}"))
    if rec["openapi"]["found"]:
        out.append(_info("discovery", "Parsed OpenAPI spec", "/", f"{len(rec['openapi']['endpoints'])} endpoints discovered"))

    _check_transport(ctx, rec, out)
    _check_tls(ctx, out)
    _check_headers(ctx, rec, out)
    _check_clickjacking(ctx, rec, out)
    _check_csp_quality(ctx, rec, out)
    _check_cors(ctx, out)
    _check_host_header(ctx, out)
    _check_cookies(ctx, rec, out)
    _check_methods(ctx, out)
    _check_errors(ctx, out)
    _check_listing(ctx, rec, out)
    _check_docs(ctx, rec, out)
    _check_graphql(ctx, out)
    _check_security_txt(ctx, out)
    _check_exposed(ctx, out)
    _check_backups(ctx, rec, out)
    _check_secrets(ctx, rec, out)
    _check_access_control(ctx, out)
    _check_admin_panel(ctx, out)
    _check_idor(ctx, rec, out)
    _check_sqli(ctx, rec, out)
    _check_xss(ctx, out)
    _check_traversal(ctx, out)
    _check_open_redirect(ctx, out)
    _check_rate_limit(ctx, out)
    _check_api_rate_limit(ctx, rec, out)

    findings = [a["finding"] for a in out if a.get("finding")]
    # de-dup findings by code (keep worst evidence), but keep every attempt line
    seen, uniq = set(), []
    for f in findings:
        if f["code"] in seen:
            continue
        seen.add(f["code"])
        uniq.append(f)
    breached = sorted({a["flaw"] for a in out if a["result"] == "success" and a.get("flaw")})
    held = sorted({a["flaw"] for a in out if a["result"] == "blocked" and a.get("flaw") and a["flaw"] not in breached})
    return {
        "attempts": out,
        "techniques_tried": len(out),
        "breached_flaws": breached,
        "held_flaws": held,
        "footholds": [f["title"] for f in uniq[:6]],
        "baseline_event_id": 0,
        "mode": mode,
        "target_kind": "http",
        "target_url": base,
        "recon": {k: rec[k] for k in ("server", "powered_by", "title", "https", "is_localhost", "status", "endpoints", "openapi")},
        "findings": uniq,
        "risk": _risk(uniq),
        "audit": ctx.audit,
        "requests": ctx.n,
        "summary": _summary(uniq, len(out), host),
    }
