"""Every user-visible string, in English and French.

One entry per key: (English, French). English follows the Title Case rule for
labels; French uses normal French capitalization. Values may contain
{placeholders} that languageService.tr fills in. Keep both languages together
so a missing translation is obvious in review.
"""

from __future__ import annotations

from voiceCloningStudio.services.deviceStrings import deviceStrings
from voiceCloningStudio.services.microphoneLevelStrings import microphoneLevelStrings
from voiceCloningStudio.services.savedVoiceStrings import savedVoiceStrings
from voiceCloningStudio.services.startupStrings import startupStrings

strings: dict[str, tuple[str, str]] = {
    "menuFile": ("&File", "&Fichier"),
    "actionNewScript": ("&New Script", "&Nouveau texte"),
    "actionLoadAudio": ("&Load Audio File...", "&Charger un fichier audio..."),
    "actionExportResult": ("&Export Result...", "&Exporter le résultat..."),
    "actionExit": ("E&xit", "&Quitter"),
    "menuOptions": ("&Options", "&Options"),
    "menuLanguage": ("&Language", "&Langue"),
    "languageEnglish": ("&English", "&English"),
    "languageFrench": ("&Français", "&Français"),
    "menuHelp": ("&Help", "&Aide"),
    "menuTheme": ("&Theme", "&Thème"),
    "themeSystem": ("Use &System Theme", "Utiliser le thème du &système"),
    "themeLight": ("&Light", "&Clair"),
    "themeDark": ("&Dark", "&Sombre"),
    "actionManual": ("User &Manual...", "&Manuel d'utilisation..."),
    "actionWebsite": ("App &Website", "&Site Web de l'application"),
    "websiteTitle": ("App Website", "Site Web de l'application"),
    "websiteOpening": (
        "The app's website is opening in your browser.",
        "Le site Web de l'application s'ouvre dans votre navigateur.",
    ),
    "websiteOpenFailed": (
        "Windows could not open a browser. The app's website is at:\n\n{url}",
        "Windows n'a pas pu ouvrir de navigateur. Le site Web de l'application se trouve ici :\n\n{url}",
    ),
    "actionAbout": ("&About", "À &propos"),
    "tabVoice": ("Voice", "Voix"),
    "tabGenerate": ("Generate", "Générer"),
    "statusReady": ("Ready", "Prêt"),
    "deviceChecking": ("Device: Checking...", "Processeur : vérification..."),
    "deviceLabel": ("Device: {device}", "Processeur : {device}"),
    "deviceGpu": ("GPU {index} - {name}", "GPU {index} - {name}"),
    "deviceCpu": ("CPU", "CPU"),
    "deviceCpuNamed": ("CPU ({name})", "CPU ({name})"),
    "deviceCpuNoTorch": ("CPU (PyTorch Not Installed)", "CPU (PyTorch non installé)"),
    "deviceCpuUnsupported": (
        "CPU ({name} Not Supported By This PyTorch)",
        "CPU ({name} non pris en charge par cette version de PyTorch)",
    ),
    "deviceCheckFailedTitle": (
        "Graphics Card Check Failed",
        "Échec de la vérification de la carte graphique",
    ),
    "deviceCheckFailed": (
        "Could not check for a graphics card, so the CPU will be used.\n\n{detail}",
        "Impossible de vérifier la présence d'une carte graphique ; le processeur sera utilisé.\n\n{detail}",
    ),
    "themeFollowsSystem": (
        "Theme follows the Windows setting.",
        "Le thème suit le réglage de Windows.",
    ),
    "themeAppliedLight": ("Light theme applied.", "Thème clair appliqué."),
    "themeAppliedDark": ("Dark theme applied.", "Thème sombre appliqué."),
    "languageSwitched": (
        "The interface and voice generation now use English.",
        "L'interface et la génération de voix utilisent maintenant le français.",
    ),
    "manualLooking": ("Looking for the manual...", "Recherche du manuel..."),
    "manualOpeningBrowser": (
        "The manual is opening in your browser.",
        "Le manuel s'ouvre dans votre navigateur.",
    ),
    "manualOpenInWindow": (
        "The manual is open in its own window.",
        "Le manuel est ouvert dans sa propre fenêtre.",
    ),
    "manualTitle": ("User Manual", "Manuel d'utilisation"),
    "manualMissing": (
        "Could not open the manual. It is at:\n\n{url}\n\n{path}",
        "Impossible d'ouvrir le manuel. Il se trouve ici :\n\n{url}\n\n{path}",
    ),
    "manualNothingPublished": ("(nothing published)", "(rien de publié)"),
    "manualTextSizeLabel": ("Text Size:", "Taille du texte :"),
    "manualSmallerText": ("Smaller Text", "Texte plus petit"),
    "manualLargerText": ("Larger Text", "Texte plus grand"),
    "manualNormalSize": ("Normal Size", "Taille normale"),
    "manualWheelHint": (", or Ctrl and the mouse wheel", ", ou Ctrl et la molette de la souris"),
    "manualNormalSizeHint": (
        "Text at its usual size, {size} points (Ctrl+0)",
        "Texte à sa taille habituelle, {size} points (Ctrl+0)",
    ),
    "donationOpening": (
        "Thank you - the donation page is opening in your browser.",
        "Merci ! La page de don s'ouvre dans votre navigateur.",
    ),
    "aboutTitle": ("About {app}", "À propos de {app}"),
    "aboutVersion": ("Version {version}", "Version {version}"),
    # Splash screen, while the app starts.
    "splashLoading": ("Loading the app...", "Chargement de l'application..."),
    "splashBuilding": ("Building the window...", "Préparation de la fenêtre..."),
    "aboutEditor": ("Editor: {name}", "Éditeur : {name}"),
    "aboutAgent": ("AI Agent: {name}", "Agent IA : {name}"),
    "aboutSource": (
        "Source at <a href=\"{url}\">{app}</a>.",
        "Code source : <a href=\"{url}\">{app}</a>.",
    ),
    "aboutModel": (
        "Voice model: Coqui XTTS v2. {note} <a href=\"{url}\">License</a>.",
        "Modèle de voix : Coqui XTTS v2. {note} <a href=\"{url}\">Licence</a>.",
    ),
    "buttonDonate": ("Donate", "Faire un don"),
    "buttonClose": ("Close", "Fermer"),
    "licenseNote": (
        "The XTTS v2 voice model is licensed for non-commercial use only (Coqui Public Model License). Only clone voices you have permission to use, such as your own.",
        "Le modèle de voix XTTS v2 est réservé à un usage non commercial (licence Coqui Public Model License). Ne clonez que des voix que vous avez le droit d'utiliser, comme la vôtre.",
    ),
    "groupReferenceClip": ("Voice Recording", "Enregistrement de la voix"),
    "buttonRecord": ("Record", "Enregistrer"),
    "buttonStopRecording": ("Stop Recording", "Arrêter l'enregistrement"),
    "buttonPlay": ("Play", "Écouter"),
    "buttonStop": ("Stop", "Arrêter"),
    "noReferenceClip": ("No Reference Clip Loaded", "Aucun extrait de référence chargé"),
    "referenceHint": (
        "Use {min} to {max} seconds of clear speech from one person, with no music or background noise.",
        "Utilisez de {min} à {max} secondes de parole claire d'une seule personne, sans musique ni bruit de fond.",
    ),
    "microphoneRecording": ("Microphone Recording", "Enregistrement au micro"),
    "loadDialogTitle": ("Load Reference Audio", "Charger un audio de référence"),
    "audioFileFilter": (
        "Audio Files (*.wav *.mp3 *.m4a *.flac *.ogg);;All Files (*)",
        "Fichiers audio (*.wav *.mp3 *.m4a *.flac *.ogg);;Tous les fichiers (*)",
    ),
    "statusLoadingFile": ("Loading {name}...", "Chargement de {name}..."),
    "statusLoadingProfile": (
        "Loading the saved voice \"{name}\"...",
        "Chargement de la voix « {name} »...",
    ),
    "errorLoadAudioTitle": ("Could Not Load Audio", "Impossible de charger l'audio"),
    "errorLoadProfileTitle": (
        "Could Not Load Saved Voice",
        "Impossible de charger la voix sauvegardée",
    ),
    "errorPrepareReferenceTitle": (
        "Could Not Prepare The Reference Clip",
        "Impossible de préparer l'extrait de référence",
    ),
    "recordingFailedTitle": ("Recording Failed", "Échec de l'enregistrement"),
    "statusRecording": (
        "Recording... Speak naturally, then press Stop Recording.",
        "Enregistrement... Parlez naturellement, puis cliquez sur Arrêter l'enregistrement.",
    ),
    "recordingTooShort": (
        "The recording was too short to use. Try again and speak for {min} to {max} seconds.",
        "L'enregistrement est trop court. Recommencez en parlant de {min} à {max} secondes.",
    ),
    "playbackFailedTitle": ("Playback Failed", "Échec de la lecture"),
    "referenceShort": (
        "{label} is ready ({length}), but it is short; {min} to {max} seconds of speech clones better.",
        "L'extrait « {label} » est prêt ({length}), mais il est court ; de {min} à {max} secondes de parole donnent un meilleur clone.",
    ),
    "referenceLong": (
        "{label} is ready ({length}); only about the first {max} seconds are used.",
        "L'extrait « {label} » est prêt ({length}) ; seules les {max} premières secondes environ sont utilisées.",
    ),
    "referenceOk": (
        "{label} is ready ({length}). Write your script on the Generate tab.",
        "L'extrait « {label} » est prêt ({length}). Écrivez votre texte dans l'onglet Générer.",
    ),
    "groupVoiceProfiles": ("Saved Voices", "Voix sauvegardées"),
    "buttonUseVoice": ("Use Voice", "Utiliser la voix"),
    "buttonSaveProfile": ("Save Voice...", "Sauvegarder la voix..."),
    "buttonRename": ("Rename...", "Renommer..."),
    "buttonDelete": ("Delete", "Supprimer"),
    "saveProfileTitle": ("Save Voice", "Sauvegarder la voix"),
    "renameProfileTitle": ("Rename Voice", "Renommer la voix"),
    "profileNameLabel": ("Voice Name:", "Nom de la voix :"),
    "deleteProfileTitle": ("Delete Voice", "Supprimer la voix"),
    "deleteProfileQuestion": (
        "Delete the saved voice \"{name}\"? This cannot be undone.",
        "Supprimer la voix sauvegardée « {name} » ? Cette action est irréversible.",
    ),
    "selectProfileFirst": (
        "Select a saved voice first.",
        "Choisissez d'abord une voix sauvegardée.",
    ),
    "selectProfileToRename": ("Select the voice to rename.", "Choisissez la voix à renommer."),
    "selectProfileToDelete": ("Select the voice to delete.", "Choisissez la voix à supprimer."),
    "needClipToSave": (
        "Load or record a reference clip first, then save the voice.",
        "Chargez ou enregistrez d'abord un extrait de référence, puis sauvegardez la voix.",
    ),
    "errorSaveProfileTitle": ("Could Not Save Voice", "Impossible de sauvegarder la voix"),
    "errorRenameProfileTitle": ("Could Not Rename Voice", "Impossible de renommer la voix"),
    "errorDeleteProfileTitle": ("Could Not Delete Voice", "Impossible de supprimer la voix"),
    "profileSaved": ("Saved the voice \"{name}\".", "Voix « {name} » sauvegardée."),
    "profileRenamed": ("Renamed the voice to \"{name}\".", "Voix renommée en « {name} »."),
    "profileDeleted": ("Deleted the voice \"{name}\".", "Voix « {name} » supprimée."),
    "groupScript": ("Script", "Texte"),
    "voiceNone": (
        "Voice: None Selected (Choose One On The Voice Tab)",
        "Voix : aucune (choisissez-en une dans l'onglet Voix)",
    ),
    "voiceSelected": ("Voice: {label}", "Voix : {label}"),
    "scriptPlaceholder": (
        "Type or paste the text you want the voice to say...",
        "Tapez ou collez le texte que la voix doit dire...",
    ),
    "speedLabel": ("Speed:", "Vitesse :"),
    "speedTooltip": (
        "1.00x is the natural speed of the voice.",
        "1,00x correspond à la vitesse naturelle de la voix.",
    ),
    "spokenLanguageLabel": ("Spoken Language:", "Langue parlée :"),
    "spokenEnglish": ("English", "Anglais"),
    "spokenFrench": ("French", "Français"),
    "spokenQuebecFrench": ("Quebec French", "Français québécois"),
    "spokenQuebecNoteF5": (
        "Quebec French uses a Quebec French model with F5-TTS. The accent still depends mostly on the voice recording.",
        "Avec F5-TTS, le français québécois utilise un modèle québécois. L'accent dépend quand même surtout de l'enregistrement de la voix.",
    ),
    "spokenQuebecNoteSame": (
        "This model has no Quebec French voice, so Quebec French sounds the same as French. The accent comes mostly from the voice recording.",
        "Ce modèle n'a pas de voix québécoise : le français québécois sonne comme le français. L'accent vient surtout de l'enregistrement de la voix.",
    ),
    "groupGenerate": ("Generate", "Générer"),
    "consentCheck": (
        "I Have Permission To Clone This Voice",
        "J'ai l'autorisation de cloner cette voix",
    ),
    "consentTooltip": (
        "Generation stays disabled until you confirm you may clone this voice.",
        "La génération reste désactivée tant que vous n'avez pas confirmé pouvoir cloner cette voix.",
    ),
    "buttonGenerate": ("Generate Speech", "Générer la parole"),
    "buttonCancel": ("Cancel", "Annuler"),
    "progressFormat": ("%v / %m Sentences", "%v / %m phrases"),
    "groupResult": ("Result", "Résultat"),
    "noResult": ("No Result Yet", "Aucun résultat pour l'instant"),
    "resultInfo": ("Result: {length}", "Résultat : {length}"),
    "buttonPlayResult": ("Play Result", "Écouter le résultat"),
    "buttonExport": ("Export...", "Exporter..."),
    "ffmpegAvailable": ("WAV And MP3 Export Available", "Export WAV et MP3 disponible"),
    "ffmpegMissing": (
        "MP3 Export Needs ffmpeg, Which Was Not Found - WAV Only",
        "L'export MP3 nécessite ffmpeg, introuvable : WAV uniquement",
    ),
    "guidanceNoVoice": (
        "Choose a voice first: load a file, record, or pick a saved voice on the Voice tab.",
        "Choisissez d'abord une voix : chargez un fichier, enregistrez ou choisissez une voix sauvegardée dans l'onglet Voix.",
    ),
    "guidanceNoText": (
        "Type the text you want the voice to say.",
        "Tapez le texte que la voix doit dire.",
    ),
    "guidanceNoDevice": (
        "Still checking for a graphics card. Try again in a moment.",
        "Vérification de la carte graphique en cours. Réessayez dans un instant.",
    ),
    "generationFailedTitle": ("Generation Failed", "Échec de la génération"),
    "generationCancelled": ("Generation cancelled.", "Génération annulée."),
    "generationDone": (
        "Done: {length} of speech in {took}. Press Play Result to listen.",
        "Terminé : {length} de parole en {took}. Cliquez sur Écouter le résultat pour l'entendre.",
    ),
    "cancelling": (
        "Cancelling after the current sentence...",
        "Annulation après la phrase en cours...",
    ),
    "exportDialogTitle": ("Export Result", "Exporter le résultat"),
    "exportFilterWav": ("WAV Audio (*.wav)", "Audio WAV (*.wav)"),
    "exportFilterMp3": ("MP3 Audio (*.mp3)", "Audio MP3 (*.mp3)"),
    "exportNothing": (
        "Generate speech first, then export it.",
        "Générez d'abord la parole, puis exportez-la.",
    ),
    "exported": ("Exported to {path}", "Exporté vers {path}"),
    "exportFailedTitle": ("Export Failed", "Échec de l'export"),
    "scriptCleared": ("Script cleared.", "Texte effacé."),
    "statusLoadingModel": (
        "Loading the voice model on the {device}...",
        "Chargement du modèle de voix sur {device}...",
    ),
    "statusDownloadingModel": (
        "Downloading the voice model (about 2 GB). This happens only once and can take a while...",
        "Téléchargement du modèle de voix (environ 2 Go). Cela n'arrive qu'une fois et peut prendre un moment...",
    ),
    "statusAnalyzingVoice": (
        "Analyzing the reference voice...",
        "Analyse de la voix de référence...",
    ),
    "statusGeneratingSentence": (
        "Generating sentence {index} of {total}...",
        "Génération de la phrase {index} sur {total}...",
    ),
    "errorEmptyScript": (
        "The script is empty. Type the text you want spoken.",
        "Le texte est vide. Tapez ce qui doit être dit.",
    ),
    "errorMissingReference": (
        "The reference clip is missing:\n{path}",
        "L'extrait de référence est introuvable :\n{path}",
    ),
    "failureOutOfMemory": (
        "The graphics card ran out of memory while generating.\n\nClose other programs that use the GPU or shorten the script, then try again.\n\nDetails: {detail}",
        "La carte graphique a manqué de mémoire pendant la génération.\n\nFermez les autres programmes qui utilisent le GPU ou raccourcissez le texte, puis réessayez.\n\nDétails : {detail}",
    ),
    "failureDownload": (
        "Could not download the voice model. Check your internet connection and try again.\n\nDetails: {detail}",
        "Impossible de télécharger le modèle de voix. Vérifiez votre connexion Internet et réessayez.\n\nDétails : {detail}",
    ),
    "failureMissingPackage": (
        "A required package is missing: {detail}\n\nRun setupEnv.cmd again (see README.md).",
        "Un paquet nécessaire est manquant : {detail}\n\nRelancez setupEnv.cmd (voir README.md).",
    ),
    "audioFileMissing": ("The file does not exist:\n{path}", "Le fichier n'existe pas :\n{path}"),
    "audioNeedsFfmpeg": (
        "Could not read {name}.\n\nThis format needs ffmpeg, which was not found. Install ffmpeg and make sure it is on your PATH, or convert the file to WAV.",
        "Impossible de lire {name}.\n\nCe format nécessite ffmpeg, introuvable. Installez ffmpeg et ajoutez-le au PATH, ou convertissez le fichier en WAV.",
    ),
    "audioFfmpegFailed": (
        "Could not read {name}.\n\nffmpeg said: {detail}",
        "Impossible de lire {name}.\n\nMessage de ffmpeg : {detail}",
    ),
    "ffmpegNoAudio": ("no audio found", "aucun son trouvé"),
    "audioSaveFailed": (
        "Could not save the audio to:\n{path}\n\n{detail}",
        "Impossible d'enregistrer l'audio ici :\n{path}\n\n{detail}",
    ),
    "mp3NeedsFfmpeg": (
        "MP3 export needs ffmpeg, which was not found.\n\nInstall ffmpeg and put it on your PATH, or export as WAV instead.",
        "L'export MP3 nécessite ffmpeg, introuvable.\n\nInstallez ffmpeg et ajoutez-le au PATH, ou exportez en WAV.",
    ),
    "mp3ExportFailed": (
        "Could not export the MP3 to:\n{path}\n\nffmpeg said: {detail}",
        "Impossible d'exporter le MP3 ici :\n{path}\n\nMessage de ffmpeg : {detail}",
    ),
    "microphoneFailed": (
        "Could not open the microphone.\n\n{detail}\n\nCheck that a microphone is connected and that Windows lets apps use it (Settings > Privacy & Security > Microphone).",
        "Impossible d'ouvrir le micro.\n\n{detail}\n\nVérifiez qu'un micro est branché et que Windows autorise les applications à l'utiliser (Paramètres > Confidentialité et sécurité > Microphone).",
    ),
    "playbackFailed": (
        "Could not play the audio.\n\n{detail}\n\nCheck that speakers or headphones are connected.",
        "Impossible de lire l'audio.\n\n{detail}\n\nVérifiez que des haut-parleurs ou un casque sont branchés.",
    ),
    "profileNoAudio": (
        "There is no audio to save. Load or record a clip first.",
        "Il n'y a aucun audio à enregistrer. Chargez ou enregistrez d'abord un extrait.",
    ),
    "profileSaveFailed": (
        "Could not save the voice.\n\n{detail}",
        "Impossible de sauvegarder la voix.\n\n{detail}",
    ),
    "profileRenameFailed": (
        "Could not rename the voice.\n\n{detail}",
        "Impossible de renommer la voix.\n\n{detail}",
    ),
    "profileDeleteFailed": (
        "Could not delete the voice.\n\n{detail}",
        "Impossible de supprimer la voix.\n\n{detail}",
    ),
    "profileOutside": (
        "Refusing to delete a folder outside the voices folder:\n{path}",
        "Suppression refusée : ce dossier est hors du dossier des voix :\n{path}",
    ),
    "profileNameEmpty": ("Give the voice a name.", "Donnez un nom à la voix."),
    "profileNameTooLong": (
        "Keep the name to {max} characters or fewer.",
        "Le nom ne doit pas dépasser {max} caractères.",
    ),
    "profileNameTaken": (
        "A saved voice named \"{name}\" already exists. Choose another name.",
        "Une voix sauvegardée nommée « {name} » existe déjà. Choisissez un autre nom.",
    ),
    # Microphone choice (Voice tab, Reference Clip)
    "microphoneLabel": ("&Microphone:", "&Micro :"),
    "microphoneTooltip": (
        "The microphone Record uses. System Default follows the Windows sound settings.",
        "Le micro utilisé par Enregistrer. Par défaut du système suit les paramètres audio de Windows.",
    ),
    "buttonRefresh": ("Refresh", "Actualiser"),
    "refreshTooltip": (
        "Look for microphones again, for example after plugging in a USB microphone.",
        "Chercher à nouveau les micros, par exemple après avoir branché un micro USB.",
    ),
    "microphoneSearching": ("Looking For Microphones...", "Recherche des micros..."),
    "microphoneNone": ("No Microphone Found", "Aucun micro trouvé"),
    "microphoneSystemDefault": ("System Default", "Par défaut du système"),
    "microphoneSystemDefaultNamed": ("System Default ({name})", "Par défaut du système ({name})"),
    "microphoneScanning": ("Looking for microphones...", "Recherche des micros..."),
    "microphonesFound": ("Microphones found: {count}.", "Micros trouvés : {count}."),
    "microphoneNoneFound": (
        "No microphone found. Connect one, then click Refresh.",
        "Aucun micro trouvé. Branchez-en un, puis cliquez sur Actualiser.",
    ),
    "microphoneMissing": (
        "The microphone \"{name}\" is not connected; recording uses the system default until it is.",
        "Le micro « {name} » n'est pas branché ; l'enregistrement utilise le micro par défaut d'ici là.",
    ),
    "microphoneChosen": ("Recording with: {name}", "Enregistrement avec : {name}"),
    "microphoneListFailedTitle": ("Could Not List Microphones", "Impossible de lister les micros"),
    "microphoneListFailed": (
        "Could not list the microphones on this PC.\n\n{detail}",
        "Impossible de lister les micros de ce PC.\n\n{detail}",
    ),
    # Text to read aloud while recording (Voice tab, Reference Clip)
    "readAloudLabel": ("&Text To Read:", "&Texte à lire :"),
    "readAloudTooltip": (
        "Read this aloud while recording. Type or paste your own text; it is kept for next time.",
        "Lisez ce texte à voix haute pendant l'enregistrement. Tapez ou collez le vôtre ; il est conservé pour la prochaine fois.",
    ),
    "buttonRestoreExample": ("Restore Example", "Rétablir l'exemple"),
    "restoreExampleTooltip": (
        "Replace the text with the example passage.",
        "Remplacer le texte par le passage d'exemple.",
    ),
    "readAloudExample": (
        "On a bright and breezy morning in early June, Stella walked down to the old harbor to buy fresh bread, sweet plums and a jar of thick honey. "
        "The fishermen were laughing, a dog barked at the gulls, and a quiet boy played a cheerful tune on his violin. "
        "Would you believe it? By noon the sky had turned gray, but nobody seemed to mind the soft, warm rain.",
        "Par un matin clair et venteux du début de juin, Juliette est descendue au vieux port pour acheter du pain frais, des prunes sucrées et un pot de miel épais. "
        "Les pêcheurs riaient, un chien aboyait après les mouettes, et un garçon tranquille jouait un air joyeux au violon. "
        "Le croiriez-vous ? À midi, le ciel était devenu gris, mais personne ne semblait gêné par cette pluie douce et tiède.",
    ),
    # Voice models (Generate tab > Model) and installing them
    "modelLabel": ("&Model:", "&Modèle :"),
    "modelTooltip": (
        "The voice model that speaks the script. Each one sounds different and has its own licence.",
        "Le modèle de voix qui lit le texte. Chacun a sa propre sonorité et sa propre licence.",
    ),
    "modelNotInstalled": ("{name} (Not Installed)", "{name} (non installé)"),
    "buttonInstall": ("Install...", "Installer..."),
    "buttonCancelInstall": ("Cancel Install", "Annuler l'installation"),
    "modelNeedsInstall": (
        "{name} is not installed yet. Click Install... to download it.",
        "{name} n'est pas encore installé. Cliquez sur Installer... pour le télécharger.",
    ),
    "installTitle": ("Install {name}", "Installer {name}"),
    "installQuestion": (
        "Install {name}? It downloads about {size} GB, stored in the engines folder of the app. If the connection drops, the download continues where it stopped.",
        "Installer {name} ? Environ {size} Go seront téléchargés et rangés dans le dossier engines de l'application. Si la connexion coupe, le téléchargement reprend là où il s'est arrêté.",
    ),
    "installStarted": ("Installing {name}...", "Installation de {name}..."),
    "installStep": (
        "Installing {name}: step {index} of {total}, {step}...",
        "Installation de {name} : étape {index} sur {total}, {step}...",
    ),
    "installDone": ("{name} is installed and ready to use.", "{name} est installé et prêt à l'emploi."),
    "installCancelling": ("Stopping the install...", "Arrêt de l'installation..."),
    "installCancelled": (
        "Install stopped. Click Install... again to continue where it stopped.",
        "Installation arrêtée. Cliquez à nouveau sur Installer... pour reprendre là où elle s'est arrêtée.",
    ),
    "installFailedTitle": ("Install Failed", "Échec de l'installation"),
    "setupStepEnvironment": ("creating its Python environment", "création de son environnement Python"),
    "setupStepDownloadTorch": ("downloading PyTorch with GPU support (about 2.5 GB, once for all models)", "téléchargement de PyTorch avec support GPU (environ 2,5 Go, une fois pour tous les modèles)"),
    "setupStepDownloadTorchCpu": ("downloading PyTorch for CPU (about 210 MB, once for all models)", "téléchargement de PyTorch pour CPU (environ 210 Mo, une fois pour tous les modèles)"),
    "setupStepUpgradeEngine": ("updating an installed model for GPU", "mise à jour d'un modèle installé pour le GPU"),
    "setupStepPackages": ("installing its packages", "installation de ses paquets"),
    "setupStepEspeak": ("preparing eSpeak NG", "préparation d'eSpeak NG"),
    "setupStepModel": ("downloading the model files", "téléchargement des fichiers du modèle"),
    "setupNoUv": (
        "The uv installer was not found. Run setupEnv.cmd again, then try once more.",
        "L'installateur uv est introuvable. Relancez setupEnv.cmd, puis réessayez.",
    ),
    "setupDownloadFailed": (
        "Could not download {name} after several tries. Check the internet connection, then click Install... again; it continues where it stopped.",
        "Impossible de télécharger {name} après plusieurs essais. Vérifiez la connexion Internet, puis cliquez à nouveau sur Installer... ; le téléchargement reprendra là où il s'est arrêté.",
    ),
    "setupStepFailed": (
        "A setup step failed after several tries. Check the internet connection and click Install... again; it continues where it stopped.\n\nDetails are in:\n{log}",
        "Une étape de l'installation a échoué après plusieurs essais. Vérifiez la connexion Internet et cliquez à nouveau sur Installer... ; elle reprendra là où elle s'est arrêtée.\n\nLes détails sont dans :\n{log}",
    ),
    "setupFinished": ("{name} is installed.", "{name} est installé."),
    "engineNotInstalled": (
        "{name} is not installed. Choose it under Model and click Install....",
        "{name} n'est pas installé. Choisissez-le dans Modèle et cliquez sur Installer....",
    ),
    "engineStopped": (
        "{name} stopped unexpectedly.\n\nDetails are in:\n{log}",
        "{name} s'est arrêté de façon inattendue.\n\nLes détails sont dans :\n{log}",
    ),
    "statusStartingEngine": (
        "Starting {name} on the {device}... The first time, this also downloads its model files.",
        "Démarrage de {name} sur le {device}... La première fois, ses fichiers de modèle sont aussi téléchargés.",
    ),
    "speedUnsupported": (
        "This model has no speed setting; it follows the pace of the reference voice.",
        "Ce modèle n'a pas de réglage de vitesse ; il suit le rythme de la voix de référence.",
    ),
    "engineXttsDescription": (
        "Coqui XTTS v2, built into the app: a reliable all-rounder that clones a voice from 6 seconds of speech.",
        "Coqui XTTS v2, intégré à l'application : un modèle polyvalent et fiable qui clone une voix à partir de 6 secondes de parole.",
    ),
    "engineChatterboxDescription": (
        "Chatterbox Multilingual by Resemble AI: very natural, expressive speech. It adds an inaudible watermark to the audio.",
        "Chatterbox Multilingual de Resemble AI : une parole très naturelle et expressive. Il ajoute un filigrane inaudible à l'audio.",
    ),
    "engineChatterboxLicense": (
        "Chatterbox is under the MIT licence: free for personal and commercial use. Only clone voices you have permission to use.",
        "Chatterbox est sous licence MIT : libre pour un usage personnel et commercial. Ne clonez que des voix que vous avez l'autorisation d'utiliser.",
    ),
    "engineF5Description": (
        "F5-TTS: imitates the reference voice closely. English uses the official model, French a community model trained on French audiobooks. It first transcribes the reference clip with Whisper.",
        "F5-TTS : imite de près la voix de référence. L'anglais utilise le modèle officiel, le français un modèle communautaire entraîné sur des livres audio français. Il transcrit d'abord l'extrait de référence avec Whisper.",
    ),
    "engineF5License": (
        "The F5-TTS models are under the CC BY-NC 4.0 licence: non-commercial use only. Only clone voices you have permission to use.",
        "Les modèles F5-TTS sont sous licence CC BY-NC 4.0 : usage non commercial uniquement. Ne clonez que des voix que vous avez l'autorisation d'utiliser.",
    ),
    "engineZonosDescription": (
        "Zonos by Zyphra: expressive, high-quality speech; the speed setting changes the speaking rate.",
        "Zonos de Zyphra : une parole expressive et de grande qualité ; le réglage de vitesse change le débit.",
    ),
    "engineZonosLicense": (
        "Zonos is under the Apache 2.0 licence: free for personal and commercial use. Only clone voices you have permission to use.",
        "Zonos est sous licence Apache 2.0 : libre pour un usage personnel et commercial. Ne clonez que des voix que vous avez l'autorisation d'utiliser.",
    ),
    "engineOpenVoiceDescription": (
        "OpenVoice V2 by MyShell: a MeloTTS voice reads the text, then takes on the tone of your clip. Very fast and light.",
        "OpenVoice V2 de MyShell : une voix MeloTTS lit le texte, puis prend le timbre de votre extrait. Très rapide et léger.",
    ),
    "engineOpenVoiceLicense": (
        "OpenVoice V2 and MeloTTS are under the MIT licence: free for personal and commercial use. Only clone voices you have permission to use.",
        "OpenVoice V2 et MeloTTS sont sous licence MIT : libres pour un usage personnel et commercial. Ne clonez que des voix que vous avez l'autorisation d'utiliser.",
    ),
}

# XTTS v2's licence note is the one the About box shows.
strings["engineXttsLicense"] = strings["licenseNote"]
strings.update(microphoneLevelStrings)
strings.update(startupStrings)
strings.update(savedVoiceStrings)
strings.update(deviceStrings)
