"""Thin subprocess wrappers around docker, git and harbor. Generated code only ever runs inside
containers started here (network disabled), never on the host."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Proc:
    rc: int
    out: str
    err: str


def sh(cmd: list[str], cwd: str | Path | None = None, timeout: int = 1800, env: dict | None = None, input: str | None = None) -> Proc:
    full_env = dict(os.environ)
    if env:
        full_env.update(env)
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=full_env, input=input)
    return Proc(p.returncode, p.stdout, p.stderr)


def must(cmd: list[str], **kw) -> str:
    p = sh(cmd, **kw)
    if p.rc != 0:
        raise RuntimeError(f"command failed ({p.rc}): {' '.join(cmd)}\n{p.err[-3000:]}\n{p.out[-2000:]}")
    return p.out


def image_exists(tag: str) -> bool:
    return sh(["docker", "image", "inspect", tag]).rc == 0


def build_image(tag: str, context: Path, dockerfile_text: str | None = None, force: bool = False) -> None:
    if image_exists(tag) and not force:
        return
    context = Path(context)
    if dockerfile_text is not None:
        (context / "Dockerfile").write_text(dockerfile_text)
    must(["docker", "build", "-q", "-t", tag, str(context)], timeout=3600)


def run_container(
    image: str,
    command: str,
    mounts: list[tuple[str | Path, str, str]] | None = None,
    timeout: int = 1200,
    network: bool = False,
    workdir: str | None = None,
) -> Proc:
    """Run `command` with bash in a throwaway container. mounts: (host, container, 'ro'|'rw')."""
    name = f"factory-{uuid.uuid4().hex[:10]}"
    cmd = ["docker", "run", "--rm", "--name", name]
    if not network:
        cmd += ["--network", "none"]
    if workdir:
        cmd += ["-w", workdir]
    for host, cont, mode in mounts or []:
        cmd += ["-v", f"{Path(host).resolve()}:{cont}:{mode}"]
    cmd += [image, "bash", "-lc", command]
    try:
        return sh(cmd, timeout=timeout)
    except subprocess.TimeoutExpired:
        sh(["docker", "rm", "-f", name])
        return Proc(124, "", "timeout")


def harbor_run(task_dir: Path, agent: str, out_dir: Path, harbor_bin: str = "harbor", timeout: int = 2400) -> dict:
    """Run the judges' exact command and return {'reward': float|None, 'job_dir': str, 'rc': int}."""
    out_dir.mkdir(parents=True, exist_ok=True)
    before = set(p.name for p in out_dir.iterdir())
    cmd = [harbor_bin, "run", "-p", str(task_dir), "-a", agent, "-k", "1", "-o", str(out_dir), "--no-delete", "-y"]
    p = sh(cmd, timeout=timeout)
    new = sorted(p_.name for p_ in out_dir.iterdir() if p_.name not in before and p_.is_dir())
    job_dir = out_dir / new[-1] if new else None
    reward = None
    exception = None
    if job_dir:
        for res in sorted(job_dir.glob("*/result.json")):
            try:
                d = json.loads(res.read_text())
                reward = ((d.get("verifier_result") or {}).get("rewards") or {}).get("reward")
                exception = d.get("exception_info")
            except Exception:
                pass
    if exception:
        (out_dir / "exception.json").write_text(json.dumps(exception, indent=1, default=str))
    (out_dir / "last_command.txt").write_text(" ".join(cmd) + f"\nrc={p.rc}\n" + p.out[-4000:] + "\n" + p.err[-4000:])
    return {"reward": reward, "job_dir": str(job_dir) if job_dir else None, "rc": p.rc}


def harbor_lint(task_dir: Path, harbor_bin: str = "harbor") -> list[dict]:
    p = sh([harbor_bin, "lint", "--json", str(task_dir)])
    try:
        return json.loads(p.out or "[]")
    except json.JSONDecodeError:
        return [{"rule": "lint-crash", "message": (p.out + p.err)[-1000:]}]


def tmpdir(prefix: str = "factory-") -> Path:
    return Path(tempfile.mkdtemp(prefix=prefix))
