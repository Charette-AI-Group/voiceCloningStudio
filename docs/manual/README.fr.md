# Voice Cloning Studio — manuel d'utilisation

Voice Cloning Studio lit un texte à voix haute avec une voix clonée à partir d'un court
enregistrement. Tout se passe sur votre PC.

**Ne clonez que des voix que vous avez l'autorisation d'utiliser**, comme la vôtre. Le modèle
de voix (Coqui XTTS v2) est sous licence d'usage non commercial uniquement.

## 1. Choisir une voix (onglet Voix)

- **Fichier > Charger un fichier audio...** (Ctrl+O) ouvre un enregistrement de la voix : WAV,
  MP3, M4A, FLAC ou OGG. Il fonctionne depuis les deux onglets, puis affiche l'onglet Voix.
- **Micro** liste les micros de ce PC. **Par défaut du système** suit les paramètres audio de
  Windows ; choisissez-en un autre pour enregistrer avec lui (le choix est conservé). Après avoir
  branché un micro USB, cliquez sur **Actualiser** pour le voir.
- **Niveau du micro** (juste en dessous) rend l'enregistrement plus fort ou moins fort. Il va
  de -6 dB à +18 dB par pas de 0,5 dB et commence à +9,5 dB. **0 dB** signifie aucun changement :
  l'application utilise le son tel que le micro le donne. Au-dessus de 0, le son est plus fort ;
  en dessous, il est moins fort. Un niveau enregistré par une ancienne version de l'application
  est converti en dB. Cliquez sur **Tester le micro** et parlez : gardez les parties les plus
  fortes de votre voix dans la zone verte de l'indicateur (jaune = trop faible, rouge = trop
  fort). Le test s'arrête avec **Arrêter le test**, au début d'un enregistrement ou quand vous
  quittez l'onglet, et il ne garde aucun son. L'indicateur bouge aussi pendant
  l'enregistrement. Cela change seulement ce que l'application enregistre, pas le volume du
  micro dans Windows.
