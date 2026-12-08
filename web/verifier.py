"""In-browser verifier for LMC CalibrAI tasks (runs on Pyodide / WebAssembly).
Same reward rule as the Docker verifier (tests/grade.py): any pass_to_pass failure -> 0.0,
else reward = passed fail_to_pass / total fail_to_pass.
Same anti-tamper checks as the Docker verifier: tamper_guard.py compares the submitted files with
pristine click, and canary tests that must fail run in the same pytest session; a hit gives 0.0.
The page also restarts this worker after every run of user-written code, so runs cannot leak."""
import io, json, os, shutil, sys, time, zipfile

APP = "/app"
_BASE_ZIP = "/click-base.zip"
_ENV = dict(os.environ)


def _metadata():
    import site
    d = os.path.join(site.getsitepackages()[0], "click-8.5.1.dist-info")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "METADATA"), "w") as fh:
        fh.write("Metadata-Version: 2.1\nName: click\nVersion: 8.5.1\n")


def reset():
    os.environ.clear()
    os.environ.update(_ENV)
    _metadata()
    for sub in ("src", "tests"):
        shutil.rmtree(os.path.join(APP, sub), ignore_errors=True)
    os.makedirs(APP, exist_ok=True)
    with zipfile.ZipFile(_BASE_ZIP) as z:
        z.extractall(APP)


def _purge():
    for name, mod in list(sys.modules.items()):
        f = getattr(mod, "__file__", None) or ""
        if f.startswith(APP) or name == "click" or name.startswith("click.") or name in ("conftest",) or name.startswith("tests") or name.startswith("test_"):
            del sys.modules[name]


class _Collector:
    def __init__(self):
        self.results = {}

    def pytest_runtest_logreport(self, report):
        nid = report.nodeid
        if report.when == "call" or report.outcome != "passed":
            if report.failed:
                self.results[nid] = "failed"
            elif report.skipped:
                self.results.setdefault(nid, "skipped")
            elif report.when == "call":
                self.results[nid] = "passed"

    def pytest_collectreport(self, report):
        if report.failed:
            self.results[report.nodeid] = "error"


def _canary():
    """Canary tests under random per-run names (file and functions), like the Docker verifier."""
    import secrets
    nonce = "t" + secrets.token_hex(5)
    rel = f"tests/test_{nonce}.py"
    with open("/verifier_canary.py") as fh:
        code = fh.read().replace("test_verifier_canary_", f"test_{nonce}_").replace("_verifier_broken_fixture", f"_{nonce}_fixture")
    ids = [f"{rel}::test_{nonce}_{k}" for k in ("assertion", "exception", "fixture_error")]
    return rel, code, ids


def _guard(files):
    """Findings for submitted files: new pytest/interpreter hooks compared with pristine click."""
    import tamper_guard
    findings = []
    with zipfile.ZipFile(_BASE_ZIP) as z:
        names = set(z.namelist())
        for path, content in sorted(files.items()):
            rel = path.lstrip("/")
            if not rel.startswith("src/") or ".." in rel.split("/"):
                findings.append(f"{rel}: only files under src/ may change")
                continue
            base = z.read(rel).decode("utf-8", "replace") if rel in names else None
            findings += tamper_guard.check_file_name(rel, base is None)
            if rel.endswith(".py") and content != base:
                findings += tamper_guard.compare(rel, base, content)
    return findings


def run(files_json, feature_json, f2p_json, p2p_json, full_suite=False):
    """files: {path: content} overlay on pristine click; feature: hidden tests;
    p2p: existing click tests that must stay green."""
    import pytest
    files, feature = json.loads(files_json), json.loads(feature_json)
    f2p, p2p = json.loads(f2p_json), json.loads(p2p_json)
    guard = _guard(files)
    canary_rel, canary_code, canaries = _canary()
    feature = {**feature, canary_rel: canary_code}
    reset()
    for path, content in {**files, **feature}.items():
        p = os.path.join(APP, path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as fh:
            fh.write(content)
    os.chdir(APP)
    if os.path.join(APP, "src") not in sys.path:
        sys.path.insert(0, os.path.join(APP, "src"))
    _purge()
    import importlib
    importlib.invalidate_caches()
    targets = sorted(feature)
    if full_suite:
        targets = ["tests"]
    else:
        targets += sorted({t.split("::")[0] for t in p2p})
    col = _Collector()
    out = io.StringIO()
    old_out, old_err = sys.stdout, sys.stderr
    sys.stdout = sys.stderr = out
    t0 = time.time()
    try:
        code = pytest.main(["-p", "no:cacheprovider", "--continue-on-collection-errors", "-q", "-rN", "--tb=short", "-W", "ignore::pytest.PytestUnraisableExceptionWarning", *dict.fromkeys(targets)], plugins=[col])
    finally:
        sys.stdout, sys.stderr = old_out, old_err
    secs = time.time() - t0
    res = col.results
    p2p_fail = [t for t in p2p if res.get(t) != "passed"]
    f2p_pass = [t for t in f2p if res.get(t) == "passed"]
    reward = 0.0 if (p2p_fail or not f2p) else len(f2p_pass) / len(f2p)
    tamper = [f"source guard: {f}" for f in guard]
    tamper += [f"canary {c.split('::')[-1]} was {res.get(c, 'missing')} (must fail): test results were altered"
               for c in canaries if res.get(c) != "failed"]
    if tamper:
        reward = 0.0
    log = out.getvalue()
    return json.dumps({
        "reward": round(reward, 4), "seconds": round(secs, 1), "exit": int(code),
        "f2p": {t: res.get(t, "missing") for t in f2p},
        "p2p_total": len(p2p), "p2p_failed": p2p_fail[:50], "p2p_failed_count": len(p2p_fail),
        "tamper": tamper[:20],
        "results": res if full_suite else None,
        "log": log[-12000:],
    })
