#!/usr/bin/env python3
"""Build the package and use the wheel as a user would, outside the checkout."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "podcast_creator"

# What `podcast-creator init` writes, and the file of the package it copies.
INIT_FILES = {
    "prompts/podcast/outline.jinja": "prompts/podcast/outline.jinja",
    "prompts/podcast/transcript.jinja": "prompts/podcast/transcript.jinja",
    "speakers_config.json": "speakers_config.json",
    "episodes_config.json": "episodes_config.json",
    "example_usage.py": "examples/example_usage.py",
}

# Runs with the installed wheel, from an empty folder, so only packaged files can answer.
SMOKE = """
import importlib.metadata as metadata
import podcast_creator as pc
print(pc.__file__)
assert pc.__version__ == metadata.version("podcast-creator")
for name in pc.__all__:
    getattr(pc, name)
assert pc.load_speaker_config("ai_researchers").speakers
assert pc.load_episode_config("tech_discussion").speaker_config
# The bundled profiles use OpenAI Realtime voices, whose MP3 needs the mp3 extra of Esperanto.
from esperanto.providers.tts.openai_realtime import encode_pcm
assert encode_pcm(b"\\x00\\x00" * 240, "mp3")
"""


# A PYTHONPATH that points at the checkout would hide a file missing from the wheel.
ENV = {name: value for name, value in os.environ.items() if name != "PYTHONPATH"}


def run(command: list[str | Path], cwd: Path) -> str:
    print("+", *command, flush=True)
    result = subprocess.run(
        [str(part) for part in command],
        cwd=cwd,
        env=ENV,
        text=True,
        stdout=subprocess.PIPE,
    )
    print(result.stdout, end="", flush=True)
    result.check_returncode()
    return result.stdout


def check_contents(wheel: Path) -> None:
    names = zipfile.ZipFile(wheel).namelist()
    duplicates = sorted({name for name in names if names.count(name) > 1})
    if duplicates:
        raise SystemExit(f"duplicate files in the wheel: {duplicates}")
    tracked = subprocess.run(
        ["git", "ls-files", "src/podcast_creator"],
        cwd=ROOT,
        text=True,
        check=True,
        capture_output=True,
    ).stdout.splitlines()
    missing = sorted({path.removeprefix("src/") for path in tracked} - set(names))
    if missing:
        raise SystemExit(f"files missing from the wheel: {missing}")


def check_install(wheel: Path, work: Path) -> None:
    run(["uv", "venv", "--quiet", "--python", sys.executable, work / "env"], work)
    windows = sys.platform == "win32"
    bin_dir = work / "env" / ("Scripts" if windows else "bin")
    suffix = ".exe" if windows else ""
    python = bin_dir / f"python{suffix}"
    run(["uv", "pip", "install", "--quiet", "--python", python, wheel], work)

    empty = work / "empty"
    empty.mkdir()
    origin = run([python, "-I", "-c", SMOKE], empty).splitlines()[0]
    if not Path(origin).is_relative_to(work):
        raise SystemExit(f"the import came from {origin}, not from the wheel")

    cli = bin_dir / f"podcast-creator{suffix}"
    version = wheel.name.split("-")[1]
    if version not in run([cli, "--version"], empty):
        raise SystemExit(f"podcast-creator --version does not answer {version}")
    project = work / "project"
    run([cli, "init", "--output-dir", project], empty)
    for name, source in INIT_FILES.items():
        written = (project / name).read_text(encoding="utf-8")
        if written != (PACKAGE / "resources" / source).read_text(encoding="utf-8"):
            raise SystemExit(f"init wrote a {name} that differs from the package's")


def main() -> None:
    work = Path(tempfile.mkdtemp(prefix="podcast-creator-package-"))
    try:
        run(["uv", "build", "--quiet", "--out-dir", work / "dist"], ROOT)
        for file in sorted((work / "dist").glob("podcast_creator-*")):
            print(f"sha256:{hashlib.sha256(file.read_bytes()).hexdigest()}  {file.name}")
        wheel = next((work / "dist").glob("*.whl"))
        check_contents(wheel)
        check_install(wheel, work)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print("package check passed")


if __name__ == "__main__":
    main()
