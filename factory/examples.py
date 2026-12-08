"""G6: execute every example in the specification against the reference implementation.

The model writes each example's "Expected" output by hand, so it can be wrong (a wrong option
name, a missing usage line, an off-by-one border). This gate runs each example in the task's
Docker image with the reference solution mounted and no stdin, then:

* if it runs cleanly, the Expected block is set to the real output (corrected when it differed);
* if it raises, and the expected text is an exception line, the Expected block is set to the
  real final exception line;
* if it cannot be checked (waits for input, prints nothing although output was expected, crashes
  where no exception was expected) it is dropped when other checked examples remain, and kept
  but counted as unverified otherwise.

A snippet that uses `click.testing.` without importing it gets `import click.testing` added.
No model calls: the result depends only on the reference code, so `--replay` stays byte-identical."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from .docker import run_container, tmpdir
from .models import Spec

_EXC_LINE = re.compile(r"^[A-Za-z_][\w.]*(Error|Exception|Abort|Exit|BadParameter|UsageError|MissingParameter|BadOptionUsage|NoSuchOption|Warning)\b.*$")
_MARK = "@@FACTORY_EXAMPLE_EXIT@@"


def normalise_code(code: str) -> str:
    code = code.strip("\n")
    if "click.testing." in code and not re.search(r"^\s*(import click\.testing|from click\.testing import)", code, re.M):
        code = "import click.testing\n" + code
    return code


def _last_exception_line(text: str) -> str:
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    for ln in reversed(lines):
        if _EXC_LINE.match(ln.strip()):
            return ln.strip()
    return lines[-1].strip() if lines else ""


def _is_exception_text(expected: str) -> bool:
    lines = [ln for ln in expected.strip().splitlines() if ln.strip()]
    return len(lines) == 1 and bool(_EXC_LINE.match(lines[0].strip()))


def judge(code_ran: bool, rc: int, output: str, expected: str) -> tuple[str, str]:
    """Return (status, new_expected). status: ok | corrected | unverified."""
    exp = expected.strip("\n")
    if not code_ran:
        return "unverified", exp
    out = output.strip("\n")
    if rc == 0:
        if not out.strip() and exp.strip():
            return "unverified", exp
        return ("ok" if out.strip() == exp.strip() else "corrected"), out
    if _is_exception_text(exp):
        last = _last_exception_line(out)
        if not last:
            return "unverified", exp
        return ("ok" if last == exp.strip() else "corrected"), last
    return "unverified", exp


def check(image: str, src: Path, src_target: str, workdir: str, spec: Spec, timeout: int = 300) -> dict:
    """Run all examples of `spec` in one container; return the corrected spec and a per-example record."""
    d = tmpdir("factory-examples-")
    codes = [normalise_code(ex.code) for ex in spec.examples]
    for i, code in enumerate(codes):
        (d / f"ex_{i}.py").write_text(code + "\n")
    cmd = "cd /tmp; export COLUMNS=80 TERM=dumb PYTHONHASHSEED=0; " + "; ".join(
        f"echo '{_MARK} start {i}'; timeout 20 python /ex/ex_{i}.py < /dev/null 2>&1; echo '{_MARK} rc {i} '$?"
        for i in range(len(codes))
    )
    p = run_container(image, cmd, mounts=[(d, "/ex", "ro"), (src, src_target, "ro")], timeout=timeout, workdir=workdir)
    shutil.rmtree(d, ignore_errors=True)
    outs: dict[int, tuple[int, str]] = {}
    for m in re.finditer(rf"{_MARK} start (\d+)\n(.*?){_MARK} rc \d+ (\d+)", p.out, re.S):
        outs[int(m.group(1))] = (int(m.group(3)), m.group(2))
    records, kept = [], []
    for i, ex in enumerate(spec.examples):
        rc, out = outs.get(i, (-1, ""))
        ran = i in outs and rc != 124
        status, new_expected = judge(ran, rc, out, ex.expected)
        records.append({"title": ex.title, "status": status, "rc": rc,
                        "import_added": codes[i] != ex.code.strip("\n")})
        kept.append(ex.model_copy(update={"code": codes[i], "expected": new_expected}))
    verified = [k for k, r in zip(kept, records) if r["status"] != "unverified"]
    dropped = 0
    if verified and len(verified) < len(kept):
        dropped = len(kept) - len(verified)
        for r in records:
            if r["status"] == "unverified":
                r["status"] = "dropped"
        kept = verified
    summary = {
        "checked": len(records),
        "ok": sum(r["status"] == "ok" for r in records),
        "corrected": sum(r["status"] == "corrected" for r in records),
        "dropped": dropped,
        "unverified": sum(r["status"] == "unverified" for r in records),
    }
    return {"spec": spec.model_copy(update={"examples": kept}), "examples": records, "summary": summary}
