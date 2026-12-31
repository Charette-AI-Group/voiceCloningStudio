# Voice Cloning Studio — user manual

Voice Cloning Studio reads text aloud in a voice cloned from a short recording. It runs entirely
on your PC.

**Please clone only voices you have permission to use**, such as your own. The voice model
(Coqui XTTS v2) is licensed for non-commercial use only.

## 1. Choose a voice (Voice tab)

- **File > Load Audio File...** (Ctrl+O) opens a recording of the voice: WAV, MP3, M4A, FLAC,
  or OGG. It works from either tab and then shows the Voice tab.
- **Microphone** lists the microphones on this PC. **System Default** follows the Windows sound
  settings; pick another to record with it (the choice is remembered). After plugging in a USB
  microphone, click **Refresh** to see it.
- **Microphone Level** (just below) makes the recording louder or softer. It goes from -6 dB
  to +18 dB in steps of 0.5 dB and starts at +9.5 dB. **0 dB** means no change: the app uses the
  sound as the microphone gives it. A value above 0 makes it louder, and a value below 0 makes it
  softer. A level saved by an earlier version of the app is converted to dB.
  Click **Test Microphone** and speak: keep the loudest parts of your voice in the green area of
  the meter (yellow is too low, red is too loud). The test ends when you press **Stop Test**,
  start recording, or leave the tab, and it keeps no sound. The meter also moves while you
  record. It changes only what this app records, not the Windows microphone volume.
- **Text To Read** holds a passage to read aloud while recording. It starts with an example
  (about 25 seconds, in the interface language); type or paste your own text instead. Your text
  is saved and comes back the next time the app opens, and changing the language leaves it alone.
  **Restore Example** puts the example back.
- **Record** records from the chosen microphone. Speak naturally for 6 to 30 seconds, then press
  **Stop Recording**. The timer shows how long you have been speaking.
- **Play** lets you listen to the clip. While it plays, the same button shows **Stop**; click
  it to end the sound.
- **Save Voice...**, next to the play button, keeps a new recording or a loaded audio file under a name,
  in the **Saved Voices** list. It can be used once for each new clip.

Tips for a good clone: one speaker, a quiet room, no music, and natural sentences rather than
single words. The status bar tells you when a clip is shorter or longer than ideal.

### Saved voices

- **Use Voice** (or a double-click) makes a saved voice the current one.
- In **Voice Recording** and **Saved Voices**, this button is green while it shows **Play** and
  red while it shows **Stop**.
- **Play** under **Saved Voices** lets you listen to the selected saved voice. The same button
  then shows **Stop**; click it to end the sound.
  Listening does not change the current **Reference Clip**. Starting another sound, choosing
  another saved voice, or starting a recording also ends it.
- **Rename...** and **Delete** manage the list.

## 2. Write and generate (Generate tab)

The **Generate** tab stays greyed out until the **Voice** tab has a clip. Record one, load an
audio file, or select a saved voice and click **Use Voice**. If you delete the saved voice in use,
the **Generate** tab is greyed out again and the app goes back to the **Voice** tab. Any text you
typed on the **Generate** tab is kept.

1. Type or paste your text. Each line and each sentence is spoken in turn, with a short pause
   between sentences.
2. Choose the **Speed** (1.00x is normal). **Spoken Language**, above the **Model** list,
   chooses the language of the speech: **English**, **French**, or **Quebec French**. It starts
   as the interface language, and changing **Options > Language** switches it too. The choice
   is remembered for the next time.
3. Tick **I Have Permission To Clone This Voice**. Generating stays disabled until you do.
4. Click **Generate Speech**. The progress bar counts sentences; **Cancel** stops after the
   sentence being spoken.

The very first time, the app downloads the voice model (about 2 GB); the status bar says so.
After that it loads in a few seconds and stays loaded while the app is open.

### Choosing a voice model

