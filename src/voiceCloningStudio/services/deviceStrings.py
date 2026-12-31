"""English and French strings for the Voice tab device picker and GPU support install."""

from __future__ import annotations

deviceStrings: dict[str, tuple[str, str]] = {
    "devicePickerLabel": ("Device:", "Appareil :"),
    "devicePickerTooltip": (
        "Choose whether voice cloning runs on the CPU or a graphics card.",
        "Choisir si le clonage de voix utilise le CPU ou une carte graphique.",
    ),
    "devicePickerChecking": ("Checking...", "Vérification..."),
    "deviceOptionCpu": ("CPU", "CPU"),
    "deviceOptionGpu": ("GPU {index} - {name}", "GPU {index} - {name}"),
    "deviceDownloadGpuSupport": (
        "Download GPU Support (about {size} GB)...",
        "Télécharger le support GPU (environ {size} Go)...",
    ),
    "deviceSwitched": (
        "Cloning device set to {device}.",
        "Appareil de clonage réglé sur {device}.",
    ),
    "deviceSavedGpuMissing": (
        "The saved graphics card is not available. Using CPU.",
        "La carte graphique enregistrée n'est pas disponible. Utilisation du CPU.",
    ),
    "gpuSupportTitle": ("Download GPU Support", "Télécharger le support GPU"),
    "gpuSupportQuestion": (
        "A compatible NVIDIA graphics card was found ({gpus}).\n\n"
        "To use it for voice cloning, the app will download PyTorch with CUDA GPU support "
        "and the XTTS v2 worker packages (about {size} GB) into:\n"
        "{path}\n\n"
        "This one download enables GPU acceleration for XTTS v2 and all extra voice models "
        "(including any you already installed). It is only needed once.\n\n"
        "Download and install GPU support now?",
        "Une carte graphique NVIDIA compatible a été trouvée ({gpus}).\n\n"
        "Pour l'utiliser pour le clonage de voix, l'application va télécharger PyTorch avec "
        "le support GPU CUDA et les paquets du module XTTS v2 (environ {size} Go) dans :\n"
        "{path}\n\n"
        "Ce seul téléchargement active le GPU pour XTTS v2 et tous les modèles de voix "
        "supplémentaires (y compris ceux déjà installés). "
        "Il n'est nécessaire qu'une seule fois.\n\n"
        "Télécharger et installer le support GPU maintenant ?",
    ),
    "gpuSupportStarted": (
        "Downloading GPU support...",
        "Téléchargement du support GPU...",
    ),
    "gpuSupportStep": (
        "Installing GPU support ({index}/{total}): {step}...",
        "Installation du support GPU ({index}/{total}) : {step}...",
    ),
    "gpuSupportCancelling": (
        "Stopping the GPU support install...",
        "Arrêt de l'installation du support GPU...",
    ),
    "gpuSupportCancelled": (
        "GPU support install stopped. Choose the item again to continue from where it stopped.",
        "Installation du support GPU arrêtée. Choisissez à nouveau l'option pour reprendre.",
    ),
    "gpuSupportDone": (
        "GPU support is installed. Checking graphics cards...",
        "Le support GPU est installé. Vérification des cartes graphiques...",
    ),
    "gpuSupportReady": (
        "GPU support is ready. Using {device}.",
        "Le support GPU est prêt. Utilisation de {device}.",
    ),
    "gpuSupportNoGpuAfterInstall": (
        "GPU support installed, but no usable CUDA graphics card was found. Using CPU.",
        "Support GPU installé, mais aucune carte graphique CUDA utilisable n'a été trouvée. "
        "Utilisation du CPU.",
    ),
    "gpuSupportFailedTitle": (
        "GPU Support Install Failed",
        "Échec de l'installation du support GPU",
    ),
    "gpuSupportCancelButton": ("Cancel", "Annuler"),
}
