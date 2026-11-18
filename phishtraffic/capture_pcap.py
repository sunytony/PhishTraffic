"""Run a bounded packet capture on an explicitly selected interface."""

from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path


def build_command(
    backend: str,
    executable: str,
    interface: str,
    output: Path,
    duration: int,
    capture_filter: str | None,
) -> list[str]:
    if backend == "dumpcap":
        command = [
            executable,
            "-i",
            interface,
            "-a",
            f"duration:{duration}",
            "-w",
            str(output),
        ]
        if capture_filter:
            command.extend(["-f", capture_filter])
        return command
    if backend == "tcpdump":
        command = [
            executable,
            "-i",
            interface,
            "-G",
            str(duration),
            "-W",
            "1",
            "-w",
            str(output),
        ]
        if capture_filter:
            command.append(capture_filter)
        return command
    raise ValueError(f"unsupported capture backend: {backend}")


def capture(
    interface: str,
    output: Path,
    duration: int,
    capture_filter: str | None = None,
    backend: str = "auto",
) -> None:
    if duration <= 0:
        raise ValueError("duration must be positive")
    if output.exists():
        raise FileExistsError(f"output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)

    candidates = (
        ("dumpcap", shutil.which("dumpcap")),
        ("tcpdump", shutil.which("tcpdump")),
    )
    if backend == "auto":
        selected = next(
            (
                (name, executable)
                for name, executable in candidates
                if executable
            ),
            None,
        )
        if selected is None:
            raise FileNotFoundError("dumpcap or tcpdump is required")
        backend, executable = selected
    else:
        executable = shutil.which(backend)
        if not executable:
            raise FileNotFoundError(f"{backend} is not installed")

    command = build_command(
        backend,
        executable,
        interface,
        output,
        duration,
        capture_filter,
    )
    subprocess.run(
        command,
        check=True,
        timeout=duration + 30,
    )
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError("capture completed without a non-empty output file")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interface", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--duration", type=int, default=15)
    parser.add_argument("--capture-filter")
    parser.add_argument(
        "--backend",
        choices=("auto", "dumpcap", "tcpdump"),
        default="auto",
    )
    args = parser.parse_args()
    capture(
        interface=args.interface,
        output=args.output,
        duration=args.duration,
        capture_filter=args.capture_filter,
        backend=args.backend,
    )


if __name__ == "__main__":
    main()

