"""English and French strings for the microphone level slider and meter."""

from __future__ import annotations

microphoneLevelStrings: dict[str, tuple[str, str]] = {
    "microphoneLevelLabel": ("Microphone &Level:", "Ni&veau du micro :"),
    "microphoneLevelPercent": ("{value}%", "{value} %"),
    "microphoneLevelTooltip": (
        "Makes the recording louder or softer. 100% is the microphone as it is.",
        "Rend l'enregistrement plus fort ou moins fort. 100 % = le micro sans changement.",
    ),
    "microphoneMeterTooltip": (
        "Keep the loudest parts of your voice in the green area. Red is too loud.",
        "Gardez les parties les plus fortes de votre voix dans le vert. Rouge = trop fort.",
    ),
    "buttonTestMicrophone": ("Test Microphone", "Tester le micro"),
    "buttonStopTest": ("Stop Test", "Arrêter le test"),
    "levelSilent": ("Speak Now", "Parlez"),
    "levelTooLow": ("Too Low", "Trop faible"),
    "levelGood": ("Good", "Bon"),
    "levelTooLoud": ("Too Loud", "Trop fort"),
    "statusMicrophoneTest": (
        "Speak normally and move Microphone Level until your voice reaches the green area.",
        "Parlez normalement et réglez le niveau du micro pour que votre voix atteigne le vert.",
    ),
    "microphoneTestFailedTitle": ("Microphone Test Failed", "Échec du test du micro"),
}
