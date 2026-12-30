"""English and French strings for the microphone level slider and meter."""

from __future__ import annotations

microphoneLevelStrings: dict[str, tuple[str, str]] = {
    "microphoneLevelLabel": ("Microphone &Level:", "Ni&veau du micro :"),
    "microphoneLevelDecibels": ("{value} dB", "{value} dB"),
    "microphoneLevelTooltip": (
        "Makes the recording louder or softer. "
        "0 dB means no change; above 0 is louder, below 0 is softer.",
        "Rend l'enregistrement plus fort ou moins fort. "
        "0 dB = aucun changement ; au-dessus de 0, plus fort ; en dessous, moins fort.",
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
        "Speak normally and move Microphone Level until your voice reaches the green area "
        "(0 dB = no change).",
        "Parlez normalement et réglez le niveau du micro jusqu'au vert (0 dB = aucun changement).",
    ),
    "microphoneTestFailedTitle": ("Microphone Test Failed", "Échec du test du micro"),
}
