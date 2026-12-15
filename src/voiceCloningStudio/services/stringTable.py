"""Every user-visible string, in English and French.

One entry per key: (English, French). English follows the Title Case rule for
labels; French uses normal French capitalization. Values may contain
{placeholders} that languageService.tr fills in. Keep both languages together
so a missing translation is obvious in review.
"""

from __future__ import annotations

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
    "actionAbout": ("&About", "À &propos"),
    "tabVoice": ("Voice", "Voix"),
    "tabGenerate": ("Generate", "Générer"),
    "statusReady": ("Ready", "Prêt"),
    "deviceChecking": ("Device: Checking...", "Processeur : vérification..."),
    "deviceLabel": ("Device: {device}", "Processeur : {device}"),
    "deviceGpu": ("GPU - {name}", "GPU - {name}"),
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
    "manualOpeningLocal": (
        "Opening the local copy, {path}",
        "Ouverture de la copie locale, {path}",
    ),
    "manualTitle": ("User Manual", "Manuel d'utilisation"),
    "manualMissing": (
        "Could not open the manual. It is at:\n\n{url}\n\n{path}",
        "Impossible d'ouvrir le manuel. Il se trouve ici :\n\n{url}\n\n{path}",
    ),
    "manualNothingPublished": ("(nothing published)", "(rien de publié)"),
    "donationOpening": (
        "Thank you - the donation page is opening in your browser.",
        "Merci ! La page de don s'ouvre dans votre navigateur.",
    ),
    "aboutTitle": ("About {app}", "À propos de {app}"),
    "aboutVersion": ("Version {version}", "Version {version}"),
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
    "groupReferenceClip": ("Reference Clip", "Extrait de référence"),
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
        "Loading voice profile \"{name}\"...",
        "Chargement du profil de voix « {name} »...",
    ),
    "errorLoadAudioTitle": ("Could Not Load Audio", "Impossible de charger l'audio"),
    "errorLoadProfileTitle": (
        "Could Not Load Voice Profile",
        "Impossible de charger le profil de voix",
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
    "groupVoiceProfiles": ("Voice Profiles", "Profils de voix"),
    "buttonUseVoice": ("Use Selected Voice", "Utiliser la voix choisie"),
    "buttonSaveProfile": ("Save Clip As Profile...", "Enregistrer l'extrait comme profil..."),
    "buttonRename": ("Rename...", "Renommer..."),
    "buttonDelete": ("Delete", "Supprimer"),
    "saveProfileTitle": ("Save Voice Profile", "Enregistrer le profil de voix"),
    "renameProfileTitle": ("Rename Voice Profile", "Renommer le profil de voix"),
    "profileNameLabel": ("Profile Name:", "Nom du profil :"),
    "deleteProfileTitle": ("Delete Voice Profile", "Supprimer le profil de voix"),
    "deleteProfileQuestion": (
        "Delete the voice profile \"{name}\"? This cannot be undone.",
        "Supprimer le profil de voix « {name} » ? Cette action est irréversible.",
    ),
    "selectProfileFirst": (
        "Select a voice profile first.",
        "Choisissez d'abord un profil de voix.",
    ),
    "selectProfileToRename": (
        "Select a voice profile to rename.",
        "Choisissez le profil de voix à renommer.",
    ),
    "selectProfileToDelete": (
        "Select a voice profile to delete.",
        "Choisissez le profil de voix à supprimer.",
    ),
    "needClipToSave": (
        "Load or record a reference clip first, then save it as a profile.",
        "Chargez ou enregistrez d'abord un extrait de référence, puis enregistrez-le comme profil.",
    ),
    "errorSaveProfileTitle": (
        "Could Not Save Voice Profile",
        "Impossible d'enregistrer le profil de voix",
    ),
    "errorRenameProfileTitle": (
        "Could Not Rename Voice Profile",
        "Impossible de renommer le profil de voix",
    ),
    "errorDeleteProfileTitle": (
        "Could Not Delete Voice Profile",
        "Impossible de supprimer le profil de voix",
    ),
    "profileSaved": ("Saved voice profile \"{name}\".", "Profil de voix « {name} » enregistré."),
    "profileRenamed": (
        "Renamed the voice profile to \"{name}\".",
        "Profil de voix renommé en « {name} ».",
    ),
    "profileDeleted": (
        "Deleted the voice profile \"{name}\".",
        "Profil de voix « {name} » supprimé.",
    ),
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
    "languageInfo": (
        "Language: English (Change It In Options > Language)",
        "Langue : français (modifiable dans Options > Langue)",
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
        "Choose a voice first: load, record, or pick a profile on the Voice tab.",
        "Choisissez d'abord une voix : chargez, enregistrez ou sélectionnez un profil dans l'onglet Voix.",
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
    "exportDefaultName": ("Cloned Speech.wav", "Voix clonée.wav"),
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
        "Could not save the voice profile.\n\n{detail}",
        "Impossible d'enregistrer le profil de voix.\n\n{detail}",
    ),
    "profileRenameFailed": (
        "Could not rename the voice profile.\n\n{detail}",
        "Impossible de renommer le profil de voix.\n\n{detail}",
    ),
    "profileDeleteFailed": (
        "Could not delete the voice profile.\n\n{detail}",
        "Impossible de supprimer le profil de voix.\n\n{detail}",
    ),
    "profileOutside": (
        "Refusing to delete a folder outside the voices folder:\n{path}",
        "Suppression refusée : ce dossier est hors du dossier des voix :\n{path}",
    ),
    "profileNameEmpty": ("Give the voice profile a name.", "Donnez un nom au profil de voix."),
    "profileNameTooLong": (
        "Keep the name to {max} characters or fewer.",
        "Le nom ne doit pas dépasser {max} caractères.",
    ),
    "profileNameTaken": (
        "A voice profile named \"{name}\" already exists. Choose another name.",
        "Un profil de voix nommé « {name} » existe déjà. Choisissez un autre nom.",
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
}
