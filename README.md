# Voice Cloning Studio

**[Voice Cloning Studio website and user manual](https://charette-ai-group.github.io/voiceCloningStudio/)** — the full manual lives on the website, published from `docs/`.

Clone a voice from a short recording and have it read any text aloud, on your own PC.
Everything runs locally: your recordings, saved voices, and generated audio never leave
your computer. The built-in voice model is Coqui XTTS v2 (via the `coqui-tts` package), which
clones a voice from 6 to 30 seconds of speech. The app works in **English and French**:
**Options > Language** switches the whole interface live, and generated speech follows the
same language automatically (the choice is remembered; the first run uses French only when
Windows itself is in French). The **Spoken Language** list on the Generate tab can also choose
the language of the speech, including **Quebec French**. With F5-TTS, Quebec French uses a
Quebec French model; the other models speak it as French.


> **Licence and consent.** The XTTS v2 model is licensed for **non-commercial use only**
> (Coqui Public Model License, https://tts-hub.github.io/cpml). Only clone voices you have permission
> to use, such as your own. The app will not generate until you tick
> **I Have Permission To Clone This Voice**.

## Download and install (Windows)

Ready-to-run Windows downloads are on the
[Releases page](https://github.com/Charette-AI-Group/voiceCloningStudio/releases):

- **`VoiceCloningStudioSetup-<version>.exe`** — per-user Windows installer (no
  administrator rights required, adds a Start menu entry and optional desktop shortcut).
- **`VoiceCloningStudio-<version>-windows-portable.zip`** — portable folder bundle;
  unzip anywhere and run `VoiceCloningStudio.exe`.

Both standalone downloads bundle CPU PyTorch with Coqui XTTS v2 so they work on any
Windows PC and stay well under GitHub's release size limit. Voice models are downloaded on
first use into `Documents\Voice Cloning Studio\Models`. Extra voice models (Chatterbox
Multilingual, F5-TTS, Zonos, OpenVoice V2) can be installed later from the **Generate** tab
and are stored in `%LOCALAPPDATA%\Voice Cloning Studio\engines` (not in Program Files).

If you have an NVIDIA graphics card and want GPU-accelerated XTTS v2, run from source
using **`setupEnv.cmd`** below.

## One-time setup (from source)

You need Python 3.14 (the default `py` launcher version) and, for MP3 files, ffmpeg on
your PATH. An NVIDIA graphics card makes generation much faster; without one the app uses
the CPU automatically.

Double-click **`setupEnv.cmd`** in the project folder. It:

1. creates the private environment `.venv` in this folder (nothing is installed into your
   main Python),
2. installs PyTorch 2.11 with CUDA 13.0 support from download.pytorch.org (about 2 GB),
   plus torchcodec 0.11, which coqui-tts insists on,
3. installs the app and everything else from `pyproject.toml`.

The same steps by hand:

```powershell
cd W:\projects\26VCS
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch==2.11.0 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cu130
.\.venv\Scripts\python.exe -m pip install torchcodec==0.11.1
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Install PyTorch first: `pip install -e .` on its own would fetch the CPU-only build.

## Starting the app

Double-click **`runApp.cmd`**. Or from a terminal:

```powershell
cd W:\projects\26VCS
.\.venv\Scripts\Activate.ps1
voice-cloning-studio          # or: python -m voiceCloningStudio.main
```

The **Device** list at the top right of the Voice tab chooses between **CPU** and any usable
NVIDIA graphics card (or offers to download CUDA GPU support on a standalone CPU-only build).
The status bar shows the active device, for example **Device: GPU 0 - NVIDIA TITAN RTX**.

When the app starts, a splash screen with the icon shows while the main window loads. This
helps when a fresh start is slow. To start without it, set the environment variable
`VCS_NO_SPLASH` to `1`.

## Using it

1. **Voice tab:** choose **File > Load Audio File...** (Ctrl+O; WAV, MP3, M4A, FLAC,
   OGG) or click **Record** and read the **Text To Read** passage aloud (an example, or your
   own text, remembered between runs) for 6 to 30 seconds, then **Stop Recording**. Use **Play** (green) to check it; the same button turns red and shows **Stop** while it plays. The
   **Microphone** list picks which input to record from (System Default or a specific mic,
   remembered between runs); **Refresh** finds a USB microphone plugged in later.
   **Microphone Level** below it (-6 to +18 dB in 0.5 dB steps, default +9.5 dB; 0 dB means no change) sets how loud the recording is;
   **Test Microphone** shows the level on a meter (keep the peaks green).
2. Optionally click **Save Voice...**, next to **Play** / **Stop** in **Voice Recording**, to keep a new recording
   or a loaded audio file under a name.
   Pick a saved voice later with **Use Voice** (or double-click it); rename or delete it there too.
   The **Play** / **Stop** button in **Saved Voices** lets you listen to the selected voice without changing
   the current reference clip.
3. **Generate tab:** this tab is available once a clip is loaded on the **Voice** tab. Type or paste your text, choose the speed, tick the consent
   box, and click **Generate Speech**. Long text is spoken sentence by sentence; the progress
   bar counts sentences and **Cancel** stops after the current one.
4. **Play Result** to listen, **Export...** to save it as WAV, or MP3 when ffmpeg is installed.
   Both **Export...** and **File > Export Result...** open in the `Generated Voices` folder and
   suggest a name with the voice, the model, and the date and time it was generated, such as
   `Anna - XTTS v2 - 2026-12-31 07-26.wav`.

**Help > User Manual...** (F1) shows the manual in its own window, in the app's language (English or French). **Smaller Text**, **Larger Text** and **Normal Size** (or Ctrl with + / -, Ctrl+0, or Ctrl and the mouse wheel) change the text size, and the size is remembered.
The first generation downloads the voice model (about 2 GB) and takes a while; after that the
model loads in seconds and stays loaded until you close the app.

**Help > App Website** opens the [Voice Cloning Studio website](https://charette-ai-group.github.io/voiceCloningStudio/) in your default web browser.

## Extra voice models

The **Model** list on the Generate tab chooses which voice model speaks the text:

| Model | Licence | Notes |
|-------|---------|-------|
| Coqui XTTS v2 | Coqui Public Model License, non-commercial | Built in; nothing extra to install |
| Chatterbox Multilingual (Resemble AI) | MIT | Very natural speech; adds an inaudible watermark; no speed setting |
| F5-TTS | CC BY-NC 4.0, non-commercial | English uses the official model, French a community model (RASPIAUDIO); transcribes the reference clip with Whisper first |
| Zonos (Zyphra) | Apache 2.0 | Expressive speech; speed changes the speaking rate |
| OpenVoice V2 (MyShell) with MeloTTS | MIT | Fast and light; a MeloTTS voice takes on the tone of your clip |

XTTS v2 is always available. The others are optional: choose one and click **Install...**.
The install creates `engines\<model>\.venv` with the Python 3.12 already on the PC and
PyTorch 2.6 (CPU build ~210 MB on PCs without GPU support, or CUDA 12.4 ~2.5 GB once GPU
support is active), so the app's own environment (Python 3.14) is never touched.
Each model then runs in its own process. Downloads resume after a dropped connection, and
`setupEngine.cmd chatterbox` (or `f5tts`, `zonos`, `openvoice`) does the same install from a
terminal. The model files go to the Hugging Face cache; once installed, models run offline.
PyTorch (about 2.5 GB) is downloaded once and shared by all extra models.

Only clone voices you have permission to use, whichever model you choose.

## Where things are stored

| What | Where |
|------|-------|
| App libraries | `.venv` in this folder |
| Saved voices, working files | `Documents\Voice Cloning Studio\voices` and `Documents\Voice Cloning Studio\working` |
| Exported generated speech | `Documents\Voice Cloning Studio\Generated Voices` |
| Voice models | `Documents\Voice Cloning Studio\Models` (created by setup or on first start) |
| Settings, log | `Documents\Voice Cloning Studio\App Data` (`settings.ini`, `voiceCloningStudio.log`) |

Each saved voice has its own folder in `voices`, named after the voice. Characters that Windows
does not allow in folder names are replaced only in the folder name; the app still shows the name
as typed. Renaming a voice also renames its folder.

Earlier versions kept settings, the log, saved voices, and working files in
`%APPDATA%\Voice Cloning Studio`, and models in `%USERPROFILE%\.cache\huggingface\hub`. On first
start, the app copies them into the new folders and leaves the old copies where they are.
Settings, the log, saved voices, and working files are copied only that once, so a voice you
delete stays deleted. After that the app writes nothing in `%APPDATA%`. If the folder in
Documents cannot be used, the app says so and closes. Models are stored as copies, not links,
so no Windows Developer Mode or administrator rights are needed.

## App icon

The icon is a white studio microphone on a rounded rose-to-orange square. White sound waves on
the left are the voice going in, and the same waves in gold on the right are the copy coming out.

The icon is generated, not hand-drawn: `tools/makeIcon.py` draws it with Qt at every size
(16 to 256 px) and writes `src/voiceCloningStudio/resources/voiceCloningStudio.ico` and
`voiceCloningStudio.png`. Edit that script and re-run it to change the artwork:

```powershell
.\.venv\Scripts\python.exe tools\makeIcon.py
```

The app shows the icon in its window and in the Windows taskbar.

## Tests and lint

```powershell
$env:QT_QPA_PLATFORM = "offscreen"   # keeps test windows off the screen
pytest
ruff check src tests
```

The tests use stand-ins for the model, microphone, and speakers, so they run in seconds and
need no graphics card.

## Structure

| Layer | Folder | Purpose |
|-------|--------|---------|
| Entry | `src/voiceCloningStudio/main.py` | Start logging and `QApplication`, show main window |
| Config | `src/voiceCloningStudio/appConfig.py` | Paths, defaults, model name |
| UI | `src/voiceCloningStudio/ui/` | Widgets and dialogs only |
| Services | `src/voiceCloningStudio/services/` | Business logic (no Qt widgets) |
| Models | `src/voiceCloningStudio/models/` | Plain Python data types |

Voice cloning feature:

| File | Role |
|------|------|
| `services/voiceCloning/xttsEngine.py` | Loads XTTS v2 once, analyses the reference voice, speaks one chunk |
| `services/voiceCloning/synthesisService.py` | Splits the script, speaks each sentence, joins with short pauses |
| `services/voiceCloning/synthesisWorker.py` | QThread running a synthesis with progress and cancel |
| `services/voiceCloning/textSplitter.py` | Sentence splitting with English or French rules |
| `services/voiceCloning/audioFileService.py` | Read/write WAV, MP3 and M4A via ffmpeg, join clips |
| `services/voiceCloning/recorderService.py` | Microphone recording (sounddevice) |
| `services/voiceCloning/microphoneService.py` | Lists microphones (one per device, via WASAPI), rescans, remembers the choice |
| `services/voiceCloning/playbackService.py` | Playback (sounddevice) |
| `services/voiceCloning/voiceProfileService.py` | Saved voices on disk |
| `services/voiceCloning/deviceService.py` | GPU or CPU |
| `services/backgroundTask.py` | Short jobs off the interface thread |
| `ui/voiceCloning/voiceTab.py`, `referenceVoiceView.py`, `voiceProfilesView.py` | Voice tab |
| `ui/voiceCloning/savedVoicePreviewView.py`, `services/voiceCloning/savedVoicePreviewService.py` | Listening to a saved voice |
| `ui/voiceCloning/microphonePickerView.py` | Microphone list and Refresh button |
| `ui/voiceCloning/microphoneLevelView.py`, `ui/widgets/levelMeter.py` | Microphone Level slider and meter |
| `services/voiceCloning/inputLevelService.py`, `levelMonitorService.py` | Recording gain, meter levels, microphone test |
| `ui/voiceCloning/readAloudView.py`, `services/voiceCloning/readAloudService.py` | Text to read while recording, saved in the settings |
| `ui/voiceCloning/generateView.py` | Generate tab |

Languages: `services/languageService.py` holds the current language (saved in the settings
under `interface/language`), announces changes with `notifier.languageChanged`, and looks up
text with `tr(key)`. Every English/French string lives in `services/stringTable.py`; views
fill their text in a `retranslate()` method. Qt's own French translation covers standard
buttons such as OK and Cancel.

## License

The Voice Cloning Studio application code is released under the **MIT License** (see
[`LICENSE`](LICENSE)).

The voice cloning models downloaded on demand carry their own licenses — in particular,
Coqui XTTS v2 is licensed under the **Coqui Public Model License** (non-commercial use
only) and F5-TTS is licensed under **CC BY-NC 4.0** (non-commercial use only). See the
**Extra voice models** table above for each model's license.

See `AGENTS.md` for architecture and naming conventions (for you and AI agents).

---
*Created from the Qt App Template.*

