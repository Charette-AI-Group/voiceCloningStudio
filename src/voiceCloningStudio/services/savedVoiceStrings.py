"""English and French strings for listening to a saved voice."""

from __future__ import annotations

savedVoiceStrings: dict[str, tuple[str, str]] = {
    "playSavedVoiceTooltip": (
        "Listen to the selected saved voice. The current reference clip stays the same.",
        "Écouter la voix sauvegardée choisie. L'extrait de référence actuel ne change pas.",
    ),
    "statusLoadingSavedVoicePreview": (
        "Loading saved voice: {name}...",
        "Chargement de la voix sauvegardée : {name}...",
    ),
    "statusPlayingSavedVoice": (
        "Playing saved voice: {name}",
        "Écoute de la voix sauvegardée : {name}",
    ),
    "statusSavedVoiceStopped": (
        "Saved voice playback ended.",
        "L'écoute de la voix sauvegardée est terminée.",
    ),
    "statusPlayingReference": (
        "Playing reference clip: {name}",
        "Écoute de l'extrait de référence : {name}",
    ),
    "statusReferenceStopped": (
        "Reference clip playback ended.",
        "L'écoute de l'extrait de référence est terminée.",
    ),
    "savedVoiceEmpty": (
        "This saved voice has no sound.",
        "Cette voix sauvegardée ne contient aucun son.",
    ),
}
