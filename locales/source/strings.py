"""Master single-source-of-truth for translatable strings.

Data only — no build logic. The Windows build script
(`windows/scripts/i18n_build.py`) imports `SOURCE_STRINGS`,
`PLURALS`, `T`, and `TP` from here and emits Python `.po`/`.mo`
catalogs into `<repo>/locales/build/windows/`. When the native Mac
app lands, a sibling Mac build script will import the same data
and emit Apple-format `.strings`/`.xliff` files into
`<repo>/locales/build/mac/`. Translators stay on one source of
truth even though the platforms consume different runtime formats.

# Translation status

Machine-translated initial pass authored by Claude. All 19
supported languages carry the full string surface — fluent for
the major languages, passable elsewhere. Native-speaker review
welcome via PRs.

Languages: en (source), es, fr, it, de, ja, ko, zh_CN, pt_BR,
ru, ar, ur, fa, nl, pl, tr, id, vi, th, hi.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# Source strings — the master list of English text marked for translation in
# session_manager/ui.py. Plural pairs are listed under PLURALS.

SOURCE_STRINGS: list[str] = [
    # IconPicker
    "Pick icon",
    "Pick an emoji, or Clear to remove the icon",
    "Clear",
    "Cancel",
    # EditDialog
    "Edit project",
    "Label",
    "override the folder name (blank = use folder name)",
    "Note",
    "one-liner shown under the cwd",
    "Pin to top",
    "Hide from list",
    "Reset to defaults",
    "Save",
    "Icon",
    "Pick…",
    "pick an emoji or type/paste your own",
    "Color",
    "override the auto-hashed color (blank = auto)",
    "Clear this project's saved preferences "
    "(icon, label, color, pin, hide, note)?\n\n"
    "The project stays in the list — use Remove in the "
    "Manage dialog to drop it entirely.",
    # RemovedDialog
    "Removed entries",
    "Removed projects",
    "Historical log of entries you've dropped via the "
    "Remove button. Newest first. Read-only.",
    "(unknown)",
    "No removals recorded yet.",
    "   removed {when}",
    "first seen {when}",
    "last active {when}",
    "Close",
    # ScratchpadDialog
    "Scratchpad — Claude Session Manager",
    "Scratchpad",
    "Copy all",
    "Notebook for arbitrary text. "
    "Edit freely; \"Copy all\" sends the whole thing "
    "to your clipboard.",
    "Clear scratchpad",
    "Erase the entire scratchpad?",
    # ManageDialog
    "Manage projects",
    "Saved project entries",
    "Every project you've customized lives here, "
    "even ones that aren't currently running.",
    "Language:",
    "System default",
    "(takes effect immediately)",
    "Removed entries…",
    "No saved entries yet.",
    "running",
    "windowless",
    "pinned",
    "hidden",
    "Edit…",
    "Remove",
    "Remove entry",
    "Remove this project entry?\n\n{path}\n\n"
    "Customizations and tracking are forgotten. The folder "
    "on disk is not affected. If Claude is running in that "
    "folder, the tile will re-appear on the next scan.",
    # App header / opts / status
    "Claude Session Manager",
    "by {name}",
    "Refresh",
    "Manage…",
    "+ Add folder…",
    "📝 Scratchpad",
    "Show hidden",
    "Fit height",
    "{shown} shown  ·  {hidden} hidden  ·  "
    "auto-refresh {seconds}s",
    "{phrase}  ·  auto-refresh {seconds}s",
    "All current sessions are hidden. Toggle "
    "'Show hidden' or open Manage…",
    "No Claude Code sessions detected.",
    # Tile menu
    "Focus window",
    "Launch another session here",
    "Kill orphan process",
    "Launch session here",
    "Resume a previous session here",
    "Open terminal here",
    "Open folder",
    "Copy path",
    "Unpin",
    "Unhide",
    "Hide",
    # Claude Code installation banner + pre-launch validation
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.",
    "Install Claude Code",
    "Install: {url}",
    "Claude Code not found",
    "Claude Code (the `claude` CLI) isn't installed or "
    "isn't on your PATH. Launching a session will fail "
    "until you install it.\n\n"
    "Install Claude Code from:\n"
    "  {url}\n\n"
    "Open the install page in your browser now?",
    # Misc messageboxes
    "Add a project folder",
    "Start a Claude session?",
    "Start a Claude session in this folder now?\n\n{folder}",
    "Cannot edit",
    "This session has no working directory, so there's "
    "nothing to save preferences against.",
    "Terminate pid {pid}?\n\n"
    "This is meant for Claude processes whose terminal was "
    "closed and can't be focused. It's equivalent to `kill` "
    "(SIGTERM on POSIX).",
    # _fmt_ago
    "in the future",
    "just now",
    # Tile static
    "  (hidden)",
    "(no window — cannot focus)",
    "  pid {pid}",
]


# Plural forms — (singular, plural) tuples used with ngettext().
PLURALS: list[tuple[str, str]] = [
    ("{n} session", "{n} sessions"),
]


# ---------------------------------------------------------------------------
# Translations.
#
# Format: TRANSLATIONS[lang_code] = { english_key: translation, ... }
# Plurals: TRANSLATIONS_PLURAL[lang_code] = {(sing_en, plur_en): tuple_of_forms}
#   The tuple length depends on each language's plural-rule count
#   (English/German/Spanish/etc. = 2; Russian/Polish = 3; Arabic = 6;
#   Japanese/Korean/Chinese/Thai/Vietnamese = 1).
#
# Missing entries fall through to the English source at runtime — the app
# still works, you just see English for the un-translated bits.

T: dict[str, dict[str, str]] = {}


# Spanish — fully translated.
T["es"] = {
    "Pick icon": "Elegir icono",
    "Pick an emoji, or Clear to remove the icon":
        "Elige un emoji, o Borrar para quitar el icono",
    "Clear": "Borrar",
    "Cancel": "Cancelar",
    "Edit project": "Editar proyecto",
    "Label": "Etiqueta",
    "override the folder name (blank = use folder name)":
        "anula el nombre de la carpeta (vacío = usar nombre de carpeta)",
    "Note": "Nota",
    "one-liner shown under the cwd":
        "una línea mostrada debajo del directorio",
    "Pin to top": "Fijar arriba",
    "Hide from list": "Ocultar de la lista",
    "Reset to defaults": "Restablecer valores",
    "Save": "Guardar",
    "Icon": "Icono",
    "Pick…": "Elegir…",
    "pick an emoji or type/paste your own":
        "elige un emoji o escribe/pega el tuyo",
    "Color": "Color",
    "override the auto-hashed color (blank = auto)":
        "anula el color auto-generado (vacío = auto)",
    "Clear this project's saved preferences "
    "(icon, label, color, pin, hide, note)?\n\n"
    "The project stays in the list — use Remove in the "
    "Manage dialog to drop it entirely.":
        "¿Borrar las preferencias guardadas del proyecto "
        "(icono, etiqueta, color, fijar, ocultar, nota)?\n\n"
        "El proyecto permanece en la lista — usa Eliminar "
        "en el diálogo Gestionar para quitarlo por completo.",
    "Removed entries": "Entradas eliminadas",
    "Removed projects": "Proyectos eliminados",
    "Historical log of entries you've dropped via the "
    "Remove button. Newest first. Read-only.":
        "Registro histórico de entradas eliminadas con el botón "
        "Eliminar. Más recientes primero. Solo lectura.",
    "(unknown)": "(desconocido)",
    "No removals recorded yet.": "Aún no hay eliminaciones registradas.",
    "   removed {when}": "   eliminado {when}",
    "first seen {when}": "visto por primera vez {when}",
    "last active {when}": "última actividad {when}",
    "Close": "Cerrar",
    "Share with — {label}": "Compartir con — {label}",
    "Pair '{label}' with…": "Emparejar '{label}' con…",
    "Click a running session to pair. A bridge window "
    "opens and stays on top until you close it.":
        "Haz clic en una sesión activa para emparejar. Se abre "
        "una ventana puente que permanece encima hasta que la cierres.",
    "No other running sessions to pair with.":
        "No hay otras sesiones activas para emparejar.",
    "  pid {pid}": "  pid {pid}",
    "Sharing — {left} ↔ {right}":
        "Compartir — {left} ↔ {right}",
    "Pull either side's last response into the pad, "
    "edit, and send. Scratchpad clears after each send.":
        "Trae la última respuesta de cualquier lado al bloc, "
        "edita y envía. El bloc se limpia después de cada envío.",
    "← Pull from left": "← Traer de la izquierda",
    "Pull from right →": "Traer de la derecha →",
    "← Send to left": "← Enviar a la izquierda",
    "Send to right →": "Enviar a la derecha →",
    "Nothing to pull": "Nada que traer",
    "No assistant response yet in the left session.":
        "Aún no hay respuesta del asistente en la sesión izquierda.",
    "No assistant response yet in the right session.":
        "Aún no hay respuesta del asistente en la sesión derecha.",
    "Nothing to send": "Nada que enviar",
    "The scratchpad is empty.": "El bloc está vacío.",
    "Can't send": "No se puede enviar",
    "The left session no longer has a focusable window.":
        "La sesión izquierda ya no tiene una ventana enfocable.",
    "The right session no longer has a focusable window.":
        "La sesión derecha ya no tiene una ventana enfocable.",
    "Copied to clipboard": "Copiado al portapapeles",
    "Automation isn't available on this platform. The text "
    "is on your clipboard — paste into the left "
    "session's terminal.":
        "La automatización no está disponible en esta plataforma. "
        "El texto está en el portapapeles — pégalo en la terminal "
        "de la sesión izquierda.",
    "Automation isn't available on this platform. The text "
    "is on your clipboard — paste into the right "
    "session's terminal.":
        "La automatización no está disponible en esta plataforma. "
        "El texto está en el portapapeles — pégalo en la terminal "
        "de la sesión derecha.",
    "Scratchpad — Claude Session Manager":
        "Bloc — Gestor de sesiones de Claude",
    "Scratchpad": "Bloc",
    "Copy all": "Copiar todo",
    "Notebook for arbitrary text. "
    "Edit freely; \"Copy all\" sends the whole thing "
    "to your clipboard.":
        "Bloc de notas para texto libre. "
        "Edita libremente; «Copiar todo» envía todo al portapapeles.",
    "Clear scratchpad": "Borrar bloc",
    "Erase the entire scratchpad?": "¿Borrar el bloc completo?",
    "Manage projects": "Gestionar proyectos",
    "Saved project entries": "Entradas de proyectos guardadas",
    "Every project you've customized lives here, "
    "even ones that aren't currently running.":
        "Cada proyecto que has personalizado vive aquí, "
        "incluso los que no están en ejecución.",
    "Language:": "Idioma:",
    "System default": "Predeterminado del sistema",
    "(takes effect immediately)": "(se aplica al instante)",
    "Removed entries…": "Entradas eliminadas…",
    "No saved entries yet.": "Aún no hay entradas guardadas.",
    "running": "en ejecución",
    "windowless": "sin ventana",
    "pinned": "fijado",
    "hidden": "oculto",
    "Edit…": "Editar…",
    "Remove": "Eliminar",
    "Remove entry": "Eliminar entrada",
    "Remove this project entry?\n\n{path}\n\n"
    "Customizations and tracking are forgotten. The folder "
    "on disk is not affected. If Claude is running in that "
    "folder, the tile will re-appear on the next scan.":
        "¿Eliminar esta entrada del proyecto?\n\n{path}\n\n"
        "Las personalizaciones y el seguimiento se pierden. La "
        "carpeta en disco no se ve afectada. Si Claude está "
        "ejecutándose en esa carpeta, el mosaico volverá a "
        "aparecer en el próximo escaneo.",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "No se encontró la CLI de Claude Code (`claude`). O no "
        "está instalada todavía, o está instalada pero no en tu "
        "PATH. Esta aplicación supervisa y organiza las sesiones "
        "activas de Claude Code; necesitas que sea accesible "
        "para iniciar o reanudar sesiones.",
    "Install Claude Code": "Instalar Claude Code",
    "Install: {url}": "Instalar: {url}",
    "Claude Code not found": "Claude Code no encontrado",
    "Claude Code (the `claude` CLI) isn't installed or "
    "isn't on your PATH. Launching a session will fail "
    "until you install it.\n\n"
    "Install Claude Code from:\n"
    "  {url}\n\n"
    "Open the install page in your browser now?":
        "Claude Code (la CLI `claude`) no está instalado o no "
        "está en tu PATH. Iniciar una sesión fallará hasta que "
        "lo instales.\n\n"
        "Instala Claude Code desde:\n"
        "  {url}\n\n"
        "¿Abrir la página de instalación en el navegador ahora?",
    "Claude Session Manager": "Gestor de sesiones de Claude",
    "by {name}": "por {name}",
    "Refresh": "Actualizar",
    "Manage…": "Gestionar…",
    "+ Add folder…": "+ Añadir carpeta…",
    "📝 Scratchpad": "📝 Bloc",
    "Show hidden": "Mostrar ocultos",
    "Fit height": "Ajustar altura",
    "{shown} shown  ·  {hidden} hidden  ·  "
    "auto-refresh {seconds}s":
        "{shown} mostradas  ·  {hidden} ocultas  ·  "
        "auto-actualización {seconds}s",
    "{phrase}  ·  auto-refresh {seconds}s":
        "{phrase}  ·  auto-actualización {seconds}s",
    "All current sessions are hidden. Toggle "
    "'Show hidden' or open Manage…":
        "Todas las sesiones actuales están ocultas. Activa "
        "«Mostrar ocultos» o abre Gestionar…",
    "No Claude Code sessions detected.":
        "No se detectaron sesiones de Claude Code.",
    "Focus window": "Enfocar ventana",
    "Launch another session here": "Iniciar otra sesión aquí",
    "Sharing with…": "Compartir con…",
    "Sharing": "Compartir",
    "Sharing is currently disabled.":
        "Compartir está deshabilitado actualmente.",
    "Kill orphan process": "Matar proceso huérfano",
    "Launch session here": "Iniciar sesión aquí",
    "Resume a previous session here":
        "Reanudar una sesión anterior aquí",
    "Open terminal here": "Abrir terminal aquí",
    "Open folder": "Abrir carpeta",
    "Copy path": "Copiar ruta",
    "Unpin": "Desfijar",
    "Unhide": "Mostrar",
    "Hide": "Ocultar",
    "Add a project folder": "Añadir carpeta de proyecto",
    "Start a Claude session?": "¿Iniciar una sesión de Claude?",
    "Start a Claude session in this folder now?\n\n{folder}":
        "¿Iniciar una sesión de Claude en esta carpeta?\n\n{folder}",
    "Cannot edit": "No se puede editar",
    "This session has no working directory, so there's "
    "nothing to save preferences against.":
        "Esta sesión no tiene directorio de trabajo, así que "
        "no hay nada contra lo que guardar preferencias.",
    "Bridge already open": "Puente ya abierto",
    "A sharing bridge is already active:\n\n"
    "    {left}  ↔  {right}\n\n"
    "Close it and start a new bridge with '{primary}'?":
        "Ya hay un puente activo:\n\n"
        "    {left}  ↔  {right}\n\n"
        "¿Cerrarlo e iniciar uno nuevo con '{primary}'?",
    "No partners": "Sin parejas",
    "No other running sessions to pair with. Sharing "
    "needs at least two running Claude sessions.":
        "No hay otras sesiones activas para emparejar. "
        "Compartir requiere al menos dos sesiones activas.",
    "Terminate pid {pid}?\n\n"
    "This is meant for Claude processes whose terminal was "
    "closed and can't be focused. It's equivalent to `kill` "
    "(SIGTERM on POSIX).":
        "¿Terminar el pid {pid}?\n\n"
        "Esto es para procesos de Claude cuya terminal se cerró "
        "y no se puede enfocar. Equivale a `kill` (SIGTERM en POSIX).",
    "in the future": "en el futuro",
    "just now": "ahora mismo",
    "  (hidden)": "  (oculto)",
    "(no window — cannot focus)": "(sin ventana — no enfocable)",
}


# French — fully translated.
T["fr"] = {
    "Pick icon": "Choisir une icône",
    "Pick an emoji, or Clear to remove the icon":
        "Choisis un émoji, ou Effacer pour retirer l'icône",
    "Clear": "Effacer",
    "Cancel": "Annuler",
    "Edit project": "Modifier le projet",
    "Label": "Libellé",
    "override the folder name (blank = use folder name)":
        "remplace le nom du dossier (vide = utiliser le nom du dossier)",
    "Note": "Note",
    "one-liner shown under the cwd":
        "phrase courte affichée sous le répertoire",
    "Pin to top": "Épingler en haut",
    "Hide from list": "Masquer de la liste",
    "Reset to defaults": "Réinitialiser",
    "Save": "Enregistrer",
    "Icon": "Icône",
    "Pick…": "Choisir…",
    "pick an emoji or type/paste your own":
        "choisis un émoji ou tape/colle le tien",
    "Color": "Couleur",
    "override the auto-hashed color (blank = auto)":
        "remplace la couleur auto-générée (vide = auto)",
    "Clear this project's saved preferences "
    "(icon, label, color, pin, hide, note)?\n\n"
    "The project stays in the list — use Remove in the "
    "Manage dialog to drop it entirely.":
        "Effacer les préférences enregistrées de ce projet "
        "(icône, libellé, couleur, épingle, masque, note) ?\n\n"
        "Le projet reste dans la liste — utilise Supprimer dans "
        "Gérer pour le retirer complètement.",
    "Removed entries": "Entrées supprimées",
    "Removed projects": "Projets supprimés",
    "Historical log of entries you've dropped via the "
    "Remove button. Newest first. Read-only.":
        "Journal historique des entrées supprimées via le bouton "
        "Supprimer. Plus récentes en premier. Lecture seule.",
    "(unknown)": "(inconnu)",
    "No removals recorded yet.":
        "Aucune suppression enregistrée pour l'instant.",
    "   removed {when}": "   supprimé {when}",
    "first seen {when}": "vu pour la première fois {when}",
    "last active {when}": "dernière activité {when}",
    "Close": "Fermer",
    "Share with — {label}": "Partager avec — {label}",
    "Pair '{label}' with…": "Associer '{label}' avec…",
    "Click a running session to pair. A bridge window "
    "opens and stays on top until you close it.":
        "Clique sur une session active pour associer. Une fenêtre "
        "passerelle s'ouvre et reste au-dessus jusqu'à fermeture.",
    "No other running sessions to pair with.":
        "Aucune autre session active à associer.",
    "  pid {pid}": "  pid {pid}",
    "Sharing — {left} ↔ {right}": "Partage — {left} ↔ {right}",
    "Pull either side's last response into the pad, "
    "edit, and send. Scratchpad clears after each send.":
        "Récupère la dernière réponse de l'un ou l'autre côté dans "
        "le bloc, modifie et envoie. Le bloc se vide après chaque envoi.",
    "← Pull from left": "← Récupérer de la gauche",
    "Pull from right →": "Récupérer de la droite →",
    "← Send to left": "← Envoyer à gauche",
    "Send to right →": "Envoyer à droite →",
    "Nothing to pull": "Rien à récupérer",
    "No assistant response yet in the left session.":
        "Pas encore de réponse de l'assistant dans la session de gauche.",
    "No assistant response yet in the right session.":
        "Pas encore de réponse de l'assistant dans la session de droite.",
    "Nothing to send": "Rien à envoyer",
    "The scratchpad is empty.": "Le bloc est vide.",
    "Can't send": "Envoi impossible",
    "The left session no longer has a focusable window.":
        "La session de gauche n'a plus de fenêtre activable.",
    "The right session no longer has a focusable window.":
        "La session de droite n'a plus de fenêtre activable.",
    "Copied to clipboard": "Copié dans le presse-papiers",
    "Automation isn't available on this platform. The text "
    "is on your clipboard — paste into the left "
    "session's terminal.":
        "L'automatisation n'est pas disponible sur cette plateforme. "
        "Le texte est dans le presse-papiers — colle-le dans le "
        "terminal de la session de gauche.",
    "Automation isn't available on this platform. The text "
    "is on your clipboard — paste into the right "
    "session's terminal.":
        "L'automatisation n'est pas disponible sur cette plateforme. "
        "Le texte est dans le presse-papiers — colle-le dans le "
        "terminal de la session de droite.",
    "Scratchpad — Claude Session Manager":
        "Bloc — Gestionnaire de sessions Claude",
    "Scratchpad": "Bloc",
    "Copy all": "Tout copier",
    "Notebook for arbitrary text. "
    "Edit freely; \"Copy all\" sends the whole thing "
    "to your clipboard.":
        "Bloc-notes pour texte libre. "
        "Modifie librement ; « Tout copier » envoie le tout dans "
        "le presse-papiers.",
    "Clear scratchpad": "Vider le bloc",
    "Erase the entire scratchpad?": "Effacer tout le bloc ?",
    "Manage projects": "Gérer les projets",
    "Saved project entries": "Entrées de projets enregistrées",
    "Every project you've customized lives here, "
    "even ones that aren't currently running.":
        "Chaque projet que tu as personnalisé est ici, "
        "même ceux qui ne tournent pas actuellement.",
    "Language:": "Langue :",
    "System default": "Par défaut du système",
    "(takes effect immediately)": "(prend effet immédiatement)",
    "Removed entries…": "Entrées supprimées…",
    "No saved entries yet.": "Aucune entrée enregistrée pour l'instant.",
    "running": "en cours",
    "windowless": "sans fenêtre",
    "pinned": "épinglé",
    "hidden": "masqué",
    "Edit…": "Modifier…",
    "Remove": "Supprimer",
    "Remove entry": "Supprimer l'entrée",
    "Remove this project entry?\n\n{path}\n\n"
    "Customizations and tracking are forgotten. The folder "
    "on disk is not affected. If Claude is running in that "
    "folder, the tile will re-appear on the next scan.":
        "Supprimer cette entrée de projet ?\n\n{path}\n\n"
        "Les personnalisations et le suivi sont oubliés. Le "
        "dossier sur disque n'est pas affecté. Si Claude "
        "tourne dans ce dossier, la tuile réapparaîtra au "
        "prochain scan.",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "Impossible de trouver la CLI Claude Code (`claude`). "
        "Soit elle n'est pas encore installée, soit elle est "
        "installée mais pas dans votre PATH. Cette application "
        "surveille et orchestre les sessions Claude Code en "
        "cours — elle doit être accessible pour démarrer ou "
        "reprendre des sessions.",
    "Install Claude Code": "Installer Claude Code",
    "Install: {url}": "Installer : {url}",
    "Claude Code not found": "Claude Code introuvable",
    "Claude Code (the `claude` CLI) isn't installed or "
    "isn't on your PATH. Launching a session will fail "
    "until you install it.\n\n"
    "Install Claude Code from:\n"
    "  {url}\n\n"
    "Open the install page in your browser now?":
        "Claude Code (la CLI `claude`) n'est pas installé ou "
        "n'est pas dans votre PATH. Le démarrage d'une session "
        "échouera jusqu'à son installation.\n\n"
        "Installez Claude Code depuis :\n"
        "  {url}\n\n"
        "Ouvrir la page d'installation dans votre navigateur "
        "maintenant ?",
    "Claude Session Manager": "Gestionnaire de sessions Claude",
    "by {name}": "par {name}",
    "Refresh": "Actualiser",
    "Manage…": "Gérer…",
    "+ Add folder…": "+ Ajouter un dossier…",
    "📝 Scratchpad": "📝 Bloc",
    "Show hidden": "Afficher masqués",
    "Fit height": "Ajuster la hauteur",
    "{shown} shown  ·  {hidden} hidden  ·  "
    "auto-refresh {seconds}s":
        "{shown} affichées  ·  {hidden} masquées  ·  "
        "actualisation auto {seconds}s",
    "{phrase}  ·  auto-refresh {seconds}s":
        "{phrase}  ·  actualisation auto {seconds}s",
    "All current sessions are hidden. Toggle "
    "'Show hidden' or open Manage…":
        "Toutes les sessions actuelles sont masquées. Active "
        "« Afficher masqués » ou ouvre Gérer…",
    "No Claude Code sessions detected.":
        "Aucune session Claude Code détectée.",
    "Focus window": "Activer la fenêtre",
    "Launch another session here": "Lancer une autre session ici",
    "Sharing with…": "Partager avec…",
    "Sharing": "Partage",
    "Sharing is currently disabled.":
        "Le partage est actuellement désactivé.",
    "Kill orphan process": "Tuer le processus orphelin",
    "Launch session here": "Lancer une session ici",
    "Resume a previous session here":
        "Reprendre une session précédente ici",
    "Open terminal here": "Ouvrir un terminal ici",
    "Open folder": "Ouvrir le dossier",
    "Copy path": "Copier le chemin",
    "Unpin": "Désépingler",
    "Unhide": "Afficher",
    "Hide": "Masquer",
    "Add a project folder": "Ajouter un dossier de projet",
    "Start a Claude session?": "Démarrer une session Claude ?",
    "Start a Claude session in this folder now?\n\n{folder}":
        "Démarrer une session Claude dans ce dossier maintenant ?\n\n"
        "{folder}",
    "Cannot edit": "Modification impossible",
    "This session has no working directory, so there's "
    "nothing to save preferences against.":
        "Cette session n'a pas de répertoire de travail, donc "
        "il n'y a rien sur quoi enregistrer des préférences.",
    "Bridge already open": "Passerelle déjà ouverte",
    "A sharing bridge is already active:\n\n"
    "    {left}  ↔  {right}\n\n"
    "Close it and start a new bridge with '{primary}'?":
        "Une passerelle de partage est déjà active :\n\n"
        "    {left}  ↔  {right}\n\n"
        "Fermer et démarrer une nouvelle passerelle avec '{primary}' ?",
    "No partners": "Aucun partenaire",
    "No other running sessions to pair with. Sharing "
    "needs at least two running Claude sessions.":
        "Aucune autre session active à associer. Le partage "
        "nécessite au moins deux sessions Claude actives.",
    "Terminate pid {pid}?\n\n"
    "This is meant for Claude processes whose terminal was "
    "closed and can't be focused. It's equivalent to `kill` "
    "(SIGTERM on POSIX).":
        "Terminer le pid {pid} ?\n\n"
        "C'est destiné aux processus Claude dont le terminal a "
        "été fermé et qui ne peuvent pas être activés. Équivaut "
        "à `kill` (SIGTERM sous POSIX).",
    "in the future": "dans le futur",
    "just now": "à l'instant",
    "  (hidden)": "  (masqué)",
    "(no window — cannot focus)":
        "(pas de fenêtre — non activable)",
}


# German — fully translated.
T["de"] = {
    "Pick icon": "Symbol wählen",
    "Pick an emoji, or Clear to remove the icon":
        "Wähle ein Emoji oder Löschen, um das Symbol zu entfernen",
    "Clear": "Löschen",
    "Cancel": "Abbrechen",
    "Edit project": "Projekt bearbeiten",
    "Label": "Bezeichnung",
    "override the folder name (blank = use folder name)":
        "Ordnernamen überschreiben (leer = Ordnernamen verwenden)",
    "Note": "Notiz",
    "one-liner shown under the cwd":
        "einzeilige Notiz unter dem Verzeichnis",
    "Pin to top": "Anpinnen",
    "Hide from list": "Aus Liste ausblenden",
    "Reset to defaults": "Standard wiederherstellen",
    "Save": "Speichern",
    "Icon": "Symbol",
    "Pick…": "Auswählen…",
    "pick an emoji or type/paste your own":
        "wähle ein Emoji oder tippe/füge eigenes ein",
    "Color": "Farbe",
    "override the auto-hashed color (blank = auto)":
        "automatisch gehashte Farbe überschreiben (leer = auto)",
    "Clear this project's saved preferences "
    "(icon, label, color, pin, hide, note)?\n\n"
    "The project stays in the list — use Remove in the "
    "Manage dialog to drop it entirely.":
        "Gespeicherte Einstellungen dieses Projekts löschen "
        "(Symbol, Bezeichnung, Farbe, Anheften, Ausblenden, Notiz)?\n\n"
        "Das Projekt bleibt in der Liste — verwende Entfernen im "
        "Verwalten-Dialog, um es komplett zu löschen.",
    "Removed entries": "Entfernte Einträge",
    "Removed projects": "Entfernte Projekte",
    "Historical log of entries you've dropped via the "
    "Remove button. Newest first. Read-only.":
        "Verlauf der über die Entfernen-Schaltfläche gelöschten "
        "Einträge. Neueste zuerst. Schreibgeschützt.",
    "(unknown)": "(unbekannt)",
    "No removals recorded yet.":
        "Bisher keine Entfernungen aufgezeichnet.",
    "   removed {when}": "   entfernt {when}",
    "first seen {when}": "erstmals gesehen {when}",
    "last active {when}": "zuletzt aktiv {when}",
    "Close": "Schließen",
    "Share with — {label}": "Teilen mit — {label}",
    "Pair '{label}' with…": "'{label}' verbinden mit…",
    "Click a running session to pair. A bridge window "
    "opens and stays on top until you close it.":
        "Klicke auf eine laufende Sitzung zum Verbinden. Ein "
        "Brückenfenster öffnet sich und bleibt im Vordergrund.",
    "No other running sessions to pair with.":
        "Keine anderen laufenden Sitzungen zum Verbinden.",
    "  pid {pid}": "  PID {pid}",
    "Sharing — {left} ↔ {right}":
        "Teilen — {left} ↔ {right}",
    "Pull either side's last response into the pad, "
    "edit, and send. Scratchpad clears after each send.":
        "Hole die letzte Antwort einer Seite in den Block, "
        "bearbeite und sende. Block wird nach jedem Senden geleert.",
    "← Pull from left": "← Von links holen",
    "Pull from right →": "Von rechts holen →",
    "← Send to left": "← An links senden",
    "Send to right →": "An rechts senden →",
    "Nothing to pull": "Nichts zu holen",
    "No assistant response yet in the left session.":
        "Noch keine Assistentenantwort in der linken Sitzung.",
    "No assistant response yet in the right session.":
        "Noch keine Assistentenantwort in der rechten Sitzung.",
    "Nothing to send": "Nichts zu senden",
    "The scratchpad is empty.": "Der Block ist leer.",
    "Can't send": "Senden nicht möglich",
    "The left session no longer has a focusable window.":
        "Die linke Sitzung hat kein fokussierbares Fenster mehr.",
    "The right session no longer has a focusable window.":
        "Die rechte Sitzung hat kein fokussierbares Fenster mehr.",
    "Copied to clipboard": "In Zwischenablage kopiert",
    "Automation isn't available on this platform. The text "
    "is on your clipboard — paste into the left "
    "session's terminal.":
        "Automatisierung auf dieser Plattform nicht verfügbar. "
        "Der Text liegt in der Zwischenablage — füge ihn ins "
        "Terminal der linken Sitzung ein.",
    "Automation isn't available on this platform. The text "
    "is on your clipboard — paste into the right "
    "session's terminal.":
        "Automatisierung auf dieser Plattform nicht verfügbar. "
        "Der Text liegt in der Zwischenablage — füge ihn ins "
        "Terminal der rechten Sitzung ein.",
    "Scratchpad — Claude Session Manager":
        "Notizblock — Claude-Sitzungsverwaltung",
    "Scratchpad": "Notizblock",
    "Copy all": "Alles kopieren",
    "Notebook for arbitrary text. "
    "Edit freely; \"Copy all\" sends the whole thing "
    "to your clipboard.":
        "Notizblock für beliebigen Text. "
        "Frei bearbeiten; „Alles kopieren\" sendet alles in "
        "die Zwischenablage.",
    "Clear scratchpad": "Notizblock löschen",
    "Erase the entire scratchpad?":
        "Den gesamten Notizblock löschen?",
    "Manage projects": "Projekte verwalten",
    "Saved project entries": "Gespeicherte Projekteinträge",
    "Every project you've customized lives here, "
    "even ones that aren't currently running.":
        "Jedes von dir angepasste Projekt lebt hier, auch "
        "die, die gerade nicht laufen.",
    "Language:": "Sprache:",
    "System default": "Systemstandard",
    "(takes effect immediately)": "(wird sofort wirksam)",
    "Removed entries…": "Entfernte Einträge…",
    "No saved entries yet.":
        "Bisher keine gespeicherten Einträge.",
    "running": "läuft",
    "windowless": "fensterlos",
    "pinned": "angepinnt",
    "hidden": "ausgeblendet",
    "Edit…": "Bearbeiten…",
    "Remove": "Entfernen",
    "Remove entry": "Eintrag entfernen",
    "Remove this project entry?\n\n{path}\n\n"
    "Customizations and tracking are forgotten. The folder "
    "on disk is not affected. If Claude is running in that "
    "folder, the tile will re-appear on the next scan.":
        "Diesen Projekteintrag entfernen?\n\n{path}\n\n"
        "Anpassungen und Verlauf gehen verloren. Der Ordner auf "
        "der Festplatte ist nicht betroffen. Wenn Claude in "
        "diesem Ordner läuft, erscheint die Kachel beim "
        "nächsten Scan wieder.",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "Die Claude-Code-CLI (`claude`) wurde nicht gefunden. "
        "Entweder ist sie noch nicht installiert, oder sie ist "
        "installiert aber nicht in Ihrem PATH. Diese App "
        "überwacht und orchestriert laufende Claude-Code-"
        "Sitzungen — sie muss erreichbar sein, um Sitzungen "
        "zu starten oder fortzusetzen.",
    "Install Claude Code": "Claude Code installieren",
    "Install: {url}": "Installieren: {url}",
    "Claude Code not found": "Claude Code nicht gefunden",
    "Claude Code (the `claude` CLI) isn't installed or "
    "isn't on your PATH. Launching a session will fail "
    "until you install it.\n\n"
    "Install Claude Code from:\n"
    "  {url}\n\n"
    "Open the install page in your browser now?":
        "Claude Code (die `claude`-CLI) ist nicht installiert "
        "oder nicht im PATH. Eine Sitzung kann nicht gestartet "
        "werden, bis es installiert ist.\n\n"
        "Installieren Sie Claude Code von:\n"
        "  {url}\n\n"
        "Die Installationsseite jetzt im Browser öffnen?",
    "Claude Session Manager": "Claude-Sitzungsverwaltung",
    "by {name}": "von {name}",
    "Refresh": "Aktualisieren",
    "Manage…": "Verwalten…",
    "+ Add folder…": "+ Ordner hinzufügen…",
    "📝 Scratchpad": "📝 Notizblock",
    "Show hidden": "Ausgeblendete zeigen",
    "Fit height": "Höhe anpassen",
    "{shown} shown  ·  {hidden} hidden  ·  "
    "auto-refresh {seconds}s":
        "{shown} angezeigt  ·  {hidden} ausgeblendet  ·  "
        "Auto-Aktualisierung {seconds}s",
    "{phrase}  ·  auto-refresh {seconds}s":
        "{phrase}  ·  Auto-Aktualisierung {seconds}s",
    "All current sessions are hidden. Toggle "
    "'Show hidden' or open Manage…":
        "Alle aktuellen Sitzungen sind ausgeblendet. Aktiviere "
        "„Ausgeblendete zeigen\" oder öffne Verwalten…",
    "No Claude Code sessions detected.":
        "Keine Claude-Code-Sitzungen erkannt.",
    "Focus window": "Fenster fokussieren",
    "Launch another session here":
        "Weitere Sitzung hier starten",
    "Sharing with…": "Teilen mit…",
    "Sharing": "Teilen",
    "Sharing is currently disabled.":
        "Teilen ist derzeit deaktiviert.",
    "Kill orphan process": "Verwaisten Prozess beenden",
    "Launch session here": "Sitzung hier starten",
    "Resume a previous session here":
        "Frühere Sitzung hier fortsetzen",
    "Open terminal here": "Terminal hier öffnen",
    "Open folder": "Ordner öffnen",
    "Copy path": "Pfad kopieren",
    "Unpin": "Lösen",
    "Unhide": "Einblenden",
    "Hide": "Ausblenden",
    "Add a project folder": "Projektordner hinzufügen",
    "Start a Claude session?": "Claude-Sitzung starten?",
    "Start a Claude session in this folder now?\n\n{folder}":
        "Jetzt eine Claude-Sitzung in diesem Ordner starten?\n\n"
        "{folder}",
    "Cannot edit": "Bearbeitung nicht möglich",
    "This session has no working directory, so there's "
    "nothing to save preferences against.":
        "Diese Sitzung hat kein Arbeitsverzeichnis, daher gibt "
        "es nichts, gegen das Einstellungen gespeichert werden.",
    "Bridge already open": "Brücke bereits geöffnet",
    "A sharing bridge is already active:\n\n"
    "    {left}  ↔  {right}\n\n"
    "Close it and start a new bridge with '{primary}'?":
        "Eine Teilen-Brücke ist bereits aktiv:\n\n"
        "    {left}  ↔  {right}\n\n"
        "Schließen und neue Brücke mit '{primary}' starten?",
    "No partners": "Keine Partner",
    "No other running sessions to pair with. Sharing "
    "needs at least two running Claude sessions.":
        "Keine anderen laufenden Sitzungen zum Verbinden. "
        "Teilen benötigt mindestens zwei laufende "
        "Claude-Sitzungen.",
    "Terminate pid {pid}?\n\n"
    "This is meant for Claude processes whose terminal was "
    "closed and can't be focused. It's equivalent to `kill` "
    "(SIGTERM on POSIX).":
        "PID {pid} beenden?\n\n"
        "Gedacht für Claude-Prozesse, deren Terminal geschlossen "
        "wurde und nicht fokussiert werden kann. Entspricht "
        "`kill` (SIGTERM auf POSIX).",
    "in the future": "in der Zukunft",
    "just now": "gerade eben",
    "  (hidden)": "  (ausgeblendet)",
    "(no window — cannot focus)":
        "(kein Fenster — nicht fokussierbar)",
}


# Italian — full coverage.
T["it"] = {
    "Pick icon": "Scegli icona",
    "Pick an emoji, or Clear to remove the icon":
        "Scegli un'emoji, o Cancella per rimuovere l'icona",
    "Clear": "Cancella",
    "Cancel": "Annulla",
    "Edit project": "Modifica progetto",
    "Label": "Etichetta",
    "override the folder name (blank = use folder name)":
        "sovrascrive il nome della cartella (vuoto = usa il nome)",
    "Note": "Nota",
    "one-liner shown under the cwd":
        "frase breve mostrata sotto la directory",
    "Pin to top": "Fissa in alto",
    "Hide from list": "Nascondi dalla lista",
    "Reset to defaults": "Ripristina predefiniti",
    "Save": "Salva",
    "Icon": "Icona",
    "Pick…": "Scegli…",
    "pick an emoji or type/paste your own":
        "scegli un'emoji o digita/incolla la tua",
    "Color": "Colore",
    "override the auto-hashed color (blank = auto)":
        "sovrascrive il colore auto-generato (vuoto = auto)",
    "Removed entries": "Voci rimosse",
    "Removed projects": "Progetti rimossi",
    "(unknown)": "(sconosciuto)",
    "No removals recorded yet.":
        "Nessuna rimozione registrata ancora.",
    "   removed {when}": "   rimosso {when}",
    "first seen {when}": "visto la prima volta {when}",
    "last active {when}": "ultima attività {when}",
    "Close": "Chiudi",
    "Share with — {label}": "Condividi con — {label}",
    "Pair '{label}' with…": "Abbina '{label}' con…",
    "No other running sessions to pair with.":
        "Nessun'altra sessione attiva da abbinare.",
    "  pid {pid}": "  pid {pid}",
    "Sharing — {left} ↔ {right}":
        "Condivisione — {left} ↔ {right}",
    "← Pull from left": "← Prendi da sinistra",
    "Pull from right →": "Prendi da destra →",
    "← Send to left": "← Invia a sinistra",
    "Send to right →": "Invia a destra →",
    "Nothing to pull": "Niente da prendere",
    "Nothing to send": "Niente da inviare",
    "The scratchpad is empty.": "Il blocco è vuoto.",
    "Can't send": "Impossibile inviare",
    "Copied to clipboard": "Copiato negli appunti",
    "Scratchpad — Claude Session Manager":
        "Blocco — Gestore sessioni Claude",
    "Scratchpad": "Blocco",
    "Copy all": "Copia tutto",
    "Clear scratchpad": "Cancella blocco",
    "Erase the entire scratchpad?":
        "Cancellare l'intero blocco?",
    "Manage projects": "Gestisci progetti",
    "Saved project entries": "Voci di progetto salvate",
    "Language:": "Lingua:",
    "System default": "Predefinito di sistema",
    "(takes effect immediately)":
        "(si applica immediatamente)",
    "Removed entries…": "Voci rimosse…",
    "No saved entries yet.": "Nessuna voce salvata ancora.",
    "running": "in esecuzione",
    "windowless": "senza finestra",
    "pinned": "fissato",
    "hidden": "nascosto",
    "Edit…": "Modifica…",
    "Remove": "Rimuovi",
    "Remove entry": "Rimuovi voce",
    "Remove this project entry?\n\n{path}\n\n"
    "Customizations and tracking are forgotten. The folder "
    "on disk is not affected. If Claude is running in that "
    "folder, the tile will re-appear on the next scan.":
        "Rimuovere questa voce di progetto?\n\n{path}\n\n"
        "Le personalizzazioni e il tracciamento vengono "
        "dimenticati. La cartella su disco non viene toccata. "
        "Se Claude è in esecuzione in quella cartella, il "
        "riquadro riapparirà alla prossima scansione.",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "Impossibile trovare la CLI di Claude Code (`claude`). "
        "O non è ancora installata, o è installata ma non nel "
        "tuo PATH. Questa app monitora e orchestra le sessioni "
        "Claude Code attive — deve essere raggiungibile per "
        "avviare o riprendere le sessioni.",
    "Install Claude Code": "Installa Claude Code",
    "Install: {url}": "Installa: {url}",
    "Claude Code not found": "Claude Code non trovato",
    "Claude Code (the `claude` CLI) isn't installed or "
    "isn't on your PATH. Launching a session will fail "
    "until you install it.\n\n"
    "Install Claude Code from:\n"
    "  {url}\n\n"
    "Open the install page in your browser now?":
        "Claude Code (la CLI `claude`) non è installato o non "
        "è nel tuo PATH. L'avvio di una sessione fallirà "
        "finché non lo installi.\n\n"
        "Installa Claude Code da:\n"
        "  {url}\n\n"
        "Aprire ora la pagina di installazione nel browser?",
    "Claude Session Manager": "Gestore sessioni Claude",
    "by {name}": "di {name}",
    "Refresh": "Aggiorna",
    "Manage…": "Gestisci…",
    "+ Add folder…": "+ Aggiungi cartella…",
    "📝 Scratchpad": "📝 Blocco",
    "Show hidden": "Mostra nascosti",
    "Fit height": "Adatta altezza",
    "No Claude Code sessions detected.":
        "Nessuna sessione Claude Code rilevata.",
    "Focus window": "Attiva finestra",
    "Launch another session here":
        "Avvia un'altra sessione qui",
    "Sharing with…": "Condividi con…",
    "Sharing": "Condivisione",
    "Sharing is currently disabled.":
        "La condivisione è attualmente disabilitata.",
    "Kill orphan process": "Termina processo orfano",
    "Launch session here": "Avvia sessione qui",
    "Resume a previous session here":
        "Riprendi una sessione precedente qui",
    "Open terminal here": "Apri terminale qui",
    "Open folder": "Apri cartella",
    "Copy path": "Copia percorso",
    "Unpin": "Sblocca",
    "Unhide": "Mostra",
    "Hide": "Nascondi",
    "Add a project folder": "Aggiungi cartella progetto",
    "Start a Claude session?":
        "Avviare una sessione Claude?",
    "Cannot edit": "Impossibile modificare",
    "Bridge already open": "Ponte già aperto",
    "No partners": "Nessun partner",
    "in the future": "nel futuro",
    "just now": "proprio ora",
    "  (hidden)": "  (nascosto)",
    "(no window — cannot focus)":
        "(nessuna finestra — non attivabile)",
    "Clear this project's saved preferences (icon, label, color, pin, hide, note)?\n\nThe project stays in the list — use Remove in the Manage dialog to drop it entirely.": "Cancellare le preferenze salvate di questo progetto (icona, etichetta, colore, fissaggio, nascondi, nota)?\n\nIl progetto rimane nell'elenco — usa Rimuovi nel dialogo Gestisci per eliminarlo del tutto.",
    "Historical log of entries you've dropped via the Remove button. Newest first. Read-only.": 'Registro storico delle voci eliminate tramite il pulsante Rimuovi. Più recenti per prime. Sola lettura.',
    'Notebook for arbitrary text. Edit freely; "Copy all" sends the whole thing to your clipboard.': 'Blocco note per testo arbitrario. Modifica liberamente; "Copia tutto" invia l\'intero contenuto agli appunti.',
    "Every project you've customized lives here, even ones that aren't currently running.": 'Ogni progetto che hai personalizzato si trova qui, anche quelli che non sono attualmente in esecuzione.',
    '{shown} shown  ·  {hidden} hidden  ·  auto-refresh {seconds}s': '{shown} mostrati  ·  {hidden} nascosti  ·  auto-aggiornamento {seconds}s',
    '{phrase}  ·  auto-refresh {seconds}s': '{phrase}  ·  auto-aggiornamento {seconds}s',
    "All current sessions are hidden. Toggle 'Show hidden' or open Manage…": "Tutte le sessioni correnti sono nascoste. Attiva 'Mostra nascosti' o apri Gestisci…",
    'Start a Claude session in this folder now?\n\n{folder}': 'Avviare ora una sessione Claude in questa cartella?\n\n{folder}',
    "This session has no working directory, so there's nothing to save preferences against.": "Questa sessione non ha una directory di lavoro, quindi non c'è nulla su cui salvare le preferenze.",
    "Terminate pid {pid}?\n\nThis is meant for Claude processes whose terminal was closed and can't be focused. It's equivalent to `kill` (SIGTERM on POSIX).": 'Terminare pid {pid}?\n\nQuesto è destinato a processi Claude il cui terminale è stato chiuso e non possono essere messi a fuoco. Equivale a `kill` (SIGTERM su POSIX).',
}


# Japanese — full coverage. Japanese has only 1 plural form.
T["ja"] = {
    "Pick icon": "アイコンを選択",
    "Pick an emoji, or Clear to remove the icon":
        "絵文字を選択するか、クリアでアイコンを削除",
    "Clear": "クリア",
    "Cancel": "キャンセル",
    "Edit project": "プロジェクトを編集",
    "Label": "ラベル",
    "override the folder name (blank = use folder name)":
        "フォルダ名を上書き(空白でフォルダ名を使用)",
    "Note": "メモ",
    "one-liner shown under the cwd":
        "作業ディレクトリの下に表示される一行メモ",
    "Pin to top": "上部に固定",
    "Hide from list": "リストから非表示",
    "Reset to defaults": "デフォルトに戻す",
    "Save": "保存",
    "Icon": "アイコン",
    "Pick…": "選択…",
    "pick an emoji or type/paste your own":
        "絵文字を選ぶか、自分で入力/貼り付け",
    "Color": "色",
    "override the auto-hashed color (blank = auto)":
        "自動生成色を上書き(空白で自動)",
    "Removed entries": "削除済みエントリ",
    "Removed projects": "削除済みプロジェクト",
    "(unknown)": "(不明)",
    "No removals recorded yet.": "まだ削除記録はありません。",
    "   removed {when}": "   削除日時 {when}",
    "first seen {when}": "初回検出 {when}",
    "last active {when}": "最終アクティブ {when}",
    "Close": "閉じる",
    "Share with — {label}": "共有先 — {label}",
    "Pair '{label}' with…": "'{label}' をペア…",
    "No other running sessions to pair with.":
        "ペアにできる他の実行中セッションはありません。",
    "  pid {pid}": "  pid {pid}",
    "Sharing — {left} ↔ {right}":
        "共有 — {left} ↔ {right}",
    "← Pull from left": "← 左から取得",
    "Pull from right →": "右から取得 →",
    "← Send to left": "← 左へ送信",
    "Send to right →": "右へ送信 →",
    "Nothing to pull": "取得するものがありません",
    "Nothing to send": "送信するものがありません",
    "The scratchpad is empty.": "スクラッチパッドは空です。",
    "Can't send": "送信できません",
    "Copied to clipboard": "クリップボードにコピーしました",
    "Scratchpad — Claude Session Manager":
        "スクラッチパッド — Claudeセッションマネージャー",
    "Scratchpad": "スクラッチパッド",
    "Copy all": "すべてコピー",
    "Clear scratchpad": "スクラッチパッドをクリア",
    "Erase the entire scratchpad?":
        "スクラッチパッド全体を消去しますか?",
    "Manage projects": "プロジェクト管理",
    "Saved project entries": "保存されたプロジェクト",
    "Language:": "言語:",
    "System default": "システムデフォルト",
    "(takes effect immediately)": "(即時反映)",
    "Removed entries…": "削除済みエントリ…",
    "No saved entries yet.":
        "まだ保存されたエントリはありません。",
    "running": "実行中",
    "windowless": "ウィンドウなし",
    "pinned": "固定",
    "hidden": "非表示",
    "Edit…": "編集…",
    "Remove": "削除",
    "Remove entry": "エントリを削除",
    "Remove this project entry?\n\n{path}\n\n"
    "Customizations and tracking are forgotten. The folder "
    "on disk is not affected. If Claude is running in that "
    "folder, the tile will re-appear on the next scan.":
        "このプロジェクトエントリを削除しますか？\n\n{path}\n\n"
        "カスタマイズと履歴は消去されます。ディスク上のフォルダ"
        "には影響しません。そのフォルダで Claude が実行中の場合、"
        "次回のスキャンでタイルが再表示されます。",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "Claude Code CLI（`claude`）が見つかりませんでした。"
        "まだインストールされていないか、インストールされていて"
        "も PATH にありません。このアプリは実行中の Claude "
        "Code セッションを監視・管理します — セッションを起動"
        "または再開するには、これにアクセスできる必要があります。",
    "Install Claude Code": "Claude Code をインストール",
    "Install: {url}": "インストール: {url}",
    "Claude Code not found": "Claude Code が見つかりません",
    "Claude Code (the `claude` CLI) isn't installed or "
    "isn't on your PATH. Launching a session will fail "
    "until you install it.\n\n"
    "Install Claude Code from:\n"
    "  {url}\n\n"
    "Open the install page in your browser now?":
        "Claude Code（`claude` CLI）がインストールされていない"
        "か、PATH にありません。インストールするまでセッションは"
        "起動できません。\n\n"
        "Claude Code を次の URL からインストールしてください:\n"
        "  {url}\n\n"
        "今すぐブラウザでインストールページを開きますか？",
    "Claude Session Manager":
        "Claudeセッションマネージャー",
    "by {name}": "作: {name}",
    "Refresh": "更新",
    "Manage…": "管理…",
    "+ Add folder…": "+ フォルダを追加…",
    "📝 Scratchpad": "📝 スクラッチパッド",
    "Show hidden": "非表示を表示",
    "Fit height": "高さに合わせる",
    "No Claude Code sessions detected.":
        "Claude Codeセッションが検出されませんでした。",
    "Focus window": "ウィンドウをフォーカス",
    "Launch another session here":
        "ここで別のセッションを開始",
    "Sharing with…": "共有先…",
    "Sharing": "共有",
    "Sharing is currently disabled.": "共有は現在無効です。",
    "Kill orphan process": "孤立プロセスを終了",
    "Launch session here": "ここでセッションを開始",
    "Resume a previous session here":
        "ここで以前のセッションを再開",
    "Open terminal here": "ここでターミナルを開く",
    "Open folder": "フォルダを開く",
    "Copy path": "パスをコピー",
    "Unpin": "固定解除",
    "Unhide": "表示",
    "Hide": "非表示",
    "Add a project folder": "プロジェクトフォルダを追加",
    "Start a Claude session?":
        "Claudeセッションを開始しますか?",
    "Cannot edit": "編集できません",
    "Bridge already open": "ブリッジが既に開いています",
    "No partners": "パートナーなし",
    "in the future": "未来",
    "just now": "たった今",
    "  (hidden)": "  (非表示)",
    "(no window — cannot focus)":
        "(ウィンドウなし — フォーカス不可)",
    "Clear this project's saved preferences (icon, label, color, pin, hide, note)?\n\nThe project stays in the list — use Remove in the Manage dialog to drop it entirely.": 'このプロジェクトの保存された設定（アイコン、ラベル、色、ピン留め、非表示、メモ）をクリアしますか？\n\nプロジェクトはリストに残ります — 完全に削除するには管理ダイアログの削除を使用してください。',
    "Historical log of entries you've dropped via the Remove button. Newest first. Read-only.": '削除ボタンで削除したエントリの履歴ログ。新しい順。読み取り専用。',
    'Notebook for arbitrary text. Edit freely; "Copy all" sends the whole thing to your clipboard.': '任意のテキスト用のノートブック。自由に編集；「すべてコピー」で全体をクリップボードに送信。',
    "Every project you've customized lives here, even ones that aren't currently running.": 'カスタマイズしたすべてのプロジェクトがここにあります。現在実行されていないものも含みます。',
    '{shown} shown  ·  {hidden} hidden  ·  auto-refresh {seconds}s': '{shown} 表示  ·  {hidden} 非表示  ·  自動更新 {seconds}秒',
    '{phrase}  ·  auto-refresh {seconds}s': '{phrase}  ·  自動更新 {seconds}秒',
    "All current sessions are hidden. Toggle 'Show hidden' or open Manage…": '現在のすべてのセッションは非表示です。「非表示を表示」を有効にするか、管理を開いてください…',
    'Start a Claude session in this folder now?\n\n{folder}': '今すぐこのフォルダで Claude セッションを開始しますか？\n\n{folder}',
    "This session has no working directory, so there's nothing to save preferences against.": 'このセッションには作業ディレクトリがないため、設定を保存する対象がありません。',
    "Terminate pid {pid}?\n\nThis is meant for Claude processes whose terminal was closed and can't be focused. It's equivalent to `kill` (SIGTERM on POSIX).": 'pid {pid} を終了しますか？\n\nこれはターミナルが閉じられフォーカスできない Claude プロセス用です。`kill`（POSIX では SIGTERM）に相当します。',
}


# Simplified Chinese — full coverage.
T["zh_CN"] = {
    "Pick icon": "选择图标",
    "Pick an emoji, or Clear to remove the icon":
        "选择一个表情符号,或点击清除以移除图标",
    "Clear": "清除",
    "Cancel": "取消",
    "Edit project": "编辑项目",
    "Label": "标签",
    "override the folder name (blank = use folder name)":
        "覆盖文件夹名称(留空 = 使用文件夹名)",
    "override the auto-hashed color (blank = auto)":
        "覆盖自动生成的颜色(留空 = 自动)",
    "Note": "备注",
    "one-liner shown under the cwd":
        "显示在工作目录下的简短说明",
    "Pin to top": "置顶",
    "Hide from list": "从列表中隐藏",
    "Reset to defaults": "恢复默认",
    "Save": "保存",
    "Icon": "图标",
    "Pick…": "选择…",
    "Color": "颜色",
    "Removed entries": "已移除的条目",
    "Removed projects": "已移除的项目",
    "(unknown)": "(未知)",
    "No removals recorded yet.": "尚无移除记录。",
    "   removed {when}": "   已移除 {when}",
    "first seen {when}": "首次发现 {when}",
    "last active {when}": "上次活跃 {when}",
    "Close": "关闭",
    "Share with — {label}": "共享至 — {label}",
    "Pair '{label}' with…": "将'{label}'配对…",
    "  pid {pid}": "  pid {pid}",
    "Sharing — {left} ↔ {right}":
        "共享 — {left} ↔ {right}",
    "← Pull from left": "← 从左侧拉取",
    "Pull from right →": "从右侧拉取 →",
    "← Send to left": "← 发送到左侧",
    "Send to right →": "发送到右侧 →",
    "Nothing to pull": "没有可拉取的内容",
    "Nothing to send": "没有可发送的内容",
    "The scratchpad is empty.": "草稿为空。",
    "Can't send": "无法发送",
    "Copied to clipboard": "已复制到剪贴板",
    "Scratchpad — Claude Session Manager":
        "草稿 — Claude会话管理器",
    "Scratchpad": "草稿",
    "Copy all": "全部复制",
    "Clear scratchpad": "清除草稿",
    "Erase the entire scratchpad?":
        "清除整个草稿?",
    "Manage projects": "管理项目",
    "Saved project entries": "已保存的项目",
    "Language:": "语言:",
    "System default": "系统默认",
    "(takes effect immediately)": "(立即生效)",
    "Removed entries…": "已移除的条目…",
    "No saved entries yet.": "尚未保存任何条目。",
    "running": "运行中",
    "windowless": "无窗口",
    "pinned": "已置顶",
    "hidden": "已隐藏",
    "Edit…": "编辑…",
    "Remove": "移除",
    "Remove entry": "移除条目",
    "Remove this project entry?\n\n{path}\n\n"
    "Customizations and tracking are forgotten. The folder "
    "on disk is not affected. If Claude is running in that "
    "folder, the tile will re-appear on the next scan.":
        "移除此项目条目？\n\n{path}\n\n"
        "自定义设置和跟踪记录将被遗忘。磁盘上的文件夹不受影响。"
        "如果 Claude 正在该文件夹中运行，下次扫描时图块将重新出现。",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "找不到 Claude Code CLI（`claude`）。要么尚未安装，"
        "要么已安装但不在您的 PATH 中。此应用监控和组织正在"
        "运行的 Claude Code 会话 — 需要可访问才能启动或恢复"
        "会话。",
    "Install Claude Code": "安装 Claude Code",
    "Install: {url}": "安装: {url}",
    "Claude Code not found": "未找到 Claude Code",
    "Claude Code (the `claude` CLI) isn't installed or "
    "isn't on your PATH. Launching a session will fail "
    "until you install it.\n\n"
    "Install Claude Code from:\n"
    "  {url}\n\n"
    "Open the install page in your browser now?":
        "Claude Code（`claude` CLI）未安装或不在 PATH 中。"
        "在安装之前，启动会话将失败。\n\n"
        "从以下位置安装 Claude Code：\n"
        "  {url}\n\n"
        "现在在浏览器中打开安装页面吗？",
    "Claude Session Manager": "Claude会话管理器",
    "by {name}": "作者:{name}",
    "Refresh": "刷新",
    "Manage…": "管理…",
    "+ Add folder…": "+ 添加文件夹…",
    "📝 Scratchpad": "📝 草稿",
    "Show hidden": "显示隐藏的",
    "Fit height": "适应高度",
    "No Claude Code sessions detected.":
        "未检测到Claude Code会话。",
    "Focus window": "聚焦窗口",
    "Launch another session here": "在此启动另一个会话",
    "Sharing with…": "共享至…",
    "Sharing": "共享",
    "Sharing is currently disabled.": "共享当前已禁用。",
    "Kill orphan process": "终止孤立进程",
    "Launch session here": "在此启动会话",
    "Resume a previous session here": "在此恢复之前的会话",
    "Open terminal here": "在此打开终端",
    "Open folder": "打开文件夹",
    "Copy path": "复制路径",
    "Unpin": "取消置顶",
    "Unhide": "取消隐藏",
    "Hide": "隐藏",
    "Add a project folder": "添加项目文件夹",
    "Start a Claude session?": "启动Claude会话?",
    "Cannot edit": "无法编辑",
    "Bridge already open": "桥接已打开",
    "No partners": "无配对",
    "in the future": "未来",
    "just now": "刚刚",
    "  (hidden)": "  (已隐藏)",
    "(no window — cannot focus)":
        "(无窗口 — 无法聚焦)",
    'one-liner shown under the cwd': '在路径下方显示的一行文字',
    'pick an emoji or type/paste your own': '选择一个 emoji 或输入/粘贴您自己的',
    "Clear this project's saved preferences (icon, label, color, pin, hide, note)?\n\nThe project stays in the list — use Remove in the Manage dialog to drop it entirely.": '清除此项目已保存的偏好设置(图标、标签、颜色、置顶、隐藏、备注)?\n\n项目仍保留在列表中 — 使用管理对话框中的移除来完全删除。',
    "Historical log of entries you've dropped via the Remove button. Newest first. Read-only.": '通过移除按钮删除的条目的历史日志。最新的在前。只读。',
    'Notebook for arbitrary text. Edit freely; "Copy all" sends the whole thing to your clipboard.': '用于任意文本的笔记本。自由编辑；"全部复制"将全部内容发送到您的剪贴板。',
    'Erase the entire scratchpad?': '清除整个草稿?',
    "Every project you've customized lives here, even ones that aren't currently running.": '您自定义过的每个项目都在这里，包括当前未运行的项目。',
    '{shown} shown  ·  {hidden} hidden  ·  auto-refresh {seconds}s': '{shown} 显示  ·  {hidden} 隐藏  ·  自动刷新 {seconds}秒',
    '{phrase}  ·  auto-refresh {seconds}s': '{phrase}  ·  自动刷新 {seconds}秒',
    "All current sessions are hidden. Toggle 'Show hidden' or open Manage…": "所有当前会话均已隐藏。切换'显示隐藏'或打开管理…",
    'Start a Claude session in this folder now?\n\n{folder}': '现在在此文件夹中启动 Claude 会话?\n\n{folder}',
    "This session has no working directory, so there's nothing to save preferences against.": '此会话没有工作目录，因此没有可保存偏好设置的对象。',
    "Terminate pid {pid}?\n\nThis is meant for Claude processes whose terminal was closed and can't be focused. It's equivalent to `kill` (SIGTERM on POSIX).": '终止 pid {pid}?\n\n这适用于终端已关闭且无法聚焦的 Claude 进程。等同于 `kill`(在 POSIX 上为 SIGTERM)。',
}


# Korean — full coverage.
T["ko"] = {
    "Pick icon": "아이콘 선택",
    "Pick an emoji, or Clear to remove the icon":
        "이모지를 선택하거나, 지우기로 아이콘 제거",
    "Clear": "지우기",
    "Cancel": "취소",
    "Edit project": "프로젝트 편집",
    "Label": "레이블",
    "Note": "메모",
    "Pin to top": "상단에 고정",
    "Hide from list": "목록에서 숨기기",
    "Reset to defaults": "기본값으로 재설정",
    "Save": "저장",
    "Icon": "아이콘",
    "Pick…": "선택…",
    "Color": "색상",
    "Removed entries": "삭제된 항목",
    "Removed projects": "삭제된 프로젝트",
    "(unknown)": "(알 수 없음)",
    "No removals recorded yet.": "아직 삭제 기록이 없습니다.",
    "   removed {when}": "   삭제됨 {when}",
    "first seen {when}": "처음 발견 {when}",
    "last active {when}": "마지막 활동 {when}",
    "Close": "닫기",
    "Share with — {label}": "공유 — {label}",
    "Pair '{label}' with…": "'{label}' 짝짓기…",
    "  pid {pid}": "  pid {pid}",
    "Sharing — {left} ↔ {right}":
        "공유 — {left} ↔ {right}",
    "← Pull from left": "← 왼쪽에서 가져오기",
    "Pull from right →": "오른쪽에서 가져오기 →",
    "← Send to left": "← 왼쪽으로 보내기",
    "Send to right →": "오른쪽으로 보내기 →",
    "Nothing to pull": "가져올 항목 없음",
    "Nothing to send": "보낼 항목 없음",
    "The scratchpad is empty.": "스크래치패드가 비어 있습니다.",
    "Can't send": "보낼 수 없음",
    "Copied to clipboard": "클립보드에 복사됨",
    "Scratchpad — Claude Session Manager":
        "스크래치패드 — Claude 세션 관리자",
    "Scratchpad": "스크래치패드",
    "Copy all": "모두 복사",
    "Clear scratchpad": "스크래치패드 지우기",
    "Manage projects": "프로젝트 관리",
    "Saved project entries": "저장된 프로젝트 항목",
    "Language:": "언어:",
    "System default": "시스템 기본",
    "(takes effect immediately)": "(즉시 적용)",
    "Removed entries…": "삭제된 항목…",
    "No saved entries yet.": "아직 저장된 항목이 없습니다.",
    "running": "실행 중",
    "windowless": "창 없음",
    "pinned": "고정됨",
    "hidden": "숨김",
    "Edit…": "편집…",
    "Remove": "삭제",
    "Remove entry": "항목 삭제",
    "Remove this project entry?\n\n{path}\n\n"
    "Customizations and tracking are forgotten. The folder "
    "on disk is not affected. If Claude is running in that "
    "folder, the tile will re-appear on the next scan.":
        "이 프로젝트 항목을 삭제하시겠습니까?\n\n{path}\n\n"
        "사용자 지정 및 추적이 사라집니다. 디스크의 폴더에는 "
        "영향이 없습니다. 해당 폴더에서 Claude가 실행 중이면 "
        "다음 스캔에서 타일이 다시 나타납니다.",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "Claude Code CLI(`claude`)를 찾을 수 없습니다. 아직 "
        "설치되지 않았거나, 설치되어 있지만 PATH에 없습니다. "
        "이 앱은 실행 중인 Claude Code 세션을 모니터링하고 "
        "관리합니다 — 세션을 시작하거나 재개하려면 이에 접근할 "
        "수 있어야 합니다.",
    "Install Claude Code": "Claude Code 설치",
    "Install: {url}": "설치: {url}",
    "Claude Code not found": "Claude Code를 찾을 수 없습니다",
    "Claude Code (the `claude` CLI) isn't installed or "
    "isn't on your PATH. Launching a session will fail "
    "until you install it.\n\n"
    "Install Claude Code from:\n"
    "  {url}\n\n"
    "Open the install page in your browser now?":
        "Claude Code(`claude` CLI)가 설치되어 있지 않거나 "
        "PATH에 없습니다. 설치하기 전까지 세션 시작이 "
        "실패합니다.\n\n"
        "다음 위치에서 Claude Code를 설치하세요:\n"
        "  {url}\n\n"
        "지금 브라우저에서 설치 페이지를 열까요?",
    "Claude Session Manager": "Claude 세션 관리자",
    "by {name}": "작성자: {name}",
    "Refresh": "새로고침",
    "Manage…": "관리…",
    "+ Add folder…": "+ 폴더 추가…",
    "📝 Scratchpad": "📝 스크래치패드",
    "Show hidden": "숨김 항목 보기",
    "Fit height": "높이에 맞춤",
    "No Claude Code sessions detected.":
        "Claude Code 세션이 감지되지 않았습니다.",
    "Focus window": "창에 포커스",
    "Launch another session here": "여기에서 다른 세션 시작",
    "Sharing with…": "공유…",
    "Sharing": "공유",
    "Sharing is currently disabled.":
        "공유는 현재 비활성화되어 있습니다.",
    "Kill orphan process": "고아 프로세스 종료",
    "Launch session here": "여기에서 세션 시작",
    "Resume a previous session here": "여기에서 이전 세션 재개",
    "Open terminal here": "여기에서 터미널 열기",
    "Open folder": "폴더 열기",
    "Copy path": "경로 복사",
    "Unpin": "고정 해제",
    "Unhide": "숨기기 해제",
    "Hide": "숨기기",
    "Add a project folder": "프로젝트 폴더 추가",
    "Start a Claude session?": "Claude 세션을 시작하시겠습니까?",
    "Cannot edit": "편집 불가",
    "Bridge already open": "브리지가 이미 열려 있습니다",
    "No partners": "파트너 없음",
    "in the future": "미래",
    "just now": "방금 전",
    "  (hidden)": "  (숨김)",
    "(no window — cannot focus)":
        "(창 없음 — 포커스 불가)",
    'override the folder name (blank = use folder name)': '폴더 이름을 재정의 (비어 있음 = 폴더 이름 사용)',
    'one-liner shown under the cwd': '경로 아래에 표시되는 한 줄 텍스트',
    'pick an emoji or type/paste your own': '이모지를 선택하거나 직접 입력/붙여넣기',
    'override the auto-hashed color (blank = auto)': '자동 색상을 재정의 (비어 있음 = 자동)',
    "Clear this project's saved preferences (icon, label, color, pin, hide, note)?\n\nThe project stays in the list — use Remove in the Manage dialog to drop it entirely.": '이 프로젝트의 저장된 환경설정(아이콘, 레이블, 색상, 고정, 숨기기, 노트)을 지우시겠습니까?\n\n프로젝트는 목록에 남아 있습니다 — 완전히 삭제하려면 관리 대화상자의 삭제를 사용하세요.',
    "Historical log of entries you've dropped via the Remove button. Newest first. Read-only.": '삭제 버튼을 통해 제거한 항목의 기록 로그. 최신순. 읽기 전용.',
    'Notebook for arbitrary text. Edit freely; "Copy all" sends the whole thing to your clipboard.': '임의의 텍스트를 위한 노트북. 자유롭게 편집; "모두 복사"는 전체를 클립보드로 보냅니다.',
    'Erase the entire scratchpad?': '스크래치패드 전체를 지우시겠습니까?',
    "Every project you've customized lives here, even ones that aren't currently running.": '사용자가 사용자 지정한 모든 프로젝트가 여기에 있습니다. 현재 실행 중이지 않은 것도 포함됩니다.',
    '{shown} shown  ·  {hidden} hidden  ·  auto-refresh {seconds}s': '{shown} 표시  ·  {hidden} 숨김  ·  자동 새로고침 {seconds}초',
    '{phrase}  ·  auto-refresh {seconds}s': '{phrase}  ·  자동 새로고침 {seconds}초',
    "All current sessions are hidden. Toggle 'Show hidden' or open Manage…": "모든 현재 세션이 숨겨져 있습니다. '숨김 표시'를 켜거나 관리를 여세요…",
    'Start a Claude session in this folder now?\n\n{folder}': '지금 이 폴더에서 Claude 세션을 시작하시겠습니까?\n\n{folder}',
    "This session has no working directory, so there's nothing to save preferences against.": '이 세션에는 작업 디렉터리가 없으므로 환경설정을 저장할 대상이 없습니다.',
    "Terminate pid {pid}?\n\nThis is meant for Claude processes whose terminal was closed and can't be focused. It's equivalent to `kill` (SIGTERM on POSIX).": 'pid {pid}을(를) 종료하시겠습니까?\n\n이것은 터미널이 닫혀 포커스를 받을 수 없는 Claude 프로세스용입니다. `kill`(POSIX의 SIGTERM)과 동등합니다.',
}


# Brazilian Portuguese — full coverage.
T["pt_BR"] = {
    "Pick icon": "Escolher ícone",
    "Pick an emoji, or Clear to remove the icon":
        "Escolha um emoji, ou Limpar para remover o ícone",
    "Clear": "Limpar",
    "Cancel": "Cancelar",
    "Edit project": "Editar projeto",
    "Label": "Rótulo",
    "Note": "Nota",
    "Pin to top": "Fixar no topo",
    "Hide from list": "Ocultar da lista",
    "Reset to defaults": "Restaurar padrões",
    "Save": "Salvar",
    "Icon": "Ícone",
    "Pick…": "Escolher…",
    "Color": "Cor",
    "Removed entries": "Entradas removidas",
    "Removed projects": "Projetos removidos",
    "(unknown)": "(desconhecido)",
    "No removals recorded yet.":
        "Nenhuma remoção registrada ainda.",
    "   removed {when}": "   removido {when}",
    "first seen {when}": "visto pela primeira vez {when}",
    "last active {when}": "última atividade {when}",
    "Close": "Fechar",
    "Share with — {label}": "Compartilhar com — {label}",
    "Pair '{label}' with…": "Parear '{label}' com…",
    "  pid {pid}": "  pid {pid}",
    "Sharing — {left} ↔ {right}":
        "Compartilhando — {left} ↔ {right}",
    "← Pull from left": "← Puxar da esquerda",
    "Pull from right →": "Puxar da direita →",
    "← Send to left": "← Enviar para esquerda",
    "Send to right →": "Enviar para direita →",
    "Nothing to pull": "Nada para puxar",
    "Nothing to send": "Nada para enviar",
    "The scratchpad is empty.": "O bloco está vazio.",
    "Can't send": "Não é possível enviar",
    "Copied to clipboard":
        "Copiado para a área de transferência",
    "Scratchpad — Claude Session Manager":
        "Bloco — Gerenciador de sessões Claude",
    "Scratchpad": "Bloco",
    "Copy all": "Copiar tudo",
    "Clear scratchpad": "Limpar bloco",
    "Manage projects": "Gerenciar projetos",
    "Saved project entries": "Entradas de projeto salvas",
    "Language:": "Idioma:",
    "System default": "Padrão do sistema",
    "(takes effect immediately)": "(efeito imediato)",
    "Removed entries…": "Entradas removidas…",
    "No saved entries yet.": "Nenhuma entrada salva ainda.",
    "running": "em execução",
    "windowless": "sem janela",
    "pinned": "fixado",
    "hidden": "oculto",
    "Edit…": "Editar…",
    "Remove": "Remover",
    "Remove entry": "Remover entrada",
    "Remove this project entry?\n\n{path}\n\n"
    "Customizations and tracking are forgotten. The folder "
    "on disk is not affected. If Claude is running in that "
    "folder, the tile will re-appear on the next scan.":
        "Remover esta entrada de projeto?\n\n{path}\n\n"
        "Personalizações e rastreamento são esquecidos. A "
        "pasta no disco não é afetada. Se o Claude estiver em "
        "execução nessa pasta, o bloco reaparecerá na próxima "
        "varredura.",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "Não foi possível encontrar a CLI do Claude Code "
        "(`claude`). Ou ainda não está instalada, ou está "
        "instalada mas não no seu PATH. Este app monitora e "
        "orquestra as sessões ativas do Claude Code — ela "
        "precisa estar acessível para iniciar ou retomar "
        "sessões.",
    "Install Claude Code": "Instalar Claude Code",
    "Install: {url}": "Instalar: {url}",
    "Claude Code not found": "Claude Code não encontrado",
    "Claude Code (the `claude` CLI) isn't installed or "
    "isn't on your PATH. Launching a session will fail "
    "until you install it.\n\n"
    "Install Claude Code from:\n"
    "  {url}\n\n"
    "Open the install page in your browser now?":
        "Claude Code (a CLI `claude`) não está instalado ou "
        "não está no seu PATH. Iniciar uma sessão falhará até "
        "você instalá-lo.\n\n"
        "Instale o Claude Code em:\n"
        "  {url}\n\n"
        "Abrir a página de instalação no navegador agora?",
    "Claude Session Manager": "Gerenciador de sessões Claude",
    "by {name}": "por {name}",
    "Refresh": "Atualizar",
    "Manage…": "Gerenciar…",
    "+ Add folder…": "+ Adicionar pasta…",
    "📝 Scratchpad": "📝 Bloco",
    "Show hidden": "Mostrar ocultos",
    "Fit height": "Ajustar altura",
    "No Claude Code sessions detected.":
        "Nenhuma sessão Claude Code detectada.",
    "Focus window": "Focar janela",
    "Launch another session here":
        "Iniciar outra sessão aqui",
    "Sharing with…": "Compartilhar com…",
    "Sharing": "Compartilhar",
    "Sharing is currently disabled.":
        "O compartilhamento está atualmente desabilitado.",
    "Kill orphan process": "Encerrar processo órfão",
    "Launch session here": "Iniciar sessão aqui",
    "Resume a previous session here":
        "Retomar sessão anterior aqui",
    "Open terminal here": "Abrir terminal aqui",
    "Open folder": "Abrir pasta",
    "Copy path": "Copiar caminho",
    "Unpin": "Desafixar",
    "Unhide": "Mostrar",
    "Hide": "Ocultar",
    "Add a project folder": "Adicionar pasta de projeto",
    "Start a Claude session?": "Iniciar uma sessão Claude?",
    "Cannot edit": "Não é possível editar",
    "Bridge already open": "Ponte já aberta",
    "No partners": "Sem parceiros",
    "in the future": "no futuro",
    "just now": "agora mesmo",
    "  (hidden)": "  (oculto)",
    "(no window — cannot focus)":
        "(sem janela — não focável)",
    'override the folder name (blank = use folder name)': 'substitui o nome da pasta (vazio = usar nome da pasta)',
    'one-liner shown under the cwd': 'uma linha exibida abaixo do caminho',
    'pick an emoji or type/paste your own': 'escolha um emoji ou digite/cole o seu',
    'override the auto-hashed color (blank = auto)': 'substitui a cor automática (vazio = automático)',
    "Clear this project's saved preferences (icon, label, color, pin, hide, note)?\n\nThe project stays in the list — use Remove in the Manage dialog to drop it entirely.": 'Limpar as preferências salvas deste projeto (ícone, rótulo, cor, fixar, ocultar, nota)?\n\nO projeto permanece na lista — use Remover na caixa de diálogo Gerenciar para descartá-lo completamente.',
    "Historical log of entries you've dropped via the Remove button. Newest first. Read-only.": 'Log histórico de entradas que você descartou pelo botão Remover. Mais recentes primeiro. Somente leitura.',
    'Notebook for arbitrary text. Edit freely; "Copy all" sends the whole thing to your clipboard.': 'Bloco de notas para texto arbitrário. Edite livremente; "Copiar tudo" envia todo o conteúdo para a área de transferência.',
    'Erase the entire scratchpad?': 'Apagar todo o bloco de notas?',
    "Every project you've customized lives here, even ones that aren't currently running.": 'Todo projeto que você personalizou está aqui, incluindo os que não estão sendo executados no momento.',
    '{shown} shown  ·  {hidden} hidden  ·  auto-refresh {seconds}s': '{shown} mostrados  ·  {hidden} ocultos  ·  atualização automática {seconds}s',
    '{phrase}  ·  auto-refresh {seconds}s': '{phrase}  ·  atualização automática {seconds}s',
    "All current sessions are hidden. Toggle 'Show hidden' or open Manage…": "Todas as sessões atuais estão ocultas. Ative 'Mostrar ocultas' ou abra Gerenciar…",
    'Start a Claude session in this folder now?\n\n{folder}': 'Iniciar uma sessão Claude nesta pasta agora?\n\n{folder}',
    "This session has no working directory, so there's nothing to save preferences against.": 'Esta sessão não tem diretório de trabalho, então não há nada para salvar as preferências.',
    "Terminate pid {pid}?\n\nThis is meant for Claude processes whose terminal was closed and can't be focused. It's equivalent to `kill` (SIGTERM on POSIX).": 'Encerrar pid {pid}?\n\nIsto é destinado a processos Claude cujo terminal foi fechado e não podem ser focados. Equivale ao `kill` (SIGTERM em POSIX).',
}


# Russian — full coverage. Russian has 3 plural forms.
T["ru"] = {
    "Pick icon": "Выбрать значок",
    "Pick an emoji, or Clear to remove the icon":
        "Выберите эмодзи или нажмите Очистить",
    "Clear": "Очистить",
    "Cancel": "Отмена",
    "Edit project": "Редактировать проект",
    "Label": "Метка",
    "Note": "Заметка",
    "Pin to top": "Закрепить сверху",
    "Hide from list": "Скрыть из списка",
    "Reset to defaults": "Сбросить",
    "Save": "Сохранить",
    "Icon": "Значок",
    "Pick…": "Выбрать…",
    "Color": "Цвет",
    "Removed entries": "Удалённые записи",
    "Removed projects": "Удалённые проекты",
    "(unknown)": "(неизвестно)",
    "No removals recorded yet.":
        "Записей об удалении пока нет.",
    "   removed {when}": "   удалено {when}",
    "first seen {when}": "впервые замечено {when}",
    "last active {when}": "последняя активность {when}",
    "Close": "Закрыть",
    "Share with — {label}": "Поделиться с — {label}",
    "Pair '{label}' with…": "Связать '{label}' с…",
    "  pid {pid}": "  pid {pid}",
    "Sharing — {left} ↔ {right}":
        "Обмен — {left} ↔ {right}",
    "← Pull from left": "← Взять слева",
    "Pull from right →": "Взять справа →",
    "← Send to left": "← Отправить влево",
    "Send to right →": "Отправить вправо →",
    "Nothing to pull": "Нечего брать",
    "Nothing to send": "Нечего отправлять",
    "The scratchpad is empty.": "Блокнот пуст.",
    "Can't send": "Не удаётся отправить",
    "Copied to clipboard": "Скопировано в буфер обмена",
    "Scratchpad — Claude Session Manager":
        "Блокнот — Менеджер сессий Claude",
    "Scratchpad": "Блокнот",
    "Copy all": "Копировать всё",
    "Clear scratchpad": "Очистить блокнот",
    "Manage projects": "Управление проектами",
    "Saved project entries": "Сохранённые проекты",
    "Language:": "Язык:",
    "System default": "По умолчанию",
    "(takes effect immediately)": "(применяется сразу)",
    "Removed entries…": "Удалённые записи…",
    "No saved entries yet.": "Пока нет сохранённых записей.",
    "running": "работает",
    "windowless": "без окна",
    "pinned": "закреплён",
    "hidden": "скрыт",
    "Edit…": "Изменить…",
    "Remove": "Удалить",
    "Remove entry": "Удалить запись",
    "Remove this project entry?\n\n{path}\n\n"
    "Customizations and tracking are forgotten. The folder "
    "on disk is not affected. If Claude is running in that "
    "folder, the tile will re-appear on the next scan.":
        "Удалить эту запись проекта?\n\n{path}\n\n"
        "Настройки и отслеживание будут забыты. Папка на диске "
        "не затрагивается. Если Claude запущен в этой папке, "
        "плитка появится снова при следующем сканировании.",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "Не удалось найти CLI Claude Code (`claude`). Либо "
        "она ещё не установлена, либо установлена, но не "
        "находится в PATH. Это приложение отслеживает и "
        "управляет запущенными сессиями Claude Code — для "
        "запуска или возобновления сессий она должна быть "
        "доступна.",
    "Install Claude Code": "Установить Claude Code",
    "Install: {url}": "Установить: {url}",
    "Claude Code not found": "Claude Code не найден",
    "Claude Code (the `claude` CLI) isn't installed or "
    "isn't on your PATH. Launching a session will fail "
    "until you install it.\n\n"
    "Install Claude Code from:\n"
    "  {url}\n\n"
    "Open the install page in your browser now?":
        "Claude Code (CLI `claude`) не установлен или не "
        "находится в PATH. Запуск сессии не удастся, пока вы "
        "его не установите.\n\n"
        "Установите Claude Code по адресу:\n"
        "  {url}\n\n"
        "Открыть страницу установки в браузере сейчас?",
    "Claude Session Manager": "Менеджер сессий Claude",
    "by {name}": "автор: {name}",
    "Refresh": "Обновить",
    "Manage…": "Управление…",
    "+ Add folder…": "+ Добавить папку…",
    "📝 Scratchpad": "📝 Блокнот",
    "Show hidden": "Показать скрытые",
    "Fit height": "Подогнать высоту",
    "No Claude Code sessions detected.":
        "Сессии Claude Code не обнаружены.",
    "Focus window": "Активировать окно",
    "Launch another session here":
        "Запустить ещё одну сессию здесь",
    "Sharing with…": "Поделиться с…",
    "Sharing": "Обмен",
    "Sharing is currently disabled.":
        "Обмен в настоящее время отключён.",
    "Kill orphan process": "Завершить осиротевший процесс",
    "Launch session here": "Запустить сессию здесь",
    "Resume a previous session here":
        "Возобновить предыдущую сессию здесь",
    "Open terminal here": "Открыть терминал здесь",
    "Open folder": "Открыть папку",
    "Copy path": "Скопировать путь",
    "Unpin": "Открепить",
    "Unhide": "Показать",
    "Hide": "Скрыть",
    "Add a project folder": "Добавить папку проекта",
    "Start a Claude session?": "Запустить сессию Claude?",
    "Cannot edit": "Невозможно редактировать",
    "Bridge already open": "Мост уже открыт",
    "No partners": "Нет партнёров",
    "in the future": "в будущем",
    "just now": "только что",
    "  (hidden)": "  (скрыто)",
    "(no window — cannot focus)":
        "(нет окна — нельзя активировать)",
    'override the folder name (blank = use folder name)': 'переопределяет имя папки (пусто = использовать имя папки)',
    'one-liner shown under the cwd': 'однострочный текст под путём',
    'pick an emoji or type/paste your own': 'выберите эмодзи или введите/вставьте своё',
    'override the auto-hashed color (blank = auto)': 'переопределяет автоматический цвет (пусто = авто)',
    "Clear this project's saved preferences (icon, label, color, pin, hide, note)?\n\nThe project stays in the list — use Remove in the Manage dialog to drop it entirely.": 'Очистить сохранённые настройки этого проекта (значок, метка, цвет, закрепить, скрыть, заметка)?\n\nПроект остаётся в списке — используйте Удалить в диалоге Управление, чтобы удалить его полностью.',
    "Historical log of entries you've dropped via the Remove button. Newest first. Read-only.": 'Исторический журнал записей, удалённых через кнопку Удалить. Сначала новые. Только для чтения.',
    'Notebook for arbitrary text. Edit freely; "Copy all" sends the whole thing to your clipboard.': 'Блокнот для произвольного текста. Редактируйте свободно; "Копировать всё" отправляет всё содержимое в буфер обмена.',
    'Erase the entire scratchpad?': 'Удалить содержимое блокнота полностью?',
    "Every project you've customized lives here, even ones that aren't currently running.": 'Каждый настроенный вами проект находится здесь, включая те, которые сейчас не запущены.',
    '{shown} shown  ·  {hidden} hidden  ·  auto-refresh {seconds}s': '{shown} показано  ·  {hidden} скрыто  ·  авто-обновление {seconds}с',
    '{phrase}  ·  auto-refresh {seconds}s': '{phrase}  ·  авто-обновление {seconds}с',
    "All current sessions are hidden. Toggle 'Show hidden' or open Manage…": "Все текущие сессии скрыты. Включите 'Показать скрытые' или откройте Управление…",
    'Start a Claude session in this folder now?\n\n{folder}': 'Запустить сессию Claude в этой папке сейчас?\n\n{folder}',
    "This session has no working directory, so there's nothing to save preferences against.": 'У этой сессии нет рабочего каталога, поэтому сохранять настройки некуда.',
    "Terminate pid {pid}?\n\nThis is meant for Claude processes whose terminal was closed and can't be focused. It's equivalent to `kill` (SIGTERM on POSIX).": 'Завершить pid {pid}?\n\nЭто предназначено для процессов Claude, чьи терминалы были закрыты и не могут быть сфокусированы. Эквивалент `kill` (SIGTERM в POSIX).',
}


# Arabic — full coverage. Demonstrates RTL.
T["ar"] = {
    "Pick icon": "اختر أيقونة",
    "Pick an emoji, or Clear to remove the icon":
        "اختر رمزًا تعبيريًا، أو اضغط مسح لإزالة الأيقونة",
    "Clear": "مسح",
    "Cancel": "إلغاء",
    "Edit project": "تحرير المشروع",
    "Label": "تسمية",
    "Note": "ملاحظة",
    "Pin to top": "تثبيت في الأعلى",
    "Hide from list": "إخفاء من القائمة",
    "Reset to defaults": "إعادة الضبط",
    "Save": "حفظ",
    "Icon": "أيقونة",
    "Pick…": "اختيار…",
    "Color": "لون",
    "Removed entries": "العناصر المحذوفة",
    "Removed projects": "المشاريع المحذوفة",
    "(unknown)": "(غير معروف)",
    "No removals recorded yet.": "لا توجد عمليات حذف مسجلة بعد.",
    "   removed {when}": "   حُذف {when}",
    "first seen {when}": "ظهر أول مرة {when}",
    "last active {when}": "آخر نشاط {when}",
    "Close": "إغلاق",
    "Share with — {label}": "مشاركة مع — {label}",
    "Pair '{label}' with…": "ربط '{label}' مع…",
    "  pid {pid}": "  pid {pid}",
    "Sharing — {left} ↔ {right}":
        "مشاركة — {left} ↔ {right}",
    "← Pull from left": "← سحب من اليسار",
    "Pull from right →": "سحب من اليمين →",
    "← Send to left": "← إرسال إلى اليسار",
    "Send to right →": "إرسال إلى اليمين →",
    "Nothing to pull": "لا شيء للسحب",
    "Nothing to send": "لا شيء للإرسال",
    "The scratchpad is empty.": "اللوحة فارغة.",
    "Can't send": "تعذر الإرسال",
    "Copied to clipboard": "نُسخ إلى الحافظة",
    "Scratchpad — Claude Session Manager":
        "اللوحة — مدير جلسات Claude",
    "Scratchpad": "لوحة",
    "Copy all": "نسخ الكل",
    "Clear scratchpad": "مسح اللوحة",
    "Manage projects": "إدارة المشاريع",
    "Saved project entries": "إدخالات المشاريع المحفوظة",
    "Language:": "اللغة:",
    "System default": "افتراضي النظام",
    "(takes effect immediately)": "(يُطبَّق فورًا)",
    "Removed entries…": "العناصر المحذوفة…",
    "No saved entries yet.": "لا توجد إدخالات محفوظة بعد.",
    "running": "قيد التشغيل",
    "windowless": "بلا نافذة",
    "pinned": "مثبَّت",
    "hidden": "مخفي",
    "Edit…": "تحرير…",
    "Remove": "إزالة",
    "Remove entry": "إزالة الإدخال",
    "Remove this project entry?\n\n{path}\n\n"
    "Customizations and tracking are forgotten. The folder "
    "on disk is not affected. If Claude is running in that "
    "folder, the tile will re-appear on the next scan.":
        "هل تريد إزالة إدخال هذا المشروع؟\n\n{path}\n\n"
        "ستُنسى التخصيصات والتتبع. لن يتأثر المجلد على القرص. "
        "إذا كان Claude يعمل في هذا المجلد، فستظهر البطاقة "
        "مرة أخرى في عملية المسح التالية.",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "تعذّر العثور على واجهة سطر الأوامر Claude Code "
        "(`claude`). إما أنها غير مثبّتة بعد، أو أنها مثبّتة "
        "ولكنها ليست في PATH الخاص بك. يراقب هذا التطبيق جلسات "
        "Claude Code قيد التشغيل وينظمها — يجب أن تكون متاحة "
        "لبدء الجلسات أو استئنافها.",
    "Install Claude Code": "تثبيت Claude Code",
    "Install: {url}": "تثبيت: {url}",
    "Claude Code not found": "لم يتم العثور على Claude Code",
    "Claude Code (the `claude` CLI) isn't installed or "
    "isn't on your PATH. Launching a session will fail "
    "until you install it.\n\n"
    "Install Claude Code from:\n"
    "  {url}\n\n"
    "Open the install page in your browser now?":
        "Claude Code (واجهة سطر الأوامر `claude`) غير مثبت أو "
        "ليس في PATH الخاص بك. سيفشل بدء الجلسة حتى تقوم "
        "بتثبيته.\n\n"
        "قم بتثبيت Claude Code من:\n"
        "  {url}\n\n"
        "هل تريد فتح صفحة التثبيت في المتصفح الآن؟",
    "Claude Session Manager": "مدير جلسات Claude",
    "by {name}": "بواسطة {name}",
    "Refresh": "تحديث",
    "Manage…": "إدارة…",
    "+ Add folder…": "+ إضافة مجلد…",
    "📝 Scratchpad": "📝 لوحة",
    "Show hidden": "إظهار المخفية",
    "Fit height": "ملاءمة الارتفاع",
    "No Claude Code sessions detected.":
        "لم يتم اكتشاف جلسات Claude Code.",
    "Focus window": "تركيز النافذة",
    "Launch another session here":
        "بدء جلسة أخرى هنا",
    "Sharing with…": "مشاركة مع…",
    "Sharing": "مشاركة",
    "Sharing is currently disabled.": "المشاركة معطلة حاليًا.",
    "Kill orphan process": "إنهاء العملية اليتيمة",
    "Launch session here": "بدء جلسة هنا",
    "Resume a previous session here":
        "استئناف جلسة سابقة هنا",
    "Open terminal here": "فتح طرفية هنا",
    "Open folder": "فتح المجلد",
    "Copy path": "نسخ المسار",
    "Unpin": "إلغاء التثبيت",
    "Unhide": "إظهار",
    "Hide": "إخفاء",
    "Add a project folder": "إضافة مجلد مشروع",
    "Start a Claude session?": "بدء جلسة Claude؟",
    "Cannot edit": "تعذر التحرير",
    "Bridge already open": "الجسر مفتوح بالفعل",
    "No partners": "لا يوجد شركاء",
    "in the future": "في المستقبل",
    "just now": "للتو",
    "  (hidden)": "  (مخفي)",
    "(no window — cannot focus)":
        "(لا توجد نافذة — لا يمكن التركيز)",
    'override the folder name (blank = use folder name)': 'يتجاوز اسم المجلد (فارغ = استخدم اسم المجلد)',
    'one-liner shown under the cwd': 'نص بسطر واحد يظهر تحت المسار',
    'pick an emoji or type/paste your own': 'اختر إيموجي أو اكتب/الصق ما تريد',
    'override the auto-hashed color (blank = auto)': 'يتجاوز اللون التلقائي (فارغ = تلقائي)',
    "Clear this project's saved preferences (icon, label, color, pin, hide, note)?\n\nThe project stays in the list — use Remove in the Manage dialog to drop it entirely.": 'هل تريد مسح التفضيلات المحفوظة لهذا المشروع (الأيقونة، التسمية، اللون، التثبيت، الإخفاء، الملاحظة)؟\n\nيبقى المشروع في القائمة — استخدم إزالة في مربع حوار الإدارة لحذفه بالكامل.',
    "Historical log of entries you've dropped via the Remove button. Newest first. Read-only.": 'سجل تاريخي للإدخالات التي أزلتها عبر زر إزالة. الأحدث أولاً. للقراءة فقط.',
    'Notebook for arbitrary text. Edit freely; "Copy all" sends the whole thing to your clipboard.': 'دفتر ملاحظات لأي نص. حرر بحرية؛ "نسخ الكل" يرسل كل المحتوى إلى الحافظة.',
    'Erase the entire scratchpad?': 'مسح اللوحة بأكملها؟',
    "Every project you've customized lives here, even ones that aren't currently running.": 'كل مشروع قمت بتخصيصه موجود هنا، حتى تلك التي لا تعمل حاليًا.',
    '{shown} shown  ·  {hidden} hidden  ·  auto-refresh {seconds}s': '{shown} مرئي  ·  {hidden} مخفي  ·  تحديث تلقائي {seconds}ث',
    '{phrase}  ·  auto-refresh {seconds}s': '{phrase}  ·  تحديث تلقائي {seconds}ث',
    "All current sessions are hidden. Toggle 'Show hidden' or open Manage…": "جميع الجلسات الحالية مخفية. فعّل 'إظهار المخفي' أو افتح الإدارة…",
    'Start a Claude session in this folder now?\n\n{folder}': 'بدء جلسة Claude في هذا المجلد الآن؟\n\n{folder}',
    "This session has no working directory, so there's nothing to save preferences against.": 'هذه الجلسة ليس لها دليل عمل، فلا يوجد ما يمكن حفظ التفضيلات عليه.',
    "Terminate pid {pid}?\n\nThis is meant for Claude processes whose terminal was closed and can't be focused. It's equivalent to `kill` (SIGTERM on POSIX).": 'إنهاء pid {pid}؟\n\nهذا مخصص لعمليات Claude التي أُغلقت طرفياتها ولا يمكن التركيز عليها. يعادل `kill` (SIGTERM في POSIX).',
}


# Tier 3 — abbreviated initial coverage. Top ~40 most-visible strings.
# Untranslated keys fall through to English at runtime.

# Urdu (RTL)
T["ur"] = {
    "Claude Session Manager": "Claude سیشن مینیجر",
    "Refresh": "تازہ کریں",
    "Manage…": "انتظام…",
    "+ Add folder…": "+ فولڈر شامل کریں…",
    "📝 Scratchpad": "📝 اسکریچ پیڈ",
    "Show hidden": "چھپے ہوئے دکھائیں",
    "Fit height": "اونچائی فٹ کریں",
    "Cancel": "منسوخ کریں",
    "Save": "محفوظ کریں",
    "Close": "بند کریں",
    "Clear": "صاف کریں",
    "Edit…": "ترمیم…",
    "Remove": "ہٹائیں",
    "Edit project": "پروجیکٹ میں ترمیم",
    "Manage projects": "پروجیکٹس کا انتظام",
    "Pick icon": "آئیکن منتخب کریں",
    "Pick…": "منتخب کریں…",
    "Language:": "زبان:",
    "System default": "سسٹم ڈیفالٹ",
    "(takes effect immediately)": "(فوری طور پر لاگو)",
    "Saved project entries": "محفوظ شدہ پروجیکٹ اندراجات",
    "Removed entries…": "ہٹائے گئے اندراجات…",
    "Removed entries": "ہٹائے گئے اندراجات",
    "(unknown)": "(نامعلوم)",
    "running": "چل رہا ہے",
    "windowless": "بغیر ونڈو",
    "pinned": "پن شدہ",
    "hidden": "چھپا ہوا",
    "Pin to top": "اوپر پن کریں",
    "Unpin": "ان پن کریں",
    "Hide": "چھپائیں",
    "Unhide": "دکھائیں",
    "Hide from list": "فہرست سے چھپائیں",
    "Open folder": "فولڈر کھولیں",
    "Copy path": "راستہ کاپی کریں",
    "Focus window": "ونڈو پر توجہ",
    "Launch session here": "یہاں سیشن شروع کریں",
    "Open terminal here": "یہاں ٹرمینل کھولیں",
    "Scratchpad": "اسکریچ پیڈ",
    "Copy all": "سب کاپی کریں",
    "by {name}": "بطرف {name}",
    "in the future": "مستقبل میں",
    "just now": "ابھی ابھی",
    "  (hidden)": "  (چھپا ہوا)",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "Claude Code کی CLI (`claude`) نہیں مل سکی۔ یا تو ابھی "
        "انسٹال نہیں ہے، یا انسٹال ہے لیکن آپ کے PATH میں نہیں "
        "ہے۔ یہ ایپ چلنے والے Claude Code سیشنز کی نگرانی کرتی "
        "ہے — سیشنز شروع کرنے یا دوبارہ شروع کرنے کے لیے اسے "
        "قابلِ رسائی ہونا چاہیے۔",
    'Pick an emoji, or Clear to remove the icon': 'ایموجی منتخب کریں، یا آئیکن ہٹانے کے لیے Clear دبائیں',
    'Label': 'لیبل',
    'override the folder name (blank = use folder name)': 'فولڈر کا نام تبدیل کریں (خالی = فولڈر کا نام استعمال کریں)',
    'Note': 'نوٹ',
    'one-liner shown under the cwd': 'راستے کے نیچے دکھائی جانے والی ایک سطر',
    'Reset to defaults': 'ڈیفالٹ پر بحال کریں',
    'Icon': 'آئیکن',
    'pick an emoji or type/paste your own': 'ایموجی منتخب کریں یا اپنا ٹائپ/پیسٹ کریں',
    'Color': 'رنگ',
    'override the auto-hashed color (blank = auto)': 'خودکار رنگ کو تبدیل کریں (خالی = خودکار)',
    "Clear this project's saved preferences (icon, label, color, pin, hide, note)?\n\nThe project stays in the list — use Remove in the Manage dialog to drop it entirely.": 'اس پراجیکٹ کی محفوظ شدہ ترجیحات (آئیکن، لیبل، رنگ، پن، چھپائیں، نوٹ) صاف کریں؟\n\nپراجیکٹ فہرست میں رہتا ہے — مکمل طور پر ہٹانے کے لیے انتظام ڈائلاگ میں Remove استعمال کریں۔',
    'Removed entries': 'ہٹائی گئی اندراجات',
    'Removed projects': 'ہٹائے گئے پراجیکٹس',
    "Historical log of entries you've dropped via the Remove button. Newest first. Read-only.": 'Remove بٹن کے ذریعے آپ کے ہٹائے گئے اندراجات کا تاریخی لاگ۔ نیا پہلے۔ صرف پڑھنے کے لیے۔',
    'No removals recorded yet.': 'ابھی تک کوئی ہٹاؤ ریکارڈ نہیں ہوا۔',
    '   removed {when}': '   ہٹایا گیا {when}',
    'first seen {when}': 'پہلی بار دیکھا گیا {when}',
    'last active {when}': 'آخری بار فعال {when}',
    'Scratchpad — Claude Session Manager': 'اسکریچ پیڈ — Claude سیشن منیجر',
    'Notebook for arbitrary text. Edit freely; "Copy all" sends the whole thing to your clipboard.': 'کسی بھی متن کے لیے نوٹ بک۔ آزادانہ ترمیم کریں؛ "سب کاپی کریں" پوری چیز آپ کے کلپ بورڈ پر بھیجتا ہے۔',
    'Clear scratchpad': 'اسکریچ پیڈ صاف کریں',
    'Erase the entire scratchpad?': 'پورا اسکریچ پیڈ مٹا دیں؟',
    "Every project you've customized lives here, even ones that aren't currently running.": 'آپ نے جو پراجیکٹس مرتب کیے ہیں وہ سب یہاں ہیں، وہ بھی جو ابھی نہیں چل رہے۔',
    'No saved entries yet.': 'ابھی تک کوئی محفوظ شدہ اندراج نہیں۔',
    'Remove entry': 'اندراج ہٹائیں',
    'Remove this project entry?\n\n{path}\n\nCustomizations and tracking are forgotten. The folder on disk is not affected. If Claude is running in that folder, the tile will re-appear on the next scan.': 'اس پراجیکٹ کا اندراج ہٹائیں؟\n\n{path}\n\nاپنی مرضی کے مطابق ترتیب اور ٹریکنگ بھول جاتی ہے۔ ڈسک پر فولڈر متاثر نہیں ہوتا۔ اگر اس فولڈر میں Claude چل رہا ہے، تو اگلے سکین پر ٹائل دوبارہ ظاہر ہو جائے گا۔',
    '{shown} shown  ·  {hidden} hidden  ·  auto-refresh {seconds}s': '{shown} دکھائے گئے  ·  {hidden} چھپے ہوئے  ·  خودکار ریفریش {seconds}سیکنڈ',
    '{phrase}  ·  auto-refresh {seconds}s': '{phrase}  ·  خودکار ریفریش {seconds}سیکنڈ',
    "All current sessions are hidden. Toggle 'Show hidden' or open Manage…": "تمام موجودہ سیشنز چھپے ہوئے ہیں۔ 'چھپے ہوئے دکھائیں' ٹوگل کریں یا انتظام کھولیں…",
    'No Claude Code sessions detected.': 'کوئی Claude Code سیشن نہیں ملا۔',
    'Launch another session here': 'یہاں ایک اور سیشن شروع کریں',
    'Kill orphan process': 'یتیم پروسیس بند کریں',
    'Resume a previous session here': 'یہاں پچھلا سیشن دوبارہ شروع کریں',
    'Install Claude Code': 'Claude Code انسٹال کریں',
    'Install: {url}': 'انسٹال: {url}',
    'Claude Code not found': 'Claude Code نہیں ملا',
    "Claude Code (the `claude` CLI) isn't installed or isn't on your PATH. Launching a session will fail until you install it.\n\nInstall Claude Code from:\n  {url}\n\nOpen the install page in your browser now?": 'Claude Code (`claude` CLI) انسٹال نہیں ہے یا آپ کے PATH میں نہیں ہے۔ جب تک آپ اسے انسٹال نہیں کرتے، سیشن شروع کرنا ناکام ہو جائے گا۔\n\nClaude Code یہاں سے انسٹال کریں:\n  {url}\n\nابھی براؤزر میں انسٹال صفحہ کھولیں؟',
    'Add a project folder': 'پراجیکٹ فولڈر شامل کریں',
    'Start a Claude session?': 'Claude سیشن شروع کریں؟',
    'Start a Claude session in this folder now?\n\n{folder}': 'ابھی اس فولڈر میں Claude سیشن شروع کریں؟\n\n{folder}',
    'Cannot edit': 'ترمیم نہیں ہو سکتی',
    "This session has no working directory, so there's nothing to save preferences against.": 'اس سیشن کی کوئی ورکنگ ڈائریکٹری نہیں ہے، اس لیے ترجیحات محفوظ کرنے کے لیے کچھ نہیں۔',
    "Terminate pid {pid}?\n\nThis is meant for Claude processes whose terminal was closed and can't be focused. It's equivalent to `kill` (SIGTERM on POSIX).": 'pid {pid} ختم کریں؟\n\nیہ ان Claude پروسیسز کے لیے ہے جن کا ٹرمینل بند کر دیا گیا ہے اور جن پر فوکس نہیں کیا جا سکتا۔ یہ `kill` (POSIX پر SIGTERM) کے برابر ہے۔',
    '(no window — cannot focus)': '(کوئی ونڈو نہیں — فوکس نہیں ہو سکتا)',
    '  pid {pid}': '  pid {pid}',
}


# Farsi/Persian (RTL)
T["fa"] = {
    "Claude Session Manager": "مدیر جلسات Claude",
    "Refresh": "بروزرسانی",
    "Manage…": "مدیریت…",
    "+ Add folder…": "+ افزودن پوشه…",
    "📝 Scratchpad": "📝 یادداشت",
    "Show hidden": "نمایش پنهان‌ها",
    "Fit height": "تنظیم ارتفاع",
    "Cancel": "لغو",
    "Save": "ذخیره",
    "Close": "بستن",
    "Clear": "پاک کردن",
    "Edit…": "ویرایش…",
    "Remove": "حذف",
    "Edit project": "ویرایش پروژه",
    "Manage projects": "مدیریت پروژه‌ها",
    "Pick icon": "انتخاب آیکون",
    "Pick…": "انتخاب…",
    "Language:": "زبان:",
    "System default": "پیش‌فرض سیستم",
    "(takes effect immediately)": "(فوراً اعمال می‌شود)",
    "Saved project entries": "ورودی‌های پروژه ذخیره شده",
    "Removed entries…": "ورودی‌های حذف شده…",
    "Removed entries": "ورودی‌های حذف شده",
    "(unknown)": "(ناشناخته)",
    "running": "در حال اجرا",
    "windowless": "بدون پنجره",
    "pinned": "سنجاق شده",
    "hidden": "پنهان",
    "Pin to top": "سنجاق به بالا",
    "Unpin": "برداشتن سنجاق",
    "Hide": "پنهان",
    "Unhide": "نمایش",
    "Hide from list": "پنهان کردن از لیست",
    "Open folder": "باز کردن پوشه",
    "Copy path": "کپی مسیر",
    "Focus window": "تمرکز پنجره",
    "Launch session here": "شروع جلسه اینجا",
    "Open terminal here": "باز کردن ترمینال اینجا",
    "Scratchpad": "یادداشت",
    "Copy all": "کپی همه",
    "by {name}": "توسط {name}",
    "in the future": "در آینده",
    "just now": "همین الان",
    "  (hidden)": "  (پنهان)",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "رابط خط فرمان Claude Code (`claude`) پیدا نشد. یا "
        "هنوز نصب نشده است، یا نصب شده ولی در PATH شما نیست. "
        "این برنامه جلسات فعال Claude Code را نظارت و سازمان"
        "‌دهی می‌کند — برای شروع یا ازسرگیری جلسات باید قابل "
        "دسترسی باشد.",
    'Pick an emoji, or Clear to remove the icon': 'یک ایموجی انتخاب کنید، یا برای حذف نماد روی پاک کنید کلیک کنید',
    'Label': 'برچسب',
    'override the folder name (blank = use folder name)': 'نام پوشه را بازنویسی می\u200cکند (خالی = استفاده از نام پوشه)',
    'Note': 'یادداشت',
    'one-liner shown under the cwd': 'متن تک\u200cخطی که زیر مسیر نمایش داده می\u200cشود',
    'Reset to defaults': 'بازنشانی به پیش\u200cفرض',
    'Icon': 'نماد',
    'pick an emoji or type/paste your own': 'ایموجی انتخاب کنید یا خودتان تایپ/جای\u200cگذاری کنید',
    'Color': 'رنگ',
    'override the auto-hashed color (blank = auto)': 'رنگ خودکار را بازنویسی می\u200cکند (خالی = خودکار)',
    "Clear this project's saved preferences (icon, label, color, pin, hide, note)?\n\nThe project stays in the list — use Remove in the Manage dialog to drop it entirely.": 'تنظیمات ذخیره\u200cشده این پروژه (نماد، برچسب، رنگ، سنجاق، پنهان، یادداشت) پاک شود؟\n\nپروژه در فهرست باقی می\u200cماند — برای حذف کامل از Remove در محاوره مدیریت استفاده کنید.',
    'Removed entries': 'موارد حذف\u200cشده',
    'Removed projects': 'پروژه\u200cهای حذف\u200cشده',
    "Historical log of entries you've dropped via the Remove button. Newest first. Read-only.": 'گزارش تاریخی مواردی که از طریق دکمه Remove حذف کرده\u200cاید. جدیدترین اول. فقط خواندنی.',
    'No removals recorded yet.': 'هنوز هیچ حذفی ثبت نشده است.',
    '   removed {when}': '   حذف شد {when}',
    'first seen {when}': 'اولین بار دیده شد {when}',
    'last active {when}': 'آخرین فعالیت {when}',
    'Scratchpad — Claude Session Manager': 'یادداشت — مدیر جلسات Claude',
    'Notebook for arbitrary text. Edit freely; "Copy all" sends the whole thing to your clipboard.': 'دفترچه برای متن دلخواه. آزادانه ویرایش کنید؛ "کپی همه" کل آن را به کلیپ\u200cبورد شما می\u200cفرستد.',
    'Clear scratchpad': 'پاک کردن یادداشت',
    'Erase the entire scratchpad?': 'کل یادداشت پاک شود؟',
    "Every project you've customized lives here, even ones that aren't currently running.": 'هر پروژه\u200cای که سفارشی کرده\u200cاید اینجاست، حتی آن\u200cهایی که در حال حاضر در حال اجرا نیستند.',
    'No saved entries yet.': 'هنوز ورودی ذخیره\u200cشده\u200cای نیست.',
    'Remove entry': 'حذف ورودی',
    'Remove this project entry?\n\n{path}\n\nCustomizations and tracking are forgotten. The folder on disk is not affected. If Claude is running in that folder, the tile will re-appear on the next scan.': 'این ورودی پروژه حذف شود؟\n\n{path}\n\nسفارشی\u200cسازی\u200cها و ردیابی فراموش می\u200cشوند. پوشه روی دیسک تحت تأثیر قرار نمی\u200cگیرد. اگر Claude در آن پوشه در حال اجراست، کاشی در اسکن بعدی دوباره ظاهر می\u200cشود.',
    '{shown} shown  ·  {hidden} hidden  ·  auto-refresh {seconds}s': '{shown} نمایش\u200cداده\u200cشده  ·  {hidden} پنهان  ·  بازنشانی خودکار {seconds}ثانیه',
    '{phrase}  ·  auto-refresh {seconds}s': '{phrase}  ·  بازنشانی خودکار {seconds}ثانیه',
    "All current sessions are hidden. Toggle 'Show hidden' or open Manage…": "تمام جلسات فعلی پنهان هستند. 'نمایش پنهان' را فعال کنید یا مدیریت را باز کنید…",
    'No Claude Code sessions detected.': 'هیچ جلسه Claude Code شناسایی نشد.',
    'Launch another session here': 'اینجا جلسه دیگری شروع کنید',
    'Kill orphan process': 'خاتمه فرآیند یتیم',
    'Resume a previous session here': 'اینجا جلسه قبلی را ادامه دهید',
    'Install Claude Code': 'نصب Claude Code',
    'Install: {url}': 'نصب: {url}',
    'Claude Code not found': 'Claude Code پیدا نشد',
    "Claude Code (the `claude` CLI) isn't installed or isn't on your PATH. Launching a session will fail until you install it.\n\nInstall Claude Code from:\n  {url}\n\nOpen the install page in your browser now?": 'Claude Code (CLI `claude`) نصب نشده یا در PATH شما نیست. شروع جلسه تا زمان نصب آن ناموفق خواهد بود.\n\nClaude Code را از اینجا نصب کنید:\n  {url}\n\nصفحه نصب را اکنون در مرورگر باز کنم؟',
    'Add a project folder': 'افزودن پوشه پروژه',
    'Start a Claude session?': 'جلسه Claude را شروع کنید؟',
    'Start a Claude session in this folder now?\n\n{folder}': 'اکنون جلسه Claude در این پوشه شروع شود؟\n\n{folder}',
    'Cannot edit': 'نمی\u200cتوان ویرایش کرد',
    "This session has no working directory, so there's nothing to save preferences against.": 'این جلسه دایرکتوری کاری ندارد، بنابراین چیزی برای ذخیره ترجیحات وجود ندارد.',
    "Terminate pid {pid}?\n\nThis is meant for Claude processes whose terminal was closed and can't be focused. It's equivalent to `kill` (SIGTERM on POSIX).": 'خاتمه pid {pid}?\n\nاین برای فرآیندهای Claude است که ترمینال آن\u200cها بسته شده و نمی\u200cتوان روی آن\u200cها تمرکز کرد. معادل `kill` (SIGTERM در POSIX) است.',
    '(no window — cannot focus)': '(بدون پنجره — نمی\u200cتوان تمرکز کرد)',
    '  pid {pid}': '  pid {pid}',
}


# Dutch
T["nl"] = {
    "Claude Session Manager": "Claude Sessiebeheer",
    "Refresh": "Vernieuwen",
    "Manage…": "Beheren…",
    "+ Add folder…": "+ Map toevoegen…",
    "📝 Scratchpad": "📝 Kladblok",
    "Show hidden": "Verborgen tonen",
    "Fit height": "Hoogte aanpassen",
    "Cancel": "Annuleren",
    "Save": "Opslaan",
    "Close": "Sluiten",
    "Clear": "Wissen",
    "Edit…": "Bewerken…",
    "Remove": "Verwijderen",
    "Edit project": "Project bewerken",
    "Manage projects": "Projecten beheren",
    "Pick icon": "Pictogram kiezen",
    "Pick…": "Kiezen…",
    "Language:": "Taal:",
    "System default": "Systeemstandaard",
    "(takes effect immediately)": "(direct van kracht)",
    "Saved project entries": "Opgeslagen projectvermeldingen",
    "Removed entries…": "Verwijderde vermeldingen…",
    "(unknown)": "(onbekend)",
    "running": "actief",
    "windowless": "zonder venster",
    "pinned": "vastgemaakt",
    "hidden": "verborgen",
    "Pin to top": "Bovenaan vastmaken",
    "Unpin": "Losmaken",
    "Hide": "Verbergen",
    "Unhide": "Tonen",
    "Hide from list": "Uit lijst verbergen",
    "Open folder": "Map openen",
    "Copy path": "Pad kopiëren",
    "Focus window": "Venster focussen",
    "Launch session here": "Sessie hier starten",
    "Open terminal here": "Terminal hier openen",
    "Scratchpad": "Kladblok",
    "Copy all": "Alles kopiëren",
    "by {name}": "door {name}",
    "in the future": "in de toekomst",
    "just now": "zojuist",
    "  (hidden)": "  (verborgen)",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "De Claude Code CLI (`claude`) is niet gevonden. Hij is "
        "óf nog niet geïnstalleerd, óf wel geïnstalleerd maar "
        "niet in je PATH. Deze app monitort en orkestreert "
        "lopende Claude Code-sessies — hij moet bereikbaar zijn "
        "om sessies te starten of te hervatten.",
    'Pick an emoji, or Clear to remove the icon': 'Kies een emoji, of Wissen om het icoon te verwijderen',
    'Label': 'Label',
    'override the folder name (blank = use folder name)': 'overschrijft de mapnaam (leeg = mapnaam gebruiken)',
    'Note': 'Notitie',
    'one-liner shown under the cwd': 'één-regelige tekst onder de map weergegeven',
    'Reset to defaults': 'Standaardwaarden herstellen',
    'Icon': 'Icoon',
    'pick an emoji or type/paste your own': 'kies een emoji of typ/plak je eigen',
    'Color': 'Kleur',
    'override the auto-hashed color (blank = auto)': 'overschrijft de automatische kleur (leeg = auto)',
    "Clear this project's saved preferences (icon, label, color, pin, hide, note)?\n\nThe project stays in the list — use Remove in the Manage dialog to drop it entirely.": 'De opgeslagen voorkeuren van dit project (icoon, label, kleur, vastmaken, verbergen, notitie) wissen?\n\nHet project blijft in de lijst — gebruik Verwijderen in het Beheerdialoog om het volledig te verwijderen.',
    'Removed entries': 'Verwijderde items',
    'Removed projects': 'Verwijderde projecten',
    "Historical log of entries you've dropped via the Remove button. Newest first. Read-only.": 'Historisch logboek van items die je hebt verwijderd via de Verwijderen-knop. Nieuwste eerst. Alleen-lezen.',
    'No removals recorded yet.': 'Nog geen verwijderingen vastgelegd.',
    '   removed {when}': '   verwijderd {when}',
    'first seen {when}': 'voor het eerst gezien {when}',
    'last active {when}': 'laatst actief {when}',
    'Scratchpad — Claude Session Manager': 'Kladblok — Claude Sessiebeheer',
    'Notebook for arbitrary text. Edit freely; "Copy all" sends the whole thing to your clipboard.': 'Kladblok voor willekeurige tekst. Bewerk vrij; "Alles kopiëren" stuurt het hele ding naar je klembord.',
    'Clear scratchpad': 'Kladblok wissen',
    'Erase the entire scratchpad?': 'Het hele kladblok wissen?',
    "Every project you've customized lives here, even ones that aren't currently running.": 'Elk project dat je hebt aangepast staat hier, ook degene die momenteel niet actief zijn.',
    'No saved entries yet.': 'Nog geen opgeslagen items.',
    'Remove entry': 'Item verwijderen',
    'Remove this project entry?\n\n{path}\n\nCustomizations and tracking are forgotten. The folder on disk is not affected. If Claude is running in that folder, the tile will re-appear on the next scan.': 'Deze projectvermelding verwijderen?\n\n{path}\n\nAanpassingen en registratie gaan verloren. De map op schijf wordt niet beïnvloed. Als Claude in die map actief is, verschijnt de tegel opnieuw bij de volgende scan.',
    '{shown} shown  ·  {hidden} hidden  ·  auto-refresh {seconds}s': '{shown} getoond  ·  {hidden} verborgen  ·  auto-vernieuwen {seconds}s',
    '{phrase}  ·  auto-refresh {seconds}s': '{phrase}  ·  auto-vernieuwen {seconds}s',
    "All current sessions are hidden. Toggle 'Show hidden' or open Manage…": "Alle huidige sessies zijn verborgen. Schakel 'Verborgen tonen' in of open Beheren…",
    'No Claude Code sessions detected.': 'Geen Claude Code-sessies gedetecteerd.',
    'Launch another session here': 'Nog een sessie hier starten',
    'Kill orphan process': 'Wees-proces beëindigen',
    'Resume a previous session here': 'Een eerdere sessie hier hervatten',
    'Install Claude Code': 'Claude Code installeren',
    'Install: {url}': 'Installeer: {url}',
    'Claude Code not found': 'Claude Code niet gevonden',
    "Claude Code (the `claude` CLI) isn't installed or isn't on your PATH. Launching a session will fail until you install it.\n\nInstall Claude Code from:\n  {url}\n\nOpen the install page in your browser now?": 'Claude Code (de `claude` CLI) is niet geïnstalleerd of niet op je PATH. Het starten van een sessie zal mislukken totdat je het installeert.\n\nInstalleer Claude Code via:\n  {url}\n\nNu de installatiepagina in je browser openen?',
    'Add a project folder': 'Een projectmap toevoegen',
    'Start a Claude session?': 'Een Claude-sessie starten?',
    'Start a Claude session in this folder now?\n\n{folder}': 'Nu een Claude-sessie in deze map starten?\n\n{folder}',
    'Cannot edit': 'Kan niet bewerken',
    "This session has no working directory, so there's nothing to save preferences against.": 'Deze sessie heeft geen werkmap, dus er is niets om voorkeuren tegen op te slaan.',
    "Terminate pid {pid}?\n\nThis is meant for Claude processes whose terminal was closed and can't be focused. It's equivalent to `kill` (SIGTERM on POSIX).": 'Pid {pid} beëindigen?\n\nDit is bedoeld voor Claude-processen waarvan de terminal is gesloten en die niet kunnen worden gefocust. Het is gelijk aan `kill` (SIGTERM op POSIX).',
    '(no window — cannot focus)': '(geen venster — kan niet focussen)',
    '  pid {pid}': '  pid {pid}',
}


# Polish
T["pl"] = {
    "Claude Session Manager": "Menedżer sesji Claude",
    "Refresh": "Odśwież",
    "Manage…": "Zarządzaj…",
    "+ Add folder…": "+ Dodaj folder…",
    "📝 Scratchpad": "📝 Notatnik",
    "Show hidden": "Pokaż ukryte",
    "Fit height": "Dopasuj wysokość",
    "Cancel": "Anuluj",
    "Save": "Zapisz",
    "Close": "Zamknij",
    "Clear": "Wyczyść",
    "Edit…": "Edytuj…",
    "Remove": "Usuń",
    "Edit project": "Edytuj projekt",
    "Manage projects": "Zarządzaj projektami",
    "Pick icon": "Wybierz ikonę",
    "Pick…": "Wybierz…",
    "Language:": "Język:",
    "System default": "Domyślny systemowy",
    "(takes effect immediately)": "(działa natychmiast)",
    "Saved project entries": "Zapisane wpisy projektów",
    "Removed entries…": "Usunięte wpisy…",
    "(unknown)": "(nieznany)",
    "running": "uruchomiony",
    "windowless": "bez okna",
    "pinned": "przypięty",
    "hidden": "ukryty",
    "Pin to top": "Przypnij u góry",
    "Unpin": "Odepnij",
    "Hide": "Ukryj",
    "Unhide": "Pokaż",
    "Hide from list": "Ukryj z listy",
    "Open folder": "Otwórz folder",
    "Copy path": "Kopiuj ścieżkę",
    "Focus window": "Skup okno",
    "Launch session here": "Uruchom sesję tutaj",
    "Open terminal here": "Otwórz terminal tutaj",
    "Scratchpad": "Notatnik",
    "Copy all": "Kopiuj wszystko",
    "by {name}": "od {name}",
    "in the future": "w przyszłości",
    "just now": "przed chwilą",
    "  (hidden)": "  (ukryty)",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "Nie znaleziono CLI Claude Code (`claude`). Albo nie "
        "jest jeszcze zainstalowana, albo jest zainstalowana, "
        "ale nie w Twoim PATH. Ta aplikacja monitoruje i "
        "zarządza działającymi sesjami Claude Code — musi być "
        "dostępna, aby uruchamiać lub wznawiać sesje.",
    'Pick an emoji, or Clear to remove the icon': 'Wybierz emoji lub kliknij Wyczyść, aby usunąć ikonę',
    'Label': 'Etykieta',
    'override the folder name (blank = use folder name)': 'zastępuje nazwę folderu (puste = użyj nazwy folderu)',
    'Note': 'Notatka',
    'one-liner shown under the cwd': 'krótki tekst wyświetlany pod ścieżką',
    'Reset to defaults': 'Przywróć domyślne',
    'Icon': 'Ikona',
    'pick an emoji or type/paste your own': 'wybierz emoji albo wpisz/wklej własne',
    'Color': 'Kolor',
    'override the auto-hashed color (blank = auto)': 'zastępuje automatyczny kolor (puste = auto)',
    "Clear this project's saved preferences (icon, label, color, pin, hide, note)?\n\nThe project stays in the list — use Remove in the Manage dialog to drop it entirely.": 'Wyczyścić zapisane preferencje tego projektu (ikona, etykieta, kolor, przypięcie, ukrycie, notatka)?\n\nProjekt pozostaje na liście — użyj Usuń w oknie Zarządzaj, aby usunąć go całkowicie.',
    'Removed entries': 'Usunięte wpisy',
    'Removed projects': 'Usunięte projekty',
    "Historical log of entries you've dropped via the Remove button. Newest first. Read-only.": 'Historyczny dziennik wpisów usuniętych przyciskiem Usuń. Najnowsze na górze. Tylko do odczytu.',
    'No removals recorded yet.': 'Nie zarejestrowano jeszcze żadnych usunięć.',
    '   removed {when}': '   usunięto {when}',
    'first seen {when}': 'po raz pierwszy widziany {when}',
    'last active {when}': 'ostatnio aktywny {when}',
    'Scratchpad — Claude Session Manager': 'Notatnik — Menedżer sesji Claude',
    'Notebook for arbitrary text. Edit freely; "Copy all" sends the whole thing to your clipboard.': 'Notatnik na dowolny tekst. Edytuj swobodnie; "Kopiuj wszystko" wysyła całość do schowka.',
    'Clear scratchpad': 'Wyczyść notatnik',
    'Erase the entire scratchpad?': 'Usunąć całą zawartość notatnika?',
    "Every project you've customized lives here, even ones that aren't currently running.": 'Każdy projekt, który dostosowałeś, znajduje się tutaj, także te, które obecnie nie są uruchomione.',
    'No saved entries yet.': 'Brak zapisanych wpisów.',
    'Remove entry': 'Usuń wpis',
    'Remove this project entry?\n\n{path}\n\nCustomizations and tracking are forgotten. The folder on disk is not affected. If Claude is running in that folder, the tile will re-appear on the next scan.': 'Usunąć ten wpis projektu?\n\n{path}\n\nDostosowania i śledzenie zostaną zapomniane. Folder na dysku nie zostanie zmieniony. Jeśli Claude działa w tym folderze, kafelek pojawi się ponownie przy następnym skanowaniu.',
    '{shown} shown  ·  {hidden} hidden  ·  auto-refresh {seconds}s': '{shown} pokazanych  ·  {hidden} ukrytych  ·  auto-odświeżanie {seconds}s',
    '{phrase}  ·  auto-refresh {seconds}s': '{phrase}  ·  auto-odświeżanie {seconds}s',
    "All current sessions are hidden. Toggle 'Show hidden' or open Manage…": 'Wszystkie bieżące sesje są ukryte. Przełącz „Pokaż ukryte” lub otwórz Zarządzaj…',
    'No Claude Code sessions detected.': 'Nie wykryto sesji Claude Code.',
    'Launch another session here': 'Uruchom kolejną sesję tutaj',
    'Kill orphan process': 'Zakończ osierocony proces',
    'Resume a previous session here': 'Wznów poprzednią sesję tutaj',
    'Install Claude Code': 'Zainstaluj Claude Code',
    'Install: {url}': 'Zainstaluj: {url}',
    'Claude Code not found': 'Nie znaleziono Claude Code',
    "Claude Code (the `claude` CLI) isn't installed or isn't on your PATH. Launching a session will fail until you install it.\n\nInstall Claude Code from:\n  {url}\n\nOpen the install page in your browser now?": 'Claude Code (CLI `claude`) nie jest zainstalowany lub nie znajduje się w PATH. Uruchomienie sesji nie powiedzie się, dopóki go nie zainstalujesz.\n\nZainstaluj Claude Code z:\n  {url}\n\nOtworzyć teraz stronę instalacji w przeglądarce?',
    'Add a project folder': 'Dodaj folder projektu',
    'Start a Claude session?': 'Uruchomić sesję Claude?',
    'Start a Claude session in this folder now?\n\n{folder}': 'Uruchomić teraz sesję Claude w tym folderze?\n\n{folder}',
    'Cannot edit': 'Nie można edytować',
    "This session has no working directory, so there's nothing to save preferences against.": 'Ta sesja nie ma katalogu roboczego, więc nie ma do czego zapisać preferencji.',
    "Terminate pid {pid}?\n\nThis is meant for Claude processes whose terminal was closed and can't be focused. It's equivalent to `kill` (SIGTERM on POSIX).": 'Zakończyć pid {pid}?\n\nJest to przeznaczone dla procesów Claude, których terminal został zamknięty i nie można ich aktywować. Odpowiada poleceniu `kill` (SIGTERM w POSIX).',
    '(no window — cannot focus)': '(brak okna — nie można aktywować)',
    '  pid {pid}': '  pid {pid}',
}


# Turkish
T["tr"] = {
    "Claude Session Manager": "Claude Oturum Yöneticisi",
    "Refresh": "Yenile",
    "Manage…": "Yönet…",
    "+ Add folder…": "+ Klasör ekle…",
    "📝 Scratchpad": "📝 Karalama",
    "Show hidden": "Gizlileri göster",
    "Fit height": "Yüksekliğe sığdır",
    "Cancel": "İptal",
    "Save": "Kaydet",
    "Close": "Kapat",
    "Clear": "Temizle",
    "Edit…": "Düzenle…",
    "Remove": "Kaldır",
    "Edit project": "Projeyi düzenle",
    "Manage projects": "Projeleri yönet",
    "Pick icon": "Simge seç",
    "Pick…": "Seç…",
    "Language:": "Dil:",
    "System default": "Sistem varsayılanı",
    "(takes effect immediately)": "(hemen etki eder)",
    "Saved project entries": "Kayıtlı proje girdileri",
    "Removed entries…": "Kaldırılan girdiler…",
    "(unknown)": "(bilinmiyor)",
    "running": "çalışıyor",
    "windowless": "penceresiz",
    "pinned": "sabitlendi",
    "hidden": "gizli",
    "Pin to top": "Üste sabitle",
    "Unpin": "Sabitlemeyi kaldır",
    "Hide": "Gizle",
    "Unhide": "Göster",
    "Hide from list": "Listeden gizle",
    "Open folder": "Klasörü aç",
    "Copy path": "Yolu kopyala",
    "Focus window": "Pencereye odaklan",
    "Launch session here": "Burada oturum başlat",
    "Open terminal here": "Burada terminal aç",
    "Scratchpad": "Karalama",
    "Copy all": "Tümünü kopyala",
    "by {name}": "yazan: {name}",
    "in the future": "gelecekte",
    "just now": "az önce",
    "  (hidden)": "  (gizli)",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "Claude Code CLI (`claude`) bulunamadı. Ya henüz yüklü "
        "değil, ya da yüklü ancak PATH'inizde değil. Bu uygulama "
        "çalışan Claude Code oturumlarını izler ve yönetir — "
        "oturumları başlatmak veya sürdürmek için erişilebilir "
        "olmalıdır.",
    'Pick an emoji, or Clear to remove the icon': "Bir emoji seçin veya simgeyi kaldırmak için Temizle'ye basın",
    'Label': 'Etiket',
    'override the folder name (blank = use folder name)': 'klasör adını geçersiz kılar (boş = klasör adını kullan)',
    'Note': 'Not',
    'one-liner shown under the cwd': 'dizin altında gösterilen tek satırlık metin',
    'Reset to defaults': 'Varsayılanlara sıfırla',
    'Icon': 'Simge',
    'pick an emoji or type/paste your own': 'bir emoji seçin veya kendinizinkini yazın/yapıştırın',
    'Color': 'Renk',
    'override the auto-hashed color (blank = auto)': 'otomatik rengi geçersiz kılar (boş = otomatik)',
    "Clear this project's saved preferences (icon, label, color, pin, hide, note)?\n\nThe project stays in the list — use Remove in the Manage dialog to drop it entirely.": "Bu projenin kaydedilmiş tercihleri (simge, etiket, renk, sabitleme, gizleme, not) temizlensin mi?\n\nProje listede kalır — tamamen kaldırmak için Yönet diyalogundaki Kaldır'ı kullanın.",
    'Removed entries': 'Kaldırılan girişler',
    'Removed projects': 'Kaldırılan projeler',
    "Historical log of entries you've dropped via the Remove button. Newest first. Read-only.": 'Kaldır düğmesiyle attığınız girişlerin geçmiş günlüğü. Önce en yenisi. Salt okunur.',
    'No removals recorded yet.': 'Henüz hiçbir kaldırma kaydedilmedi.',
    '   removed {when}': '   kaldırıldı {when}',
    'first seen {when}': 'ilk görülme {when}',
    'last active {when}': 'son etkinlik {when}',
    'Scratchpad — Claude Session Manager': 'Karalama — Claude Oturum Yöneticisi',
    'Notebook for arbitrary text. Edit freely; "Copy all" sends the whole thing to your clipboard.': 'Rastgele metin için defter. Serbestçe düzenleyin; "Tümünü kopyala" tamamını panonuza gönderir.',
    'Clear scratchpad': 'Karalamayı temizle',
    'Erase the entire scratchpad?': 'Tüm karalama silinsin mi?',
    "Every project you've customized lives here, even ones that aren't currently running.": 'Özelleştirdiğiniz her proje burada yer alır, şu anda çalışmayanlar dahil.',
    'No saved entries yet.': 'Henüz kaydedilmiş giriş yok.',
    'Remove entry': 'Girişi kaldır',
    'Remove this project entry?\n\n{path}\n\nCustomizations and tracking are forgotten. The folder on disk is not affected. If Claude is running in that folder, the tile will re-appear on the next scan.': 'Bu proje girişi kaldırılsın mı?\n\n{path}\n\nÖzelleştirmeler ve izleme unutulur. Diskteki klasör etkilenmez. Eğer Claude o klasörde çalışıyorsa, kart bir sonraki taramada tekrar görünür.',
    '{shown} shown  ·  {hidden} hidden  ·  auto-refresh {seconds}s': '{shown} gösterilen  ·  {hidden} gizli  ·  otomatik yenileme {seconds}s',
    '{phrase}  ·  auto-refresh {seconds}s': '{phrase}  ·  otomatik yenileme {seconds}s',
    "All current sessions are hidden. Toggle 'Show hidden' or open Manage…": "Tüm geçerli oturumlar gizli. 'Gizliyi göster'i açın veya Yönet'i açın…",
    'No Claude Code sessions detected.': 'Claude Code oturumu bulunamadı.',
    'Launch another session here': 'Burada başka bir oturum başlat',
    'Kill orphan process': 'Yetim süreci sonlandır',
    'Resume a previous session here': 'Burada önceki bir oturumu sürdür',
    'Install Claude Code': "Claude Code'u yükle",
    'Install: {url}': 'Yükle: {url}',
    'Claude Code not found': 'Claude Code bulunamadı',
    "Claude Code (the `claude` CLI) isn't installed or isn't on your PATH. Launching a session will fail until you install it.\n\nInstall Claude Code from:\n  {url}\n\nOpen the install page in your browser now?": "Claude Code (`claude` CLI) yüklü değil ya da PATH'inizde değil. Bunu yükleyene kadar oturum başlatma başarısız olacak.\n\nClaude Code'u şuradan yükleyin:\n  {url}\n\nYükleme sayfası şimdi tarayıcınızda açılsın mı?",
    'Add a project folder': 'Proje klasörü ekle',
    'Start a Claude session?': 'Claude oturumu başlatılsın mı?',
    'Start a Claude session in this folder now?\n\n{folder}': 'Bu klasörde şimdi Claude oturumu başlatılsın mı?\n\n{folder}',
    'Cannot edit': 'Düzenlenemez',
    "This session has no working directory, so there's nothing to save preferences against.": 'Bu oturumun çalışma dizini yok, bu yüzden tercih kaydedecek bir hedef yok.',
    "Terminate pid {pid}?\n\nThis is meant for Claude processes whose terminal was closed and can't be focused. It's equivalent to `kill` (SIGTERM on POSIX).": "pid {pid} sonlandırılsın mı?\n\nBu, terminali kapatılmış ve odaklanılamayan Claude süreçleri içindir. POSIX'te `kill` (SIGTERM) komutuna eşdeğerdir.",
    '(no window — cannot focus)': '(pencere yok — odaklanılamıyor)',
    '  pid {pid}': '  pid {pid}',
}


# Indonesian
T["id"] = {
    "Claude Session Manager": "Manajer Sesi Claude",
    "Refresh": "Segarkan",
    "Manage…": "Kelola…",
    "+ Add folder…": "+ Tambah folder…",
    "📝 Scratchpad": "📝 Coretan",
    "Show hidden": "Tampilkan tersembunyi",
    "Fit height": "Sesuaikan tinggi",
    "Cancel": "Batal",
    "Save": "Simpan",
    "Close": "Tutup",
    "Clear": "Hapus",
    "Edit…": "Edit…",
    "Remove": "Hapus",
    "Edit project": "Edit proyek",
    "Manage projects": "Kelola proyek",
    "Pick icon": "Pilih ikon",
    "Pick…": "Pilih…",
    "Language:": "Bahasa:",
    "System default": "Default sistem",
    "(takes effect immediately)": "(berlaku segera)",
    "Saved project entries": "Entri proyek tersimpan",
    "Removed entries…": "Entri yang dihapus…",
    "(unknown)": "(tidak diketahui)",
    "running": "berjalan",
    "windowless": "tanpa jendela",
    "pinned": "disematkan",
    "hidden": "tersembunyi",
    "Pin to top": "Sematkan ke atas",
    "Unpin": "Lepas sematan",
    "Hide": "Sembunyikan",
    "Unhide": "Tampilkan",
    "Hide from list": "Sembunyikan dari daftar",
    "Open folder": "Buka folder",
    "Copy path": "Salin path",
    "Focus window": "Fokus jendela",
    "Launch session here": "Mulai sesi di sini",
    "Open terminal here": "Buka terminal di sini",
    "Scratchpad": "Coretan",
    "Copy all": "Salin semua",
    "by {name}": "oleh {name}",
    "in the future": "di masa depan",
    "just now": "baru saja",
    "  (hidden)": "  (tersembunyi)",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "Claude Code CLI (`claude`) tidak ditemukan. Mungkin "
        "belum terinstal, atau sudah terinstal tetapi tidak ada "
        "di PATH Anda. Aplikasi ini memantau dan mengelola sesi "
        "Claude Code yang sedang berjalan — harus dapat diakses "
        "untuk memulai atau melanjutkan sesi.",
    'Pick an emoji, or Clear to remove the icon': 'Pilih emoji, atau Hapus untuk menghapus ikon',
    'Label': 'Label',
    'override the folder name (blank = use folder name)': 'menggantikan nama folder (kosong = gunakan nama folder)',
    'Note': 'Catatan',
    'one-liner shown under the cwd': 'satu baris yang ditampilkan di bawah folder',
    'Reset to defaults': 'Atur ulang ke default',
    'Icon': 'Ikon',
    'pick an emoji or type/paste your own': 'pilih emoji atau ketik/tempel milik Anda sendiri',
    'Color': 'Warna',
    'override the auto-hashed color (blank = auto)': 'menggantikan warna otomatis (kosong = otomatis)',
    "Clear this project's saved preferences (icon, label, color, pin, hide, note)?\n\nThe project stays in the list — use Remove in the Manage dialog to drop it entirely.": 'Hapus preferensi proyek ini yang tersimpan (ikon, label, warna, sematkan, sembunyikan, catatan)?\n\nProyek tetap ada di daftar — gunakan Hapus di dialog Kelola untuk menghapusnya sepenuhnya.',
    'Removed entries': 'Entri yang dihapus',
    'Removed projects': 'Proyek yang dihapus',
    "Historical log of entries you've dropped via the Remove button. Newest first. Read-only.": 'Log historis entri yang Anda hapus melalui tombol Hapus. Terbaru dulu. Hanya-baca.',
    'No removals recorded yet.': 'Belum ada penghapusan yang tercatat.',
    '   removed {when}': '   dihapus {when}',
    'first seen {when}': 'pertama kali dilihat {when}',
    'last active {when}': 'terakhir aktif {when}',
    'Scratchpad — Claude Session Manager': 'Coretan — Manajer Sesi Claude',
    'Notebook for arbitrary text. Edit freely; "Copy all" sends the whole thing to your clipboard.': 'Buku catatan untuk teks bebas. Edit dengan bebas; "Salin semua" mengirim semuanya ke clipboard Anda.',
    'Clear scratchpad': 'Hapus coretan',
    'Erase the entire scratchpad?': 'Hapus seluruh coretan?',
    "Every project you've customized lives here, even ones that aren't currently running.": 'Setiap proyek yang Anda sesuaikan ada di sini, termasuk yang sedang tidak berjalan.',
    'No saved entries yet.': 'Belum ada entri tersimpan.',
    'Remove entry': 'Hapus entri',
    'Remove this project entry?\n\n{path}\n\nCustomizations and tracking are forgotten. The folder on disk is not affected. If Claude is running in that folder, the tile will re-appear on the next scan.': 'Hapus entri proyek ini?\n\n{path}\n\nPenyesuaian dan pelacakan akan dilupakan. Folder di disk tidak terpengaruh. Jika Claude berjalan di folder itu, ubin akan muncul kembali pada pemindaian berikutnya.',
    '{shown} shown  ·  {hidden} hidden  ·  auto-refresh {seconds}s': '{shown} ditampilkan  ·  {hidden} disembunyikan  ·  auto-segarkan {seconds}d',
    '{phrase}  ·  auto-refresh {seconds}s': '{phrase}  ·  auto-segarkan {seconds}d',
    "All current sessions are hidden. Toggle 'Show hidden' or open Manage…": "Semua sesi saat ini tersembunyi. Aktifkan 'Tampilkan tersembunyi' atau buka Kelola…",
    'No Claude Code sessions detected.': 'Tidak ada sesi Claude Code terdeteksi.',
    'Launch another session here': 'Mulai sesi lain di sini',
    'Kill orphan process': 'Hentikan proses yatim',
    'Resume a previous session here': 'Lanjutkan sesi sebelumnya di sini',
    'Install Claude Code': 'Instal Claude Code',
    'Install: {url}': 'Instal: {url}',
    'Claude Code not found': 'Claude Code tidak ditemukan',
    "Claude Code (the `claude` CLI) isn't installed or isn't on your PATH. Launching a session will fail until you install it.\n\nInstall Claude Code from:\n  {url}\n\nOpen the install page in your browser now?": 'Claude Code (CLI `claude`) tidak terinstal atau tidak ada di PATH Anda. Memulai sesi akan gagal sampai Anda menginstalnya.\n\nInstal Claude Code dari:\n  {url}\n\nBuka halaman instalasi di peramban sekarang?',
    'Add a project folder': 'Tambahkan folder proyek',
    'Start a Claude session?': 'Mulai sesi Claude?',
    'Start a Claude session in this folder now?\n\n{folder}': 'Mulai sesi Claude di folder ini sekarang?\n\n{folder}',
    'Cannot edit': 'Tidak dapat mengedit',
    "This session has no working directory, so there's nothing to save preferences against.": 'Sesi ini tidak memiliki direktori kerja, jadi tidak ada tempat untuk menyimpan preferensi.',
    "Terminate pid {pid}?\n\nThis is meant for Claude processes whose terminal was closed and can't be focused. It's equivalent to `kill` (SIGTERM on POSIX).": 'Hentikan pid {pid}?\n\nIni ditujukan untuk proses Claude yang terminalnya ditutup dan tidak dapat difokuskan. Setara dengan `kill` (SIGTERM di POSIX).',
    '(no window — cannot focus)': '(tidak ada jendela — tidak dapat fokus)',
    '  pid {pid}': '  pid {pid}',
}


# Vietnamese
T["vi"] = {
    "Claude Session Manager": "Trình quản lý phiên Claude",
    "Refresh": "Làm mới",
    "Manage…": "Quản lý…",
    "+ Add folder…": "+ Thêm thư mục…",
    "📝 Scratchpad": "📝 Bản ghi",
    "Show hidden": "Hiện ẩn",
    "Fit height": "Vừa chiều cao",
    "Cancel": "Hủy",
    "Save": "Lưu",
    "Close": "Đóng",
    "Clear": "Xóa",
    "Edit…": "Sửa…",
    "Remove": "Loại bỏ",
    "Edit project": "Sửa dự án",
    "Manage projects": "Quản lý dự án",
    "Pick icon": "Chọn biểu tượng",
    "Pick…": "Chọn…",
    "Language:": "Ngôn ngữ:",
    "System default": "Mặc định hệ thống",
    "(takes effect immediately)": "(có hiệu lực ngay)",
    "Saved project entries": "Mục dự án đã lưu",
    "Removed entries…": "Mục đã xóa…",
    "(unknown)": "(không rõ)",
    "running": "đang chạy",
    "windowless": "không cửa sổ",
    "pinned": "đã ghim",
    "hidden": "đã ẩn",
    "Pin to top": "Ghim lên đầu",
    "Unpin": "Bỏ ghim",
    "Hide": "Ẩn",
    "Unhide": "Hiện",
    "Hide from list": "Ẩn khỏi danh sách",
    "Open folder": "Mở thư mục",
    "Copy path": "Sao chép đường dẫn",
    "Focus window": "Tập trung cửa sổ",
    "Launch session here": "Bắt đầu phiên ở đây",
    "Open terminal here": "Mở terminal ở đây",
    "Scratchpad": "Bản ghi",
    "Copy all": "Sao chép tất cả",
    "by {name}": "bởi {name}",
    "in the future": "trong tương lai",
    "just now": "vừa xong",
    "  (hidden)": "  (đã ẩn)",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "Không tìm thấy Claude Code CLI (`claude`). Hoặc nó "
        "chưa được cài đặt, hoặc đã cài đặt nhưng không có "
        "trong PATH của bạn. Ứng dụng này giám sát và điều "
        "phối các phiên Claude Code đang chạy — nó cần có thể "
        "truy cập được để khởi động hoặc tiếp tục phiên.",
    'Pick an emoji, or Clear to remove the icon': 'Chọn một emoji, hoặc Xóa để loại bỏ biểu tượng',
    'Label': 'Nhãn',
    'override the folder name (blank = use folder name)': 'ghi đè tên thư mục (trống = dùng tên thư mục)',
    'Note': 'Ghi chú',
    'one-liner shown under the cwd': 'một dòng hiển thị bên dưới đường dẫn',
    'Reset to defaults': 'Đặt lại về mặc định',
    'Icon': 'Biểu tượng',
    'pick an emoji or type/paste your own': 'chọn emoji hoặc gõ/dán của riêng bạn',
    'Color': 'Màu',
    'override the auto-hashed color (blank = auto)': 'ghi đè màu tự động (trống = tự động)',
    "Clear this project's saved preferences (icon, label, color, pin, hide, note)?\n\nThe project stays in the list — use Remove in the Manage dialog to drop it entirely.": 'Xóa các tùy chọn đã lưu của dự án này (biểu tượng, nhãn, màu, ghim, ẩn, ghi chú)?\n\nDự án vẫn ở trong danh sách — dùng Xóa trong hộp thoại Quản lý để loại bỏ hoàn toàn.',
    'Removed entries': 'Mục đã xóa',
    'Removed projects': 'Dự án đã xóa',
    "Historical log of entries you've dropped via the Remove button. Newest first. Read-only.": 'Nhật ký các mục bạn đã xóa qua nút Xóa. Mới nhất trước. Chỉ đọc.',
    'No removals recorded yet.': 'Chưa có lần xóa nào được ghi lại.',
    '   removed {when}': '   đã xóa {when}',
    'first seen {when}': 'thấy lần đầu {when}',
    'last active {when}': 'hoạt động lần cuối {when}',
    'Scratchpad — Claude Session Manager': 'Bản ghi — Trình quản lý phiên Claude',
    'Notebook for arbitrary text. Edit freely; "Copy all" sends the whole thing to your clipboard.': 'Sổ ghi cho văn bản tùy ý. Chỉnh sửa tự do; "Sao chép tất cả" gửi toàn bộ vào clipboard.',
    'Clear scratchpad': 'Xóa bản ghi',
    'Erase the entire scratchpad?': 'Xóa toàn bộ bản ghi?',
    "Every project you've customized lives here, even ones that aren't currently running.": 'Mọi dự án bạn đã tùy chỉnh đều ở đây, kể cả những dự án hiện không chạy.',
    'No saved entries yet.': 'Chưa có mục được lưu.',
    'Remove entry': 'Xóa mục',
    'Remove this project entry?\n\n{path}\n\nCustomizations and tracking are forgotten. The folder on disk is not affected. If Claude is running in that folder, the tile will re-appear on the next scan.': 'Xóa mục dự án này?\n\n{path}\n\nCác tùy chỉnh và theo dõi sẽ bị quên. Thư mục trên đĩa không bị ảnh hưởng. Nếu Claude đang chạy trong thư mục đó, ô sẽ xuất hiện lại trong lần quét tiếp theo.',
    '{shown} shown  ·  {hidden} hidden  ·  auto-refresh {seconds}s': '{shown} hiển thị  ·  {hidden} ẩn  ·  tự động làm mới {seconds}s',
    '{phrase}  ·  auto-refresh {seconds}s': '{phrase}  ·  tự động làm mới {seconds}s',
    "All current sessions are hidden. Toggle 'Show hidden' or open Manage…": "Tất cả phiên hiện tại đều ẩn. Bật 'Hiện ẩn' hoặc mở Quản lý…",
    'No Claude Code sessions detected.': 'Không phát hiện phiên Claude Code nào.',
    'Launch another session here': 'Khởi động phiên khác ở đây',
    'Kill orphan process': 'Hủy tiến trình mồ côi',
    'Resume a previous session here': 'Tiếp tục phiên trước đây ở đây',
    'Install Claude Code': 'Cài đặt Claude Code',
    'Install: {url}': 'Cài đặt: {url}',
    'Claude Code not found': 'Không tìm thấy Claude Code',
    "Claude Code (the `claude` CLI) isn't installed or isn't on your PATH. Launching a session will fail until you install it.\n\nInstall Claude Code from:\n  {url}\n\nOpen the install page in your browser now?": 'Claude Code (CLI `claude`) chưa được cài đặt hoặc không có trong PATH của bạn. Khởi động phiên sẽ thất bại cho đến khi bạn cài đặt nó.\n\nCài đặt Claude Code từ:\n  {url}\n\nMở trang cài đặt trong trình duyệt ngay bây giờ?',
    'Add a project folder': 'Thêm thư mục dự án',
    'Start a Claude session?': 'Bắt đầu phiên Claude?',
    'Start a Claude session in this folder now?\n\n{folder}': 'Bắt đầu phiên Claude trong thư mục này ngay bây giờ?\n\n{folder}',
    'Cannot edit': 'Không thể chỉnh sửa',
    "This session has no working directory, so there's nothing to save preferences against.": 'Phiên này không có thư mục làm việc, nên không có gì để lưu các tùy chọn.',
    "Terminate pid {pid}?\n\nThis is meant for Claude processes whose terminal was closed and can't be focused. It's equivalent to `kill` (SIGTERM on POSIX).": 'Kết thúc pid {pid}?\n\nĐây là dành cho các tiến trình Claude có terminal đã đóng và không thể tập trung. Tương đương với `kill` (SIGTERM trên POSIX).',
    '(no window — cannot focus)': '(không có cửa sổ — không thể tập trung)',
    '  pid {pid}': '  pid {pid}',
}


# Thai
T["th"] = {
    "Claude Session Manager": "ตัวจัดการเซสชัน Claude",
    "Refresh": "รีเฟรช",
    "Manage…": "จัดการ…",
    "+ Add folder…": "+ เพิ่มโฟลเดอร์…",
    "📝 Scratchpad": "📝 สแครชแพด",
    "Show hidden": "แสดงที่ซ่อน",
    "Fit height": "ปรับความสูง",
    "Cancel": "ยกเลิก",
    "Save": "บันทึก",
    "Close": "ปิด",
    "Clear": "ล้าง",
    "Edit…": "แก้ไข…",
    "Remove": "ลบ",
    "Edit project": "แก้ไขโปรเจกต์",
    "Manage projects": "จัดการโปรเจกต์",
    "Pick icon": "เลือกไอคอน",
    "Pick…": "เลือก…",
    "Language:": "ภาษา:",
    "System default": "ค่าเริ่มต้นระบบ",
    "(takes effect immediately)": "(มีผลทันที)",
    "Saved project entries": "รายการโปรเจกต์ที่บันทึก",
    "Removed entries…": "รายการที่ลบ…",
    "(unknown)": "(ไม่ทราบ)",
    "running": "กำลังทำงาน",
    "windowless": "ไม่มีหน้าต่าง",
    "pinned": "ปักหมุด",
    "hidden": "ซ่อน",
    "Pin to top": "ปักหมุดด้านบน",
    "Unpin": "ยกเลิกปักหมุด",
    "Hide": "ซ่อน",
    "Unhide": "แสดง",
    "Hide from list": "ซ่อนจากรายการ",
    "Open folder": "เปิดโฟลเดอร์",
    "Copy path": "คัดลอกพาธ",
    "Focus window": "โฟกัสหน้าต่าง",
    "Launch session here": "เริ่มเซสชันที่นี่",
    "Open terminal here": "เปิดเทอร์มินัลที่นี่",
    "Scratchpad": "สแครชแพด",
    "Copy all": "คัดลอกทั้งหมด",
    "by {name}": "โดย {name}",
    "in the future": "ในอนาคต",
    "just now": "เมื่อสักครู่",
    "  (hidden)": "  (ซ่อน)",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "ไม่พบ Claude Code CLI (`claude`) ยังไม่ได้ติดตั้ง "
        "หรือติดตั้งแล้วแต่ไม่อยู่ใน PATH ของคุณ แอปนี้ตรวจสอบ"
        "และจัดการเซสชัน Claude Code ที่กำลังทำงานอยู่ — ต้อง"
        "เข้าถึงได้เพื่อเริ่มหรือทำงานเซสชันต่อ",
    'Pick an emoji, or Clear to remove the icon': 'เลือกอีโมจิ หรือกด ล้าง เพื่อลบไอคอน',
    'Label': 'ป้ายกำกับ',
    'override the folder name (blank = use folder name)': 'แทนที่ชื่อโฟลเดอร์ (ว่าง = ใช้ชื่อโฟลเดอร์)',
    'Note': 'บันทึก',
    'one-liner shown under the cwd': 'ข้อความบรรทัดเดียวแสดงใต้ไดเรกทอรี',
    'Reset to defaults': 'รีเซ็ตเป็นค่าเริ่มต้น',
    'Icon': 'ไอคอน',
    'pick an emoji or type/paste your own': 'เลือกอีโมจิ หรือพิมพ์/วางของคุณเอง',
    'Color': 'สี',
    'override the auto-hashed color (blank = auto)': 'แทนที่สีอัตโนมัติ (ว่าง = อัตโนมัติ)',
    "Clear this project's saved preferences (icon, label, color, pin, hide, note)?\n\nThe project stays in the list — use Remove in the Manage dialog to drop it entirely.": 'ล้างค่ากำหนดที่บันทึกไว้ของโปรเจกต์นี้ (ไอคอน, ป้ายกำกับ, สี, ปักหมุด, ซ่อน, บันทึก)?\n\nโปรเจกต์ยังคงอยู่ในรายการ — ใช้ ลบ ในกล่องโต้ตอบ จัดการ เพื่อลบออกทั้งหมด',
    'Removed entries': 'รายการที่ถูกลบ',
    'Removed projects': 'โปรเจกต์ที่ถูกลบ',
    "Historical log of entries you've dropped via the Remove button. Newest first. Read-only.": 'บันทึกประวัติของรายการที่คุณลบผ่านปุ่ม ลบ ใหม่สุดก่อน อ่านอย่างเดียว',
    'No removals recorded yet.': 'ยังไม่มีการลบที่บันทึกไว้',
    '   removed {when}': '   ลบ {when}',
    'first seen {when}': 'เห็นครั้งแรก {when}',
    'last active {when}': 'ใช้งานครั้งล่าสุด {when}',
    'Scratchpad — Claude Session Manager': 'สแครชแพด — ตัวจัดการเซสชัน Claude',
    'Notebook for arbitrary text. Edit freely; "Copy all" sends the whole thing to your clipboard.': 'สมุดบันทึกสำหรับข้อความใดๆ แก้ไขได้อย่างอิสระ; "คัดลอกทั้งหมด" จะส่งทั้งหมดไปยังคลิปบอร์ดของคุณ',
    'Clear scratchpad': 'ล้างสแครชแพด',
    'Erase the entire scratchpad?': 'ลบสแครชแพดทั้งหมด?',
    "Every project you've customized lives here, even ones that aren't currently running.": 'ทุกโปรเจกต์ที่คุณปรับแต่งอยู่ที่นี่ รวมถึงที่ไม่ได้กำลังทำงานอยู่',
    'No saved entries yet.': 'ยังไม่มีรายการที่บันทึกไว้',
    'Remove entry': 'ลบรายการ',
    'Remove this project entry?\n\n{path}\n\nCustomizations and tracking are forgotten. The folder on disk is not affected. If Claude is running in that folder, the tile will re-appear on the next scan.': 'ลบรายการโปรเจกต์นี้?\n\n{path}\n\nการปรับแต่งและการติดตามจะถูกลืม โฟลเดอร์บนดิสก์ ไม่ได้รับผลกระทบ ถ้า Claude กำลังทำงานในโฟลเดอร์นั้น แท็บจะปรากฏอีกครั้งในการสแกนครั้งถัดไป',
    '{shown} shown  ·  {hidden} hidden  ·  auto-refresh {seconds}s': '{shown} แสดง  ·  {hidden} ซ่อน  ·  รีเฟรชอัตโนมัติ {seconds}วิ',
    '{phrase}  ·  auto-refresh {seconds}s': '{phrase}  ·  รีเฟรชอัตโนมัติ {seconds}วิ',
    "All current sessions are hidden. Toggle 'Show hidden' or open Manage…": "เซสชันปัจจุบันทั้งหมดถูกซ่อน เปิด 'แสดงที่ซ่อน' หรือเปิด จัดการ…",
    'No Claude Code sessions detected.': 'ไม่พบเซสชัน Claude Code',
    'Launch another session here': 'เริ่มเซสชันอื่นที่นี่',
    'Kill orphan process': 'หยุดกระบวนการกำพร้า',
    'Resume a previous session here': 'ดำเนินเซสชันก่อนหน้าที่นี่',
    'Install Claude Code': 'ติดตั้ง Claude Code',
    'Install: {url}': 'ติดตั้ง: {url}',
    'Claude Code not found': 'ไม่พบ Claude Code',
    "Claude Code (the `claude` CLI) isn't installed or isn't on your PATH. Launching a session will fail until you install it.\n\nInstall Claude Code from:\n  {url}\n\nOpen the install page in your browser now?": 'Claude Code (CLI `claude`) ไม่ได้ติดตั้งหรือไม่อยู่ใน PATH ของคุณ การเริ่มเซสชันจะล้มเหลวจนกว่าคุณจะติดตั้ง\n\nติดตั้ง Claude Code จาก:\n  {url}\n\nเปิดหน้าติดตั้งในเบราว์เซอร์ตอนนี้?',
    'Add a project folder': 'เพิ่มโฟลเดอร์โปรเจกต์',
    'Start a Claude session?': 'เริ่มเซสชัน Claude?',
    'Start a Claude session in this folder now?\n\n{folder}': 'เริ่มเซสชัน Claude ในโฟลเดอร์นี้ตอนนี้?\n\n{folder}',
    'Cannot edit': 'แก้ไขไม่ได้',
    "This session has no working directory, so there's nothing to save preferences against.": 'เซสชันนี้ไม่มีไดเรกทอรีทำงาน จึงไม่มีที่ให้บันทึกค่ากำหนด',
    "Terminate pid {pid}?\n\nThis is meant for Claude processes whose terminal was closed and can't be focused. It's equivalent to `kill` (SIGTERM on POSIX).": 'หยุด pid {pid}?\n\nนี่มีไว้สำหรับกระบวนการ Claude ที่เทอร์มินัลถูกปิดและไม่สามารถโฟกัสได้ เทียบเท่ากับ `kill` (SIGTERM บน POSIX)',
    '(no window — cannot focus)': '(ไม่มีหน้าต่าง — โฟกัสไม่ได้)',
    '  pid {pid}': '  pid {pid}',
}


# Hindi
T["hi"] = {
    "Claude Session Manager": "Claude सत्र प्रबंधक",
    "Refresh": "ताज़ा करें",
    "Manage…": "प्रबंधित करें…",
    "+ Add folder…": "+ फ़ोल्डर जोड़ें…",
    "📝 Scratchpad": "📝 स्क्रैचपैड",
    "Show hidden": "छिपे हुए दिखाएं",
    "Fit height": "ऊँचाई फ़िट करें",
    "Cancel": "रद्द करें",
    "Save": "सहेजें",
    "Close": "बंद करें",
    "Clear": "साफ़ करें",
    "Edit…": "संपादित…",
    "Remove": "हटाएं",
    "Edit project": "परियोजना संपादित",
    "Manage projects": "परियोजनाएं प्रबंधित",
    "Pick icon": "आइकन चुनें",
    "Pick…": "चुनें…",
    "Language:": "भाषा:",
    "System default": "सिस्टम डिफ़ॉल्ट",
    "(takes effect immediately)": "(तुरंत प्रभावी)",
    "Saved project entries": "सहेजी गई परियोजना प्रविष्टियाँ",
    "Removed entries…": "हटाई गई प्रविष्टियाँ…",
    "(unknown)": "(अज्ञात)",
    "running": "चल रहा है",
    "windowless": "विंडो रहित",
    "pinned": "पिन किया",
    "hidden": "छिपा",
    "Pin to top": "ऊपर पिन करें",
    "Unpin": "अनपिन",
    "Hide": "छिपाएं",
    "Unhide": "दिखाएं",
    "Hide from list": "सूची से छिपाएं",
    "Open folder": "फ़ोल्डर खोलें",
    "Copy path": "पथ कॉपी करें",
    "Focus window": "विंडो फ़ोकस",
    "Launch session here": "यहाँ सत्र शुरू करें",
    "Open terminal here": "यहाँ टर्मिनल खोलें",
    "Scratchpad": "स्क्रैचपैड",
    "Copy all": "सब कॉपी",
    "by {name}": "द्वारा {name}",
    "in the future": "भविष्य में",
    "just now": "अभी अभी",
    "  (hidden)": "  (छिपा)",
    "Couldn't find the Claude Code CLI (`claude`). Either "
    "it isn't installed yet, or it's installed but not on "
    "your PATH. This app monitors and orchestrates running "
    "Claude Code sessions — you'll need it reachable to "
    "launch or resume.":
        "Claude Code CLI (`claude`) नहीं मिली। या तो अभी इंस्टॉल "
        "नहीं है, या इंस्टॉल है लेकिन आपके PATH में नहीं है। यह "
        "ऐप चल रहे Claude Code सेशन की निगरानी और प्रबंधन करता "
        "है — सेशन शुरू करने या फिर से शुरू करने के लिए इसका "
        "सुलभ होना ज़रूरी है।",
    'Pick an emoji, or Clear to remove the icon': 'एक emoji चुनें, या आइकन हटाने के लिए Clear दबाएं',
    'Label': 'लेबल',
    'override the folder name (blank = use folder name)': 'फ़ोल्डर का नाम बदलें (खाली = फ़ोल्डर का नाम उपयोग करें)',
    'Note': 'नोट',
    'one-liner shown under the cwd': 'पथ के नीचे दिखाया गया एक-पंक्ति का टेक्स्ट',
    'Reset to defaults': 'डिफ़ॉल्ट पर रीसेट करें',
    'Icon': 'आइकन',
    'pick an emoji or type/paste your own': 'एक emoji चुनें या अपना खुद का टाइप/पेस्ट करें',
    'Color': 'रंग',
    'override the auto-hashed color (blank = auto)': 'स्वतः-निर्मित रंग बदलें (खाली = स्वतः)',
    "Clear this project's saved preferences (icon, label, color, pin, hide, note)?\n\nThe project stays in the list — use Remove in the Manage dialog to drop it entirely.": 'इस प्रोजेक्ट की सहेजी गई सेटिंग्स (आइकन, लेबल, रंग, पिन, छिपाएं, नोट) साफ़ करें?\n\nप्रोजेक्ट सूची में बना रहता है — पूरी तरह हटाने के लिए प्रबंधन डायलॉग में Remove का उपयोग करें।',
    'Removed entries': 'हटाई गई प्रविष्टियाँ',
    'Removed projects': 'हटाए गए प्रोजेक्ट',
    "Historical log of entries you've dropped via the Remove button. Newest first. Read-only.": 'Remove बटन के माध्यम से आपके द्वारा हटाई गई प्रविष्टियों का ऐतिहासिक लॉग। नवीनतम पहले। केवल-पढ़ने के लिए।',
    'No removals recorded yet.': 'अभी तक कोई हटाव दर्ज नहीं किया गया।',
    '   removed {when}': '   हटाया गया {when}',
    'first seen {when}': 'पहली बार देखा {when}',
    'last active {when}': 'अंतिम सक्रिय {when}',
    'Scratchpad — Claude Session Manager': 'स्क्रैचपैड — Claude सत्र प्रबंधक',
    'Notebook for arbitrary text. Edit freely; "Copy all" sends the whole thing to your clipboard.': 'किसी भी टेक्स्ट के लिए नोटबुक। स्वतंत्र रूप से संपादित करें; "सब कॉपी" पूरी चीज़ को आपके क्लिपबोर्ड पर भेजता है।',
    'Clear scratchpad': 'स्क्रैचपैड साफ़ करें',
    'Erase the entire scratchpad?': 'पूरा स्क्रैचपैड मिटाएं?',
    "Every project you've customized lives here, even ones that aren't currently running.": 'आपके द्वारा अनुकूलित किया गया हर प्रोजेक्ट यहाँ है, वे भी जो वर्तमान में नहीं चल रहे हैं।',
    'No saved entries yet.': 'अभी तक कोई सहेजी गई प्रविष्टि नहीं।',
    'Remove entry': 'प्रविष्टि हटाएं',
    'Remove this project entry?\n\n{path}\n\nCustomizations and tracking are forgotten. The folder on disk is not affected. If Claude is running in that folder, the tile will re-appear on the next scan.': 'इस प्रोजेक्ट प्रविष्टि को हटाएं?\n\n{path}\n\nअनुकूलन और ट्रैकिंग भुला दी जाती है। डिस्क पर फ़ोल्डर प्रभावित नहीं होता। यदि उस फ़ोल्डर में Claude चल रहा है, तो अगले स्कैन में टाइल फिर से दिखाई देगा।',
    '{shown} shown  ·  {hidden} hidden  ·  auto-refresh {seconds}s': '{shown} दिखाए  ·  {hidden} छिपाए  ·  ऑटो-रिफ्रेश {seconds}से',
    '{phrase}  ·  auto-refresh {seconds}s': '{phrase}  ·  ऑटो-रिफ्रेश {seconds}से',
    "All current sessions are hidden. Toggle 'Show hidden' or open Manage…": "सभी वर्तमान सत्र छिपे हुए हैं। 'छिपे हुए दिखाएं' टॉगल करें या प्रबंधन खोलें…",
    'No Claude Code sessions detected.': 'कोई Claude Code सत्र नहीं मिला।',
    'Launch another session here': 'यहाँ एक और सत्र शुरू करें',
    'Kill orphan process': 'अनाथ प्रक्रिया समाप्त करें',
    'Resume a previous session here': 'यहाँ पिछले सत्र को फिर से शुरू करें',
    'Install Claude Code': 'Claude Code इंस्टॉल करें',
    'Install: {url}': 'इंस्टॉल: {url}',
    'Claude Code not found': 'Claude Code नहीं मिला',
    "Claude Code (the `claude` CLI) isn't installed or isn't on your PATH. Launching a session will fail until you install it.\n\nInstall Claude Code from:\n  {url}\n\nOpen the install page in your browser now?": 'Claude Code (`claude` CLI) इंस्टॉल नहीं है या आपके PATH में नहीं है। सत्र शुरू करने में विफलता होगी जब तक आप इसे इंस्टॉल नहीं करते।\n\nClaude Code यहाँ से इंस्टॉल करें:\n  {url}\n\nअभी ब्राउज़र में इंस्टॉल पेज खोलें?',
    'Add a project folder': 'प्रोजेक्ट फ़ोल्डर जोड़ें',
    'Start a Claude session?': 'Claude सत्र शुरू करें?',
    'Start a Claude session in this folder now?\n\n{folder}': 'अभी इस फ़ोल्डर में Claude सत्र शुरू करें?\n\n{folder}',
    'Cannot edit': 'संपादित नहीं कर सकते',
    "This session has no working directory, so there's nothing to save preferences against.": 'इस सत्र की कोई कार्यशील डायरेक्टरी नहीं है, इसलिए प्राथमिकताओं को सहेजने के लिए कुछ नहीं है।',
    "Terminate pid {pid}?\n\nThis is meant for Claude processes whose terminal was closed and can't be focused. It's equivalent to `kill` (SIGTERM on POSIX).": 'pid {pid} को समाप्त करें?\n\nयह उन Claude प्रक्रियाओं के लिए है जिनका टर्मिनल बंद कर दिया गया है और जिन पर ध्यान केंद्रित नहीं किया जा सकता। यह `kill` (POSIX पर SIGTERM) के बराबर है।',
    '(no window — cannot focus)': '(कोई विंडो नहीं — फ़ोकस नहीं किया जा सकता)',
    '  pid {pid}': '  pid {pid}',
}


# ---- plurals --------------------------------------------------------------
# Plural translations indexed by language code. Each value is a dict
# mapping (singular_en, plural_en) -> tuple of forms in the target
# language. Tuple length matches the locale's plural-form count.
#   en/es/fr/it/de/pt_BR/nl/id/tr: 2 forms (n==1 / other)
#   ru/pl: 3 forms (one / few / many)
#   ar: 6 forms (zero/one/two/few/many/other)
#   ja/ko/zh_CN/th/vi: 1 form

TP: dict[str, dict[tuple[str, str], tuple[str, ...]]] = {
    "es": {("{n} session", "{n} sessions"):
           ("{n} sesión", "{n} sesiones")},
    "fr": {("{n} session", "{n} sessions"):
           ("{n} session", "{n} sessions")},
    "it": {("{n} session", "{n} sessions"):
           ("{n} sessione", "{n} sessioni")},
    "de": {("{n} session", "{n} sessions"):
           ("{n} Sitzung", "{n} Sitzungen")},
    "pt_BR": {("{n} session", "{n} sessions"):
              ("{n} sessão", "{n} sessões")},
    "ja": {("{n} session", "{n} sessions"): ("{n} セッション",)},
    "ko": {("{n} session", "{n} sessions"): ("{n}개 세션",)},
    "zh_CN": {("{n} session", "{n} sessions"): ("{n} 个会话",)},
    "ru": {("{n} session", "{n} sessions"):
           ("{n} сессия", "{n} сессии", "{n} сессий")},
    "ar": {("{n} session", "{n} sessions"):
           ("لا جلسات", "جلسة واحدة", "جلستان",
            "{n} جلسات", "{n} جلسة", "{n} جلسة")},
    "nl": {("{n} session", "{n} sessions"):
           ("{n} sessie", "{n} sessies")},
    "pl": {("{n} session", "{n} sessions"):
           ("{n} sesja", "{n} sesje", "{n} sesji")},
    "tr": {("{n} session", "{n} sessions"):
           ("{n} oturum", "{n} oturum")},
    "id": {("{n} session", "{n} sessions"):
           ("{n} sesi", "{n} sesi")},
    "vi": {("{n} session", "{n} sessions"): ("{n} phiên",)},
    "th": {("{n} session", "{n} sessions"): ("{n} เซสชัน",)},
    "hi": {("{n} session", "{n} sessions"):
           ("{n} सत्र", "{n} सत्र")},
    "ur": {("{n} session", "{n} sessions"):
           ("{n} سیشن", "{n} سیشنز")},
    "fa": {("{n} session", "{n} sessions"):
           ("{n} جلسه", "{n} جلسه")},
}