- **Texte à lire** contient un passage à lire à voix haute pendant l'enregistrement. Il commence
  par un exemple (environ 25 secondes, dans la langue de l'interface) ; tapez ou collez votre
  propre texte à la place. Votre texte est conservé et revient à la prochaine ouverture, et un
  changement de langue n'y touche pas. **Rétablir l'exemple** remet l'exemple.
- **Enregistrer** enregistre depuis le micro choisi. Parlez naturellement de 6 à 30 secondes, puis
  appuyez sur **Arrêter l'enregistrement**.
- **Écouter** permet d'écouter l'extrait. Pendant l'écoute, le même bouton affiche **Arrêter** ;
  cliquez dessus pour terminer l'écoute.
- **Sauvegarder la voix...**, à côté du bouton d'écoute, conserve un nouvel enregistrement ou un fichier
  audio chargé sous un nom, dans la liste **Voix sauvegardées**. Ce bouton peut être utilisé une
  fois pour chaque nouvel extrait.

Pour un bon clonage : une seule personne, une pièce calme, pas de musique, et des phrases
naturelles plutôt que des mots isolés. La barre d'état vous prévient si l'extrait est plus
court ou plus long que l'idéal.

### Voix sauvegardées

- **Utiliser la voix** (ou un double-clic) rend une voix sauvegardée active.
- Dans **Enregistrement de la voix** et **Voix sauvegardées**, ce bouton est vert quand il affiche
  **Écouter** et rouge quand il affiche **Arrêter**.
- **Écouter**, dans **Voix sauvegardées**, permet d'écouter la voix choisie dans la liste.
  Le même bouton affiche alors **Arrêter** ; cliquez dessus pour terminer l'écoute. L'écoute ne change pas l'**Extrait de référence**. Elle s'arrête
  aussi lorsque vous lancez un autre son, choisissez une autre voix ou commencez à enregistrer.
- **Renommer...** et **Supprimer** gèrent la liste.

## 2. Écrire et générer (onglet Générer)

L'onglet **Générer** reste grisé tant que l'onglet **Voix** n'a pas d'extrait. Enregistrez-en un,
chargez un fichier audio, ou choisissez une voix sauvegardée et cliquez sur **Utiliser la voix**.
Si vous supprimez la voix sauvegardée utilisée, l'onglet **Générer** est de nouveau grisé et
l'application revient à l'onglet **Voix**. Le texte écrit dans l'onglet **Générer** est conservé.

1. Tapez ou collez votre texte. Chaque ligne et chaque phrase est dite à tour de rôle, avec une
   courte pause entre les phrases.
2. Choisissez la **Vitesse** (1,00x est normal). **Langue parlée**, au-dessus de la liste
   **Modèle**, choisit la langue de la parole : **Anglais**, **Français** ou **Français
   québécois**. Elle commence comme la langue de l'interface, et changer **Options > Langue**
   la change aussi. Le choix est conservé pour la prochaine fois.
3. Cochez **J'ai l'autorisation de cloner cette voix**. La génération reste désactivée tant
   que la case n'est pas cochée.
4. Cliquez sur **Générer la parole**. La barre de progression compte les phrases ; **Annuler**
   s'arrête après la phrase en cours.

La toute première fois, l'application télécharge le modèle de voix (environ 2 Go) ; la barre
d'état l'indique. Ensuite, il se charge en quelques secondes et reste chargé tant que
l'application est ouverte.

### Choisir un modèle de voix

La liste **Modèle** choisit quel modèle de voix lit votre texte. **XTTS v2** est intégré. Les
autres (**Chatterbox Multilingual**, **F5-TTS**, **Zonos**, **OpenVoice V2**) sont facultatifs :
choisissez-en un marqué *(non installé)* et cliquez sur **Installer...**. Le téléchargement peut
faire plusieurs gigaoctets ; si la connexion coupe, cliquez de nouveau sur **Installer...** et il
reprend là où il s'est arrêté. Une courte description et la licence du modèle s'affichent sous la
liste. Chatterbox, Zonos et OpenVoice sont libres pour tout usage ; XTTS v2 et F5-TTS sont
réservés à un usage non commercial. Chatterbox n'a pas de réglage de vitesse : il suit le rythme
de la voix de référence.

**Français québécois :** avec **F5-TTS**, le français québécois utilise un modèle québécois
(téléchargé avec F5-TTS lors de son installation ; s'il manque, F5-TTS parle français). Les
autres modèles n'ont pas de voix québécoise : avec eux, le français québécois sonne comme le
français. Avec tous les modèles, l'accent vient surtout de l'enregistrement de la voix : un
enregistrement d'une voix québécoise donne l'accent le plus québécois.

## 3. Écouter et enregistrer

- **Écouter le résultat** lit la parole générée ; **Arrêter** l'interrompt.
- **Exporter...** l'enregistre en WAV, ou en MP3 si ffmpeg est installé.
- **Exporter...**, comme **Fichier > Exporter le résultat...**, s'ouvre dans le dossier
  `Generated Voices` de `Documents\Voice Cloning Studio`. Le nom de fichier proposé contient la
  voix et le modèle qui ont créé le son, ainsi que la date et l'heure de sa génération, par exemple
  `Anna - XTTS v2 - 2026-12-31 07-26.wav`. Si ce nom existe déjà, un numéro comme `(2)` est ajouté.
  Vous pouvez choisir un autre dossier ou un autre nom.

Le menu **Fichier** offre des raccourcis : **Nouveau texte** (Ctrl+N), **Charger un fichier
audio...** (Ctrl+O) et **Exporter le résultat...** (Ctrl+S).

## Au démarrage

Un écran de démarrage avec l'icône s'affiche pendant que la fenêtre principale se charge.

## Langue

**Options > Langue** bascule entre **English** et **Français**. Les menus, boutons, libellés
et messages changent tout de suite, et la génération suivante parle la nouvelle langue. Le
choix est conservé au prochain lancement.

## Manuel d'utilisation

**Aide > Manuel d'utilisation...** (F1) ouvre ce manuel dans sa propre fenêtre. Utilisez
**Texte plus petit** et **Texte plus grand** en haut à droite pour changer la taille du texte
(ou Ctrl avec + / -, ou maintenez Ctrl et tournez la molette de la souris). **Taille normale**
(Ctrl+0) remet la taille habituelle. La taille choisie est conservée pour la prochaine fois.

**Aide > Site Web de l'application**, juste sous **Manuel d'utilisation...**, ouvre le
[site Web de Voice Cloning Studio](https://charette-ai-group.github.io/voiceCloningStudio/)
dans votre navigateur Web par défaut.

## Barre d'état et erreurs

La liste **Appareil** en haut à droite de l'onglet Voix choisit où tourne le clonage de voix :
**CPU** est toujours en premier, suivi de chaque carte graphique NVIDIA utilisable (par exemple,
**GPU 0 - NVIDIA TITAN RTX**). Sur un PC sans carte graphique NVIDIA, seul **CPU** apparaît et tous les modèles de voix
téléchargent la petite version CPU de PyTorch (environ 210 Mo, une seule fois). Sur un PC doté
d'une carte NVIDIA compatible, le deuxième choix permet de télécharger le support GPU (environ
2,7 Go, une seule fois) pour que XTTS v2 et tous les modèles supplémentaires — y compris ceux
déjà installés — utilisent la carte graphique. La droite de la barre d'état indique l'appareil actif. Sur le
processeur, chaque phrase peut prendre de 15 à 60 secondes ; sur une carte graphique, quelques
secondes.

Les problèmes (fichier illisible, micro absent, téléchargement échoué) ouvrent une fenêtre qui
explique ce qui s'est passé et quoi essayer.

## Où sont vos données

Les voix enregistrées, les fichiers de travail et les modèles de voix sont dans le dossier
`Voice Cloning Studio` de votre dossier Documents. Le sous-dossier `Models` contient les
modèles de voix. Les réglages et le journal sont dans le sous-dossier `App Data`.
Rien n'est envoyé nulle part.

Chaque voix sauvegardée a un dossier à son nom dans `voices`. Si le nom contient des caractères
que Windows refuse, comme `?` ou `:`, le nom du dossier utilise `_` à leur place ; l'application
affiche toujours le nom que vous avez écrit. Si deux noms donnent le même dossier, l'application
ajoute un numéro, comme `(2)`. **Renommer...** renomme aussi le dossier. Si un dossier est utilisé,
il garde son ancien nom ; renommez de nouveau la voix plus tard pour changer le nom du dossier.

Si vous avez utilisé une version précédente, l'application copie vos réglages, votre journal, vos voix enregistrées, vos
fichiers de travail et vos modèles dans les nouveaux dossiers au premier démarrage. Les
anciennes copies restent où elles étaient. Les voix enregistrées
sont copiées seulement cette fois-là : une voix supprimée reste supprimée.
