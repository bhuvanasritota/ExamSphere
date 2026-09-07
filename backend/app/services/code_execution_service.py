"""
Executes student-submitted code against test cases.

**Security note / MVP scope:** this uses OS-level resource limits
(`RLIMIT_CPU`, `RLIMIT_AS`, `RLIMIT_NPROC`) plus a hard wall-clock timeout on
a subprocess -- it does NOT provide strong sandboxing (no container, no
seccomp/gVisor/Firecracker, no filesystem or network isolation). This is
adequate for a portfolio/demo deployment running trusted-ish exam
submissions, but it is not safe to expose to fully adversarial/anonymous
input in a multi-tenant production system. The documented upgrade path
(and the natural next phase, once RabbitMQ/Celery workers are introduced)
is to run each submission in an ephemeral, network-disabled Docker
container (or gVisor/Firecracker microVM) dispatched by a Celery worker,
so a compromised submission can't affect the host or other tenants.

Only Python is supported in this MVP. The submission schema's `language`
field already anticipates more languages; adding one is a matter of adding
an entry to `RUNNERS` below plus (in the hardened version) its own
container image.
"""
import resource
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

MEMORY_LIMIT_BYTES = 256 * 1024 * 1024  # 256 MB
MAX_OUTPUT_CHARS = 20_000


@dataclass
class ExecutionResult:
    stdout: str
    stderr: str
    timed_out: bool
    execution_time: float
    exit_code: int | None


def _limit_resources(cpu_seconds: int) -> None:
    """Runs in the child process (POSIX only) right before exec."""
    resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY_LIMIT_BYTES, MEMORY_LIMIT_BYTES))
    resource.setrlimit(resource.RLIMIT_NPROC, (1, 1))


def _run_python(source_code: str, stdin_input: str, timeout_seconds: float) -> ExecutionResult:
    with tempfile.TemporaryDirectory() as tmp_dir:
        script_path = Path(tmp_dir) / "submission.py"
        script_path.write_text(source_code)

        start = time.monotonic()
        try:
            proc = subprocess.run(
                [sys.executable, str(script_path)],
                input=stdin_input,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                preexec_fn=lambda: _limit_resources(int(timeout_seconds) + 1),
            )
            elapsed = time.monotonic() - start
            return ExecutionResult(
                stdout=proc.stdout[:MAX_OUTPUT_CHARS],
                stderr=proc.stderr[:MAX_OUTPUT_CHARS],
                timed_out=False,
                execution_time=elapsed,
                exit_code=proc.returncode,
            )
        except subprocess.TimeoutExpired as exc:
            elapsed = time.monotonic() - start
            stdout_bytes = exc.stdout if isinstance(exc.stdout, str) else ""
            stderr_bytes = exc.stderr if isinstance(exc.stderr, str) else ""
            return ExecutionResult(
                stdout=stdout_bytes[:MAX_OUTPUT_CHARS],
                stderr=stderr_bytes[:MAX_OUTPUT_CHARS],
                timed_out=True,
                execution_time=elapsed,
                exit_code=None,
            )


RUNNERS = {
    "python": _run_python,
    "python3": _run_python,
}


def run_against_test_case(language: str, source_code: str, test_input: str, timeout_seconds: float) -> ExecutionResult:
    runner = RUNNERS.get(language.lower())
    if runner is None:
        raise ValueError(
            f"Unsupported language '{language}'. Supported in this MVP: {sorted(RUNNERS.keys())}. "
            f"Add a container image + RUNNERS entry to support more languages."
        )
    return runner(source_code, test_input, timeout_seconds)


def outputs_match(actual: str, expected: str) -> bool:
    """Whitespace-tolerant comparison: trailing newlines/spaces on each line
    shouldn't fail an otherwise-correct submission."""

    def normalize(s: str) -> str:
        return "\n".join(line.rstrip() for line in s.strip().splitlines())

    return normalize(actual) == normalize(expected)
