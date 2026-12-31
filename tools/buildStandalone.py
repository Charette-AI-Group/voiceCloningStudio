r"""Build the standalone Voice Cloning Studio folder bundle and portable zip.

    .venv\Scripts\python.exe tools\buildStandalone.py

Output:
    dist\VoiceCloningStudio\VoiceCloningStudio.exe
    dist\VoiceCloningStudio-<version>-windows-portable.zip

The same spec is used by the GitHub Actions build, so a local build and a
CI build produce the same thing.
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

projectRoot = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(projectRoot / "src"))

specFile = projectRoot / "voiceCloningStudio.spec"
distDir = projectRoot / "dist"
buildDir = projectRoot / "build"
bundleDir = distDir / "VoiceCloningStudio"
bundleExe = bundleDir / "VoiceCloningStudio.exe"
selfTestTimeoutSeconds = 180.0


def appVersion() -> str:
    from voiceCloningStudio import appConfig

    return appConfig.appVersion


def selfTestBundle() -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "selftest.txt"
        completed = subprocess.run(
            [str(bundleExe), "--selftest", str(report)],
            timeout=selfTestTimeoutSeconds,
        )
        if not report.is_file():
            print(f"\n{bundleExe} wrote no self-test report.", file=sys.stderr)
            return False
        text = report.read_text(encoding="utf-8")
    print(text)
    if completed.returncode != 0:
        print(f"\nThe bundle failed its self-test (code {completed.returncode}).", file=sys.stderr)
        return False
    return True


def createPortableZip(version: str) -> Path:
    archive = distDir / f"VoiceCloningStudio-{version}-windows-portable.zip"
    if archive.exists():
        archive.unlink()
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for item in sorted(bundleDir.rglob("*")):
            if item.is_file():
                arcname = Path("VoiceCloningStudio") / item.relative_to(bundleDir)
                zf.write(item, arcname)
    return archive


def main() -> int:
    if sys.platform != "win32":
        print("Voice Cloning Studio standalone builds target Windows.", file=sys.stderr)
        return 1
    if not specFile.exists():
        print(f"Missing {specFile}", file=sys.stderr)
        return 1

    if importlib.util.find_spec("PyInstaller") is None:
        print(
            "PyInstaller is not installed in this environment.\n"
            'Install the build tools:  python -m pip install -e ".[dev,build]"',
            file=sys.stderr,
        )
        return 1

    for folder in (buildDir, bundleDir):
        if folder.exists():
            shutil.rmtree(folder, ignore_errors=True)

    print("Building folder bundle - this takes several minutes ...")
    result = subprocess.run(
        [sys.executable, "-m", "PyInstaller", str(specFile), "--noconfirm", "--clean"],
        cwd=str(projectRoot),
    )
    if result.returncode != 0:
        print("PyInstaller failed.", file=sys.stderr)
        return result.returncode

    if not bundleExe.exists():
        print(f"Build reported success but {bundleExe} is missing.", file=sys.stderr)
        return 1

    if not selfTestBundle():
        return 1

    version = appVersion()
    print("Packaging portable zip ...")
    archive = createPortableZip(version)
    sizeMb = archive.stat().st_size / (1024 * 1024)
    print(f"\nBuilt {archive} ({sizeMb:.1f} MB)")
    print("Unzip it anywhere and run VoiceCloningStudio.exe - no Python or venv needed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
