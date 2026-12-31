# PyInstaller build configuration for Voice Cloning Studio - Windows only.
#
#     python -m PyInstaller voiceCloningStudio.spec --noconfirm
#         -> dist/VoiceCloningStudio/VoiceCloningStudio.exe (folder bundle)
#
# Both the portable zip (tools/buildStandalone.py) and the Windows installer
# (tools/buildInstaller.py) package this same folder bundle. A one-file exe
# would unpack PyTorch and Coqui XTTS (~1 GB) to a temp folder on every launch,
# which makes startup slow and unreliable; a folder bundle starts immediately.
#
# Models are downloaded on first use into Documents\Voice Cloning Studio\Models
# and are never bundled here. Extra voice models (Chatterbox, F5-TTS, Zonos,
# OpenVoice V2) install on demand from the Generate tab into a user-writable
# folder under %LOCALAPPDATA%\Voice Cloning Studio\engines using the bundled
# uv.exe and worker scripts.

import shutil
import sys
from pathlib import Path

from PyInstaller.utils.hooks import (
    collect_data_files,
    collect_dynamic_libs,
    collect_submodules,
    copy_metadata,
)

appIcon = "src/voiceCloningStudio/resources/voiceCloningStudio.ico"

datas = [
    ("src/voiceCloningStudio/resources", "resources"),
    ("docs/manual", "docs/manual"),
    ("engines/common/workerProtocol.py", "engines/common"),
    ("engines/chatterbox/worker.py", "engines/chatterbox"),
    ("engines/f5tts/worker.py", "engines/f5tts"),
    ("engines/openvoice/worker.py", "engines/openvoice"),
    ("engines/xttsGpu/worker.py", "engines/xttsGpu"),
    ("engines/zonos/worker.py", "engines/zonos"),
]

binaries = []

# Bundle uv.exe so the installed app can install extra voice models from the
# Generate tab without requiring a separate Python or uv installation.
uvCandidate = Path(sys.executable).parent / "uv.exe"
if not uvCandidate.is_file():
    uvCandidate = Path(sys.executable).parent / "Scripts" / "uv.exe"
if not uvCandidate.is_file():
    foundUv = shutil.which("uv")
    if foundUv:
        uvCandidate = Path(foundUv)
if uvCandidate.is_file():
    binaries.append((str(uvCandidate), "."))

# Package data, native audio libraries, and metadata needed by XTTS v2,
# transformers, soundfile, and sounddevice at runtime.
for package in ("TTS", "trainer", "soundfile", "sounddevice", "_soundfile_data", "_sounddevice_data"):
    try:
        datas += collect_data_files(package)
    except Exception:
        pass
    try:
        binaries += collect_dynamic_libs(package)
    except Exception:
        pass

for distName in (
    "coqui-tts",
    "torch",
    "torchaudio",
    "torchcodec",
    "transformers",
    "huggingface-hub",
    "safetensors",
    "tokenizers",
    "numpy",
    "scipy",
    "soundfile",
    "sounddevice",
    "tqdm",
    "regex",
    "requests",
    "packaging",
    "filelock",
):
    try:
        datas += copy_metadata(distName)
    except Exception:
        pass

hiddenImports = [
    "soundfile",
    "sounddevice",
    "torch",
    "torchaudio",
    "TTS",
    "TTS.api",
    "TTS.tts.models.xtts",
    "TTS.tts.configs.xtts_config",
    "transformers",
    "huggingface_hub",
    "safetensors",
    "tokenizers",
    "scipy.signal",
    "scipy.io.wavfile",
]

for pkg in ("TTS.tts.models.xtts", "TTS.tts.layers.xtts", "TTS.tts.configs"):
    try:
        hiddenImports += collect_submodules(pkg)
    except Exception:
        pass

# Qt and Python ship far more than this app uses.
excludedModules = [
    "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtQuick3D",
    "PySide6.QtQuickWidgets", "PySide6.Qt3DCore", "PySide6.Qt3DRender",
    "PySide6.QtMultimedia", "PySide6.QtMultimediaWidgets", "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets", "PySide6.QtWebChannel", "PySide6.QtSql",
    "PySide6.QtCharts", "PySide6.QtDataVisualization", "PySide6.QtPdf",
    "PySide6.QtPdfWidgets", "PySide6.QtOpenGL", "PySide6.QtOpenGLWidgets",
    "PySide6.QtSerialPort", "PySide6.QtBluetooth", "PySide6.QtPositioning",
    "PySide6.QtSensors", "PySide6.QtDesigner", "PySide6.QtHelp",
    "PySide6.QtUiTools", "PySide6.QtSvgWidgets",
    "PyQt5", "PyQt6", "PySide2",
    "tkinter",
    "matplotlib", "tensorboard", "IPython", "jupyter", "pytest",
]

a = Analysis(
    ["src/voiceCloningStudio/main.py"],
    pathex=["src"],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenImports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludedModules,
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="VoiceCloningStudio",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    console=False,
    icon=appIcon,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="VoiceCloningStudio",
)
