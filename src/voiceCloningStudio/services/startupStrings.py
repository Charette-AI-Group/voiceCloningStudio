"""English and French strings for problems found while the app starts."""

from __future__ import annotations

startupStrings: dict[str, tuple[str, str]] = {
    "documentsFailedTitle": ("Documents Folder Not Available", "Dossier Documents non disponible"),
    "documentsFailed": (
        "The app cannot use its folder in Documents, so it will close."
        "\n\n{folder}\n\n{detail}\n\n"
        "Check that your Documents folder is available, then start the app again.",
        "L'application ne peut pas utiliser son dossier dans Documents, elle va donc se fermer."
        "\n\n{folder}\n\n{detail}\n\n"
        "Vérifiez que votre dossier Documents est disponible, puis redémarrez l'application.",
    ),
}
