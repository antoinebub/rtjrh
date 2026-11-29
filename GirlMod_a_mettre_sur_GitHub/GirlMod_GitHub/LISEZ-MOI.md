# Girl Mod : obtenir le fichier .jar sans rien installer

Le mod ne peut pas être compilé ici : c'est GitHub qui le fait pour toi, gratuitement.

1. Crée un compte sur https://github.com (gratuit).
2. Clique sur « + » en haut à droite → « New repository ». Nom : girlmod. Laisse « Public ». « Create repository ».
3. Sur la page du dépôt vide : « uploading an existing file ». Glisse TOUT le contenu de ce dossier (pas le dossier lui-même),
   y compris le dossier « .github ». Puis « Commit changes ».
   (Si le dossier .github n'est pas pris : « Add file » → « Create new file », nom `.github/workflows/build.yml`, colle le contenu du fichier build.yml.)
4. Onglet « Actions » → « Compiler Girl Mod » → « Run workflow ». Attends 10 à 20 minutes (la génération des 2 000 vêtements prend un moment).
5. Clique sur l'exécution terminée, tout en bas dans « Artifacts » : télécharge **GirlMod-a-glisser-dans-mods**. C'est un zip avec 2 fichiers .jar :
   - fabric-api-….jar
   - girlmod-1.0.0.jar
6. Mets les DEUX .jar dans le dossier des mods Fabric de ton launcher.

## Où les mettre
- Launcher officiel : installe Fabric (https://fabricmc.net/use/installer/), lance le profil Fabric, dossier `.minecraft/mods`.
- Lunar Client : il charge des mods Fabric (en bêta) via son module Fabric. Vérifie que la 1.21.11 est disponible dans Lunar ; sinon utilise le launcher officiel.

## Si la compilation échoue (croix rouge)
Télécharge l'artefact « journal-de-compilation » (ou copie les lignes en rouge du journal) et envoie-le moi : je corrige.