The **Model** list picks which voice model speaks your text. **XTTS v2** is built in. The
others (**Chatterbox Multilingual**, **F5-TTS**, **Zonos**, **OpenVoice V2**) are optional:
choose one marked *(Not Installed)* and click **Install...**. The download can be several
gigabytes; if the connection drops, click **Install...** again and it continues where it
stopped. A short description and the model's licence appear under the list. Chatterbox,
Zonos and OpenVoice are free for any use; XTTS v2 and F5-TTS are for non-commercial use
only. Chatterbox has no speed setting: it follows the pace of the reference voice.

**Quebec French:** with **F5-TTS**, Quebec French uses a Quebec French model (downloaded with
F5-TTS when you install it; if it is missing, F5-TTS speaks French). The other models have no
Quebec French voice, so Quebec French sounds the same as French with them. With every model,
the accent comes mostly from the voice recording: a recording of a Quebec voice gives the
most Quebec accent.

## 3. Listen and save

- **Play Result** plays the generated speech; **Stop** stops it.
- **Export...**, like **File > Export Result...**, opens in the `Generated Voices` folder
  inside `Documents\Voice Cloning Studio`. The suggested file name has the voice and the model
  that made the sound, and the date and time it was generated, for example
  `Anna - XTTS v2 - 2026-12-31 07-26.wav`. If that name is already used, a number such as `(2)`
  is added. You can choose another folder or name.
- **Export...** saves it as a WAV file, or as MP3 when ffmpeg is installed (the tab says
  which formats are available).

The **File** menu has shortcuts: **New Script** (Ctrl+N) clears the text, **Load Audio
File...** (Ctrl+O) loads a voice clip, and **Export Result...** (Ctrl+S) saves the result.

## Starting

A splash screen with the icon shows while the main window loads.

## Language

**Options > Language** switches between **English** and **Français**. Menus, buttons, labels,
and messages change right away, and the next generation speaks the new language. The choice is
kept for the next launch. Messages already shown and the names of saved voices stay as they were.

## User manual

**Help > User Manual...** (F1) opens this manual in its own window. Use **Smaller Text** and
**Larger Text** at the top right to change the text size (or Ctrl with + / -, or hold Ctrl and
turn the mouse wheel). **Normal Size** (Ctrl+0) puts it back to the usual size. The size you
choose is remembered for the next time.

**Help > App Website**, just below **User Manual...**, opens the
[Voice Cloning Studio website](https://charette-ai-group.github.io/voiceCloningStudio/) in your
default web browser.

## Status bar and errors

The **Device** list at the top right of the Voice tab chooses where voice cloning runs:
**CPU** is always first, followed by any usable NVIDIA graphics card (for example,
**GPU 0 - NVIDIA TITAN RTX**). On a PC without an NVIDIA graphics card, only **CPU** is listed and all voice models download
the smaller CPU version of PyTorch (about 210 MB, once). On a PC with a compatible NVIDIA
card, the second item lets you download GPU support (about 2.7 GB, once) so XTTS v2 and all
extra voice models — including any already installed — use your graphics card.
The right side of the status bar shows the active device. On the CPU each sentence can take
15 to 60 seconds; on a graphics card, a few seconds.

Problems (a file that cannot be read, a missing microphone, a failed download) open a dialog
that explains what happened and what to try.

## Where your data is

Saved voices, working files, and voice models are in the `Voice Cloning Studio` folder in
your Documents folder. The `Models` subfolder holds the voice models. Settings and the log
are in its `App Data` subfolder. Nothing is uploaded anywhere.

Each saved voice has a folder with its name inside `voices`. If the name contains characters
that Windows does not allow, such as `?` or `:`, the folder name uses `_` instead; the app still
shows the name you typed. If two names would give the same folder, the app adds a number, such as
`(2)`. **Rename...** also renames the folder. If a folder is in use, it keeps its old name; rename
the voice again later to change the folder name.

If you used an earlier version, the app copies your settings, log, saved voices, working files, and models
into the new folders the first time it starts. The old copies stay where they were. Saved
voices are copied only that once, so a voice you delete stays deleted.

