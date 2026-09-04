# 🖥️ Petit cours : commandes de terminal utiles dans VS Code sous Windows

Dans **VS Code**, le terminal intégré permet de :

- naviguer entre les dossiers ;
- créer, copier, déplacer et supprimer des fichiers ;
- rechercher des fichiers et du contenu ;
- lancer des programmes ;
- installer des dépendances ;
- utiliser Git ;
- lancer un serveur de développement.

Sous Windows, VS Code utilise généralement **PowerShell** par défaut.

> Dans ce cours, les commandes PowerShell sont indiquées avec le langage `powershell`.
> Les résultats affichés dans le terminal utilisent le langage `text`.

---

## 1. Ouvrir le terminal dans VS Code

Raccourci clavier :

```text
Ctrl + `
```

Tu peux aussi utiliser le menu :

```text
Terminal → Nouveau terminal
```

Pour choisir le type de terminal, clique sur la flèche située à côté du bouton `+` dans le panneau du terminal.

Tu peux généralement choisir entre :

- PowerShell ;
- Invite de commandes (`cmd`) ;
- Git Bash ;
- WSL, si installé.

Dans ce cours, nous utiliserons principalement **PowerShell**.

---

## 2. Comprendre l'invite PowerShell

Quand tu ouvres PowerShell, tu peux voir quelque chose comme :

```text
PS C:\Users\Lucas\Documents\mon-projet>
```

Cela signifie que ton terminal se trouve actuellement dans :

```text
C:\Users\Lucas\Documents\mon-projet
```

Le dossier dans lequel tu te trouves est appelé le **dossier courant**.

La partie :

```text
PS
```

indique que tu utilises PowerShell.

La partie :

```text
C:\Users\Lucas\Documents\mon-projet
```

indique le chemin du dossier actuel.

Le symbole :

```text
>
```

indique que PowerShell attend une commande.

---

## 3. Savoir dans quel dossier on se trouve avec `Get-Location`

La commande PowerShell complète pour afficher le dossier courant est :

```bash
Get-Location
```

Exemple :

```bash
PS C:\Users\Lucas\Documents\mon-projet> Get-Location
```

Sortie possible :

```text
Path
----
C:\Users\Lucas\Documents\mon-projet
```

`Get-Location` signifie littéralement :

> Obtenir l'emplacement actuel.

PowerShell affiche un objet contenant une propriété appelée `Path`.

Tu peux afficher uniquement le chemin avec :

```bash
(Get-Location).Path
```

Résultat :

```text
C:\Users\Lucas\Documents\mon-projet
```

### Alias de `Get-Location`

PowerShell possède un alias plus court :

```bash
pwd
```

Les deux commandes sont équivalentes :

```bash
Get-Location
```

```bash
pwd
```

> 💡 `pwd` est pratique pour aller vite, mais `Get-Location` est plus explicite et plus facile à comprendre lorsqu'on débute.

---

## 4. Voir les fichiers et dossiers avec `Get-ChildItem`

La commande PowerShell complète pour afficher le contenu d'un dossier est :

```bash
Get-ChildItem
```

Elle permet de lister :

- les fichiers ;
- les dossiers ;
- les sous-dossiers ;
- certaines informations comme la taille et la date de modification.

Exemple :

```bash
Get-ChildItem
```

Sortie possible :

```text
    Directory: C:\Users\Lucas\Documents\mon-projet

Mode                 LastWriteTime         Length Name
----                 -------------         ------ ----
d-----                12/03/2025 10:15            images
d-----                12/03/2025 10:20            src
-a----                12/03/2025 10:10            245 index.html
-a----                12/03/2025 10:12            512 script.js
-a----                12/03/2025 10:13            890 style.css
```

### Comprendre les colonnes

### `Mode`

Indique le type d'élément.

Exemple :

```text
d-----
```

Le `d` signifie qu'il s'agit d'un dossier.

Exemple :

```text
-a----
```

Le `-` indique généralement qu'il s'agit d'un fichier.

### `LastWriteTime`

Indique la date et l'heure de la dernière modification.

### `Length`

Indique la taille du fichier en octets.

Pour un dossier, cette colonne est généralement vide.

### `Name`

Indique le nom du fichier ou du dossier.

---

### Alias de `Get-ChildItem`

PowerShell possède plusieurs alias courants :

```bash
Get-ChildItem
```

```bash
ls
```

```bash
dir
```

Ces commandes produisent généralement le même résultat dans PowerShell.

> ⚠️ Attention : `ls` et `dir` sont des alias PowerShell. Ce ne sont pas les noms complets des commandes PowerShell.

---

## 5. Utiliser `Get-ChildItem` avec un chemin

Tu peux afficher le contenu d'un dossier précis sans te déplacer dedans.

```bash
Get-ChildItem C:\Users\Lucas\Documents
```

Avec un chemin contenant des espaces :

```bash
Get-ChildItem "C:\Users\Lucas\Mes Projets"
```

Tu peux aussi utiliser un chemin relatif :

```bash
Get-ChildItem .\images
```

Ici :

```text
.
```

représente le dossier courant.

---

## 6. Afficher uniquement les fichiers ou les dossiers

### Afficher uniquement les fichiers

```bash
Get-ChildItem -File
```

Exemple de résultat :

```text
index.html
script.js
style.css
README.md
```

### Afficher uniquement les dossiers

```bash
Get-ChildItem -Directory
```

Exemple de résultat :

```text
images
src
tests
```

Ces paramètres sont appelés des **paramètres de commande**.

---

## 7. Afficher les fichiers cachés

Par défaut, certains éléments cachés ne sont pas affichés.

Pour afficher tous les éléments, y compris les éléments cachés :

```bash
Get-ChildItem -Force
```

Exemple :

```bash
Get-ChildItem -Force
```

Tu peux voir des éléments comme :

```text
.git
.gitignore
.vscode
```

Le dossier `.git` est créé lorsque tu initialises un dépôt Git.

Le dossier `.vscode` peut contenir des paramètres spécifiques à VS Code.

---

## 8. Afficher le contenu des sous-dossiers avec `-Recurse`

Pour afficher les fichiers et dossiers du dossier actuel ainsi que ceux de tous ses sous-dossiers :

```bash
Get-ChildItem -Recurse
```

Exemple :

```bash
Get-ChildItem -Recurse
```

Cette commande peut produire beaucoup de résultats.

Pour afficher uniquement les fichiers de manière récursive :

```bash
Get-ChildItem -File -Recurse
```

Pour rechercher dans un dossier précis :

```bash
Get-ChildItem .\src -File -Recurse
```

> ⚠️ Utilise `-Recurse` avec prudence dans de grands dossiers, car PowerShell peut parcourir un très grand nombre de fichiers.

---

## 9. Rechercher des fichiers avec `-Filter`

Pour rechercher uniquement les fichiers JavaScript :

```bash
Get-ChildItem -Filter "*.js"
```

Pour rechercher les fichiers Markdown :

```bash
Get-ChildItem -Filter "*.md"
```

Pour rechercher les fichiers HTML dans tous les sous-dossiers :

```bash
Get-ChildItem -Filter "*.html" -File -Recurse
```

Tu peux également utiliser un chemin :

```bash
Get-ChildItem .\src -Filter "*.js" -File -Recurse
```

---

## 10. Rechercher avec `-Include`

Tu peux rechercher plusieurs extensions :

```bash
Get-ChildItem -Include "*.js", "*.ts" -File -Recurse
```

Cette commande recherche :

- les fichiers `.js` ;
- les fichiers `.ts` ;
- dans le dossier courant et ses sous-dossiers.

Autre exemple :

```bash
Get-ChildItem -Include "*.html", "*.css", "*.js" -File -Recurse
```

---

## 11. Rechercher avec `-Name`

Pour afficher uniquement les noms des éléments :

```bash
Get-ChildItem -Name
```

Résultat :

```text
index.html
script.js
style.css
images
src
```

Avec une recherche récursive :

```bash
Get-ChildItem -Name -Recurse
```

Pour afficher uniquement les noms des fichiers JavaScript :

```bash
Get-ChildItem -Name -Filter "*.js" -File -Recurse
```

---

## 12. Trier les résultats avec `Sort-Object`

PowerShell permet de trier les résultats.

### Trier par nom

```bash
Get-ChildItem | Sort-Object Name
```

### Trier par taille

```bash
Get-ChildItem -File | Sort-Object Length
```

### Trier par taille décroissante

```bash
Get-ChildItem -File | Sort-Object Length -Descending
```

### Trier par date de modification

```bash
Get-ChildItem | Sort-Object LastWriteTime
```

### Afficher les fichiers les plus récents en premier

```bash
Get-ChildItem | Sort-Object LastWriteTime -Descending
```

---

## 13. Sélectionner certaines propriétés avec `Select-Object`

Par défaut, PowerShell affiche plusieurs colonnes.

Tu peux choisir les propriétés à afficher :

```bash
Get-ChildItem -File | Select-Object Name, Length, LastWriteTime
```

Résultat possible :

```text
Name         Length LastWriteTime
----         ------ -------------
index.html      245 12/03/2025 10:10
script.js       512 12/03/2025 10:12
style.css      890 12/03/2025 10:13
```

Afficher uniquement les noms :

```bash
Get-ChildItem | Select-Object -ExpandProperty Name
```

La commande `-ExpandProperty` permet d'afficher directement la valeur d'une propriété.

---

## 14. Compter les fichiers avec `Measure-Object`

Pour compter les fichiers du dossier courant :

```bash
(Get-ChildItem -File).Count
```

Pour compter tous les fichiers d'un projet, y compris les sous-dossiers :

```bash
(Get-ChildItem -File -Recurse).Count
```

Autre méthode :

```bash
Get-ChildItem -File | Measure-Object
```

Résultat possible :

```text
Count    : 4
Average  :
Sum      :
Maximum  :
Minimum  :
Property :
```

---

## 15. Comprendre les objets PowerShell

PowerShell ne manipule pas seulement du texte.

La commande :

```bash
Get-ChildItem
```

retourne des **objets** représentant les fichiers et les dossiers.

Chaque objet possède des propriétés, par exemple :

- `Name` ;
- `FullName` ;
- `Length` ;
- `Extension` ;
- `CreationTime` ;
- `LastWriteTime` ;
- `Attributes`.

Tu peux afficher les propriétés disponibles avec :

```bash
Get-ChildItem | Get-Member
```

Exemple de résultat :

```text
TypeName: System.IO.FileInfo

Name          MemberType    Definition
----          ----------    ----------
Name          Property      string Name {get;}
Length        Property      long Length {get;}
Extension     Property      string Extension {get;}
FullName      Property      string FullName {get;}
LastWriteTime Property      datetime LastWriteTime {get;}
```

Pour un dossier, PowerShell utilise généralement un objet de type :

```text
System.IO.DirectoryInfo
```

Pour un fichier :

```text
System.IO.FileInfo
```

> 💡 C'est une différence importante avec Bash : PowerShell peut transmettre des objets complets entre les commandes, pas seulement du texte.

---

## 16. Utiliser le pipeline `|`

Le symbole :

```text
|
```

s'appelle le **pipeline**.

Il permet d'envoyer le résultat d'une commande vers une autre commande.

Exemple :

```bash
Get-ChildItem | Sort-Object Name
```

Cette commande :

1. récupère les fichiers et dossiers ;
2. les envoie à `Sort-Object` ;
3. les trie par nom.

Autre exemple :

```bash
Get-ChildItem -File | Where-Object Length -gt 1000
```

Cette commande affiche les fichiers dont la taille est supérieure à 1000 octets.

---

## 17. Filtrer avec `Where-Object`

### Fichiers de plus de 1 Ko

```bash
Get-ChildItem -File | Where-Object Length -gt 1KB
```

### Fichiers dont l'extension est `.js`

```bash
Get-ChildItem -File | Where-Object Extension -eq ".js"
```

### Fichiers modifiés aujourd'hui

```bash
Get-ChildItem -File | Where-Object LastWriteTime -ge (Get-Date).Date
```

### Fichiers dont le nom contient `test`

```bash
Get-ChildItem -File | Where-Object Name -like "*test*"
```

### Fichiers qui ne sont pas des fichiers Markdown

```bash
Get-ChildItem -File | Where-Object Extension -ne ".md"
```

---

## 18. Les opérateurs de comparaison PowerShell

PowerShell utilise des opérateurs spécifiques.

| Opérateur   | Signification                         |
| ----------- | ------------------------------------- |
| `-eq`       | égal à                                |
| `-ne`       | différent de                          |
| `-gt`       | supérieur à                           |
| `-ge`       | supérieur ou égal à                   |
| `-lt`       | inférieur à                           |
| `-le`       | inférieur ou égal à                   |
| `-like`     | correspond à un motif                 |
| `-notlike`  | ne correspond pas à un motif          |
| `-match`    | correspond à une expression régulière |
| `-contains` | contient une valeur                   |

Exemples :

```bash
Get-ChildItem -File | Where-Object Length -gt 500
```

```bash
Get-ChildItem -File | Where-Object Extension -eq ".html"
```

```bash
Get-ChildItem -File | Where-Object Name -like "test*"
```

---

## 19. Afficher le chemin complet avec `FullName`

Pour afficher le chemin complet de chaque fichier :

```bash
Get-ChildItem -File | Select-Object FullName
```

Exemple :

```text
FullName
--------
C:\Users\Lucas\Documents\mon-projet\index.html
C:\Users\Lucas\Documents\mon-projet\script.js
```

Pour afficher uniquement les chemins :

```bash
Get-ChildItem -File | Select-Object -ExpandProperty FullName
```

---

## 20. Afficher les extensions avec `Extension`

```bash
Get-ChildItem -File | Select-Object Name, Extension
```

Résultat possible :

```text
Name         Extension
----         ---------
index.html   .html
script.js    .js
style.css    .css
README.md    .md
```

---

## 21. Afficher la taille des fichiers

```bash
Get-ChildItem -File | Select-Object Name, Length
```

Pour afficher la taille en kilo-octets :

```bash
Get-ChildItem -File |
    Select-Object Name, @{Name="TailleKo"; Expression={[math]::Round($_.Length / 1KB, 2)}}
```

Résultat possible :

```text
Name         TailleKo
----         --------
index.html   0.24
script.js    0.50
style.css    0.87
```

Dans cette commande :

- `$_` représente l'objet actuellement traité ;
- `.Length` représente la taille du fichier ;
- `1KB` représente 1024 octets ;
- `[math]::Round(..., 2)` arrondit à deux décimales.

---

## 22. Afficher les fichiers les plus volumineux

```bash
Get-ChildItem -File -Recurse |
    Sort-Object Length -Descending |
    Select-Object -First 10 Name, Length, FullName
```

Cette commande affiche les dix fichiers les plus volumineux.

Elle utilise plusieurs étapes :

1. rechercher les fichiers ;
2. les trier par taille décroissante ;
3. garder les dix premiers ;
4. afficher leur nom, leur taille et leur chemin.

---

## 23. Rechercher du contenu dans les fichiers avec `Select-String`

Pour rechercher un mot dans un fichier :

```bash
Select-String -Path .\README.md -Pattern "installation"
```

Pour rechercher un mot dans plusieurs fichiers JavaScript :

```bash
Select-String -Path .\*.js -Pattern "console.log"
```

Pour rechercher récursivement dans un projet :

```bash
Get-ChildItem -File -Recurse |
    Select-String -Pattern "TODO"
```

Résultat possible :

```text
src\app.js:12:    // TODO: améliorer cette fonction
src\utils.js:8:    // TODO: ajouter une validation
```

`Select-String` est comparable à `grep` sous Bash.

---

## 24. Rechercher sans tenir compte des majuscules

Par défaut, PowerShell effectue généralement une recherche qui ne tient pas compte de la casse.

```bash
Select-String -Path .\README.md -Pattern "projet"
```

Cette commande peut trouver :

```text
Projet
projet
PROJET
```

Pour forcer une recherche sensible à la casse :

```bash
Select-String -Path .\README.md -Pattern "Projet" -CaseSensitive
```

---

## 25. Rechercher plusieurs extensions

```bash
Get-ChildItem -File -Recurse -Include "*.js", "*.ts" |
    Select-String -Pattern "fetch"
```

Cette commande recherche `fetch` dans les fichiers JavaScript et TypeScript.

---

## 26. Se déplacer avec `Set-Location`

La commande complète pour changer de dossier est :

```bash
Set-Location nom-du-dossier
```

Exemple :

```bash
Set-Location Documents
```

Alias courants :

```bash
cd Documents
```

```bash
sl Documents
```

Pour revenir au dossier parent :

```bash
Set-Location ..
```

Pour aller dans un chemin complet :

```bash
Set-Location "C:\Users\Lucas\Documents\mon-projet"
```

---

## 27. Créer un dossier avec `New-Item`

La commande complète pour créer un dossier est :

```bash
New-Item -ItemType Directory -Name "mon-dossier"
```

Exemple :

```bash
New-Item -ItemType Directory -Name "images"
```

Alias plus court :

```bash
mkdir images
```

Tu peux créer plusieurs dossiers :

```bash
New-Item -ItemType Directory -Name "src", "tests", "docs"
```

Créer un dossier à un emplacement précis :

```bash
New-Item -ItemType Directory -Path "C:\Users\Lucas\Documents\mon-projet"
```

---

## 28. Créer un fichier avec `New-Item`

La commande complète est :

```bash
New-Item -ItemType File -Name "fichier.txt"
```

Exemple :

```bash
New-Item -ItemType File -Name "index.html"
```

Créer un fichier dans un dossier précis :

```bash
New-Item -ItemType File -Path ".\src\app.js"
```

Créer plusieurs fichiers :

```bash
New-Item -ItemType File -Name "index.html", "style.css", "script.js"
```

> ⚠️ Si le fichier existe déjà, PowerShell peut afficher une erreur ou refuser de le remplacer selon la commande utilisée.

---

## 29. Écrire du contenu avec `Set-Content`

Pour créer un fichier et lui ajouter du contenu :

```bash
Set-Content -Path "message.txt" -Value "Bonjour !"
```

Afficher le contenu :

```bash
Get-Content message.txt
```

Résultat :

```text
Bonjour !
```

Créer un fichier HTML :

```bash
Set-Content -Path "index.html" -Value @"
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <title>Mon site</title>
</head>
<body>
    <h1>Bonjour !</h1>
</body>
</html>
"@
```

> 💡 La syntaxe `@" ... "@` permet d'écrire plusieurs lignes dans une chaîne PowerShell.

---

## 30. Ajouter du contenu avec `Add-Content`

`Set-Content` remplace le contenu existant.

Pour ajouter du contenu à la fin d'un fichier, utilise :

```bash
Add-Content -Path "message.txt" -Value "Nouvelle ligne"
```

Exemple :

```bash
Set-Content message.txt "Première ligne"
Add-Content message.txt "Deuxième ligne"
```

Afficher le résultat :

```bash
Get-Content message.txt
```

Résultat :

```text
Première ligne
Deuxième ligne
```

---

## 31. Lire un fichier avec `Get-Content`

Commande complète :

```bash
Get-Content fichier.txt
```

Alias courant :

```bash
cat fichier.txt
```

Tu peux aussi utiliser :

```bash
type fichier.txt
```

Afficher les cinq premières lignes :

```bash
Get-Content fichier.txt -TotalCount 5
```

Afficher les dernières lignes :

```bash
Get-Content fichier.txt -Tail 5
```

Suivre un fichier en temps réel :

```bash
Get-Content journal.log -Wait
```

Cette dernière commande est utile pour observer un fichier de journalisation pendant qu'il est modifié.

---

## 32. Copier avec `Copy-Item`

Pour copier un fichier :

```bash
Copy-Item -Path "index.html" -Destination "index-copie.html"
```

Version courte :

```bash
Copy-Item index.html index-copie.html
```

Copier un fichier dans un dossier :

```bash
Copy-Item index.html .\backup\
```

Copier plusieurs fichiers :

```bash
Copy-Item *.js .\backup\
```

Copier un dossier et son contenu :

```bash
Copy-Item .\src .\backup\src -Recurse
```

Forcer le remplacement d'un fichier existant :

```bash
Copy-Item index.html index-copie.html -Force
```

---

## 33. Déplacer avec `Move-Item`

Déplacer un fichier :

```bash
Move-Item -Path "image.png" -Destination ".\images\"
```

Déplacer plusieurs fichiers :

```bash
Move-Item *.png .\images\
```

Déplacer un dossier :

```bash
Move-Item .\ancien-dossier .\nouveau-dossier
```

---

## 34. Renommer avec `Rename-Item`

Renommer un fichier :

```bash
Rename-Item -Path "ancien.txt" -NewName "nouveau.txt"
```

Renommer un dossier :

```bash
Rename-Item -Path "ancien-dossier" -NewName "nouveau-dossier"
```

Exemple :

```bash
Rename-Item test.js script.js
```

> 💡 Renommer un fichier revient à modifier son nom dans le même dossier.

---

## 35. Supprimer avec `Remove-Item`

Supprimer un fichier :

```bash
Remove-Item fichier.txt
```

Supprimer plusieurs fichiers :

```bash
Remove-Item *.tmp
```

Supprimer un dossier vide :

```bash
Remove-Item mon-dossier
```

Supprimer un dossier et son contenu :

```bash
Remove-Item mon-dossier -Recurse
```

Forcer la suppression :

```bash
Remove-Item mon-dossier -Recurse -Force
```

> ⚠️ `Remove-Item` peut supprimer définitivement les éléments. Vérifie toujours le chemin avant d'utiliser cette commande.

---

## 36. Vérifier l'existence d'un fichier avec `Test-Path`

Pour vérifier si un fichier existe :

```bash
Test-Path .\index.html
```

Résultat :

```text
True
```

Si le fichier n'existe pas :

```text
False
```

Vérifier un dossier :

```bash
Test-Path .\images
```

Vérifier qu'un chemin correspond à un fichier :

```bash
Test-Path .\index.html -PathType Leaf
```

Vérifier qu'un chemin correspond à un dossier :

```bash
Test-Path .\images -PathType Container
```

---

## 37. Obtenir des informations détaillées avec `Get-Item`

`Get-ChildItem` sert principalement à lister le contenu d'un dossier.

`Get-Item` sert à obtenir des informations sur un élément précis.

```bash
Get-Item .\index.html
```

Afficher les propriétés :

```bash
Get-Item .\index.html | Format-List *
```

Tu peux voir :

- le chemin complet ;
- la taille ;
- la date de création ;
- la date de modification ;
- les attributs ;
- le nom ;
- l'extension.

Exemple :

```bash
(Get-Item .\index.html).FullName
```

```bash
(Get-Item .\index.html).Length
```

---

## 38. Afficher la date et l'heure avec `Get-Date`

```bash
Get-Date
```

Sortie possible :

```text
12 mars 2025 14:30:25
```

Afficher uniquement la date :

```bash
Get-Date -Format "dd/MM/yyyy"
```

Afficher une date au format année-mois-jour :

```bash
Get-Date -Format "yyyy-MM-dd"
```

Afficher l'heure :

```bash
Get-Date -Format "HH:mm:ss"
```

---

## 39. Voir les processus avec `Get-Process`

Afficher les processus en cours :

```bash
Get-Process
```

Rechercher un processus précis :

```bash
Get-Process -Name "node"
```

Rechercher Python :

```bash
Get-Process -Name "python"
```

Arrêter un processus :

```bash
Stop-Process -Name "node"
```

> ⚠️ Utilise `Stop-Process` avec prudence. Tu peux arrêter un programme important.

---

## 40. Voir les variables d'environnement avec `Get-ChildItem Env:`

PowerShell représente les variables d'environnement dans le lecteur virtuel :

```text
Env:
```

Pour afficher toutes les variables :

```bash
Get-ChildItem Env:
```

Alias :

```bash
dir Env:
```

Afficher la variable `PATH` :

```bash
Get-ChildItem Env:PATH
```

Ou :

```bash
$env:PATH
```

Afficher une variable précise :

```bash
$env:USERNAME
```

```bash
$env:USERPROFILE
```

```bash
$env:TEMP
```

---

## 41. Modifier une variable d'environnement temporairement

Pour définir une variable uniquement dans la session actuelle :

```bash
$env:MODE = "development"
```

Vérifier sa valeur :

```bash
$env:MODE
```

Résultat :

```text
development
```

Cette variable disparaîtra lorsque tu fermeras le terminal.

Pour supprimer la variable :

```bash
Remove-Item Env:MODE
```

---

## 42. Lancer un programme Python

Si Python est installé :

```bash
python main.py
```

Par exemple, avec ce fichier :

```python
print("Bonjour !")
```

Lance :

```bash
python main.py
```

Résultat :

```text
Bonjour !
```

Vérifier la version de Python :

```bash
python --version
```

Tu peux aussi utiliser le lanceur Python sous Windows :

```bash
py --version
```

Lancer un fichier avec `py` :

```bash
py main.py
```

---

## 43. Installer un package Python avec `pip`

Installer un package :

```bash
python -m pip install requests
```

Mettre à jour un package :

```bash
python -m pip install --upgrade requests
```

Désinstaller un package :

```bash
python -m pip uninstall requests
```

Afficher les packages installés :

```bash
python -m pip list
```

Afficher les informations d'un package :

```bash
python -m pip show requests
```

---

## 44. Créer un environnement virtuel Python

Dans ton projet :

```bash
python -m venv .venv
```

Cela crée un dossier :

```text
.venv
```

Activer l'environnement virtuel dans PowerShell :

```bash
.\.venv\Scripts\Activate.ps1
```

Une fois activé, ton terminal peut afficher :

```text
(.venv) PS C:\Users\Lucas\Documents\mon-projet>
```

Pour quitter l'environnement virtuel :

```bash
deactivate
```

Si PowerShell bloque l'activation des scripts, tu peux rencontrer une erreur liée à la politique d'exécution.

Pour autoriser les scripts locaux pour ton utilisateur :

```bash
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

> ⚠️ Ne modifie pas la politique d'exécution sans comprendre ce que tu fais. `RemoteSigned` est généralement plus prudent que `Unrestricted`.

---

## 45. Lancer du JavaScript avec Node.js

Si Node.js est installé :

```bash
node script.js
```

Avec ce fichier :

```javascript
console.log("Bonjour !");
```

Lance :

```bash
node script.js
```

Résultat :

```text
Bonjour !
```

Vérifier la version de Node.js :

```bash
node --version
```

Vérifier la version de npm :

```bash
npm --version
```

---

## 46. Utiliser npm

Initialiser un projet :

```bash
npm init -y
```

Installer une dépendance :

```bash
npm install axios
```

Installer une dépendance de développement :

```bash
npm install --save-dev vite
```

Désinstaller une dépendance :

```bash
npm uninstall axios
```

Installer les dépendances d'un projet existant :

```bash
npm install
```

Lancer un script :

```bash
npm run dev
```

Afficher les scripts disponibles :

```bash
npm run
```

---

## 47. Lancer un projet avec npm

Le fichier `package.json` peut contenir :

```json
{
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "start": "node app.js"
  }
}
```

Tu peux alors lancer :

```bash
npm run dev
```

```bash
npm run build
```

```bash
npm start
```

La commande `npm start` est une forme raccourcie de :

```bash
npm run start
```

---

## 48. Arrêter un programme

Quand une application ou un serveur tourne dans le terminal, utilise :

```text
Ctrl + C
```

Par exemple :

```bash
npm run dev
```

Pour l'arrêter :

```text
Ctrl + C
```

Si le processus ne s'arrête pas correctement, tu peux rechercher son nom :

```bash
Get-Process -Name "node"
```

Puis l'arrêter :

```bash
Stop-Process -Name "node"
```

---

## 49. Les bases de Git

Vérifier que Git est installé :

```bash
git --version
```

Initialiser Git dans un projet :

```bash
git init
```

Voir l'état du projet :

```bash
git status
```

Ajouter tous les fichiers :

```bash
git add .
```

Créer un commit :

```bash
git commit -m "Premier commit"
```

Voir l'historique :

```bash
git log --oneline
```

---

## 50. Récupérer et envoyer des modifications avec Git

Cloner un dépôt :

```bash
git clone https://github.com/utilisateur/mon-projet.git
```

Récupérer les dernières modifications :

```bash
git pull
```

Envoyer ses commits :

```bash
git push
```

Workflow classique :

```bash
git status
git add .
git commit -m "Ajout d'une fonctionnalité"
git push
```

---

## 51. Voir et créer des branches Git

Afficher les branches :

```bash
git branch
```

Créer une branche :

```bash
git branch nouvelle-branche
```

Créer une branche et se déplacer dessus :

```bash
git switch -c nouvelle-branche
```

Changer de branche :

```bash
git switch main
```

Exemple :

```bash
git switch -c feature/navbar
```

---

## 52. Utiliser l'historique des commandes

Tu peux utiliser :

```text
↑
```

pour retrouver une commande précédente.

Tu peux utiliser :

```text
↓
```

pour parcourir les commandes suivantes.

La touche :

```text
Tab
```

permet de compléter automatiquement les noms de fichiers et de dossiers.

---

## 53. Commandes Linux / Bash que tu peux rencontrer

Même si tu utilises PowerShell sous Windows, tu verras souvent des commandes Bash dans les tutoriels.

### Bash

```bash
ls
cd mon-projet
mkdir dossier
clear
touch fichier.txt
rm fichier.txt
cp fichier.txt copie.txt
mv ancien.txt nouveau.txt
```

### PowerShell

```bash
Get-ChildItem
Set-Location mon-projet
New-Item -ItemType Directory dossier
Clear-Host
New-Item -ItemType File fichier.txt
Remove-Item fichier.txt
Copy-Item fichier.txt copie.txt
Rename-Item ancien.txt nouveau.txt
```

PowerShell accepte certains alias comme :

```bash
ls
```

ou :

```bash
cd
```

Mais les commandes complètes sont souvent plus explicites :

```bash
Get-ChildItem
Set-Location
```

---

## 54. Tableau PowerShell ↔ Bash

| Action                     | PowerShell                     | Bash      |
| -------------------------- | ------------------------------ | --------- |
| Afficher le dossier actuel | `Get-Location` / `pwd`         | `pwd`     |
| Voir les fichiers          | `Get-ChildItem` / `ls`         | `ls`      |
| Changer de dossier         | `Set-Location` / `cd`          | `cd`      |
| Remonter d'un dossier      | `Set-Location ..` / `cd ..`    | `cd ..`   |
| Créer un dossier           | `New-Item -ItemType Directory` | `mkdir`   |
| Nettoyer le terminal       | `Clear-Host` / `cls`           | `clear`   |
| Créer un fichier           | `New-Item -ItemType File`      | `touch`   |
| Lire un fichier            | `Get-Content`                  | `cat`     |
| Copier                     | `Copy-Item`                    | `cp`      |
| Déplacer                   | `Move-Item`                    | `mv`      |
| Renommer                   | `Rename-Item`                  | `mv`      |
| Supprimer                  | `Remove-Item`                  | `rm`      |
| Rechercher du texte        | `Select-String`                | `grep`    |
| Vérifier un chemin         | `Test-Path`                    | `test -e` |

---

## 55. Exemple complet : explorer un projet avec PowerShell

Se placer dans le projet :

```bash
Set-Location "C:\Users\Lucas\Documents\mon-projet"
```

Vérifier le dossier actuel :

```bash
Get-Location
```

Afficher les fichiers et dossiers :

```bash
Get-ChildItem
```

Afficher uniquement les fichiers :

```bash
Get-ChildItem -File
```

Afficher uniquement les dossiers :

```bash
Get-ChildItem -Directory
```

Rechercher tous les fichiers JavaScript :

```bash
Get-ChildItem -File -Recurse -Filter "*.js"
```

Rechercher le mot `TODO` dans le projet :

```bash
Get-ChildItem -File -Recurse |
    Select-String -Pattern "TODO"
```

Afficher les dix fichiers les plus volumineux :

```bash
Get-ChildItem -File -Recurse |
    Sort-Object Length -Descending |
    Select-Object -First 10 Name, Length, FullName
```

---

## 56. Exemple complet : créer un projet JavaScript

Créer un dossier :

```bash
New-Item -ItemType Directory -Name "mon-projet"
```

Entrer dans le dossier :

```bash
Set-Location mon-projet
```

Créer un fichier JavaScript :

```bash
New-Item -ItemType File -Name "app.js"
```

Ajouter du contenu :

```bash
Set-Content app.js 'console.log("Hello World !");'
```

Afficher le contenu :

```bash
Get-Content app.js
```

Lancer le programme :

```bash
node app.js
```

Résultat :

```text
Hello World !
```

Ouvrir le projet dans VS Code :

```bash
code .
```

---

## 57. Exemple complet : projet Node.js avec Git

Créer le projet :

```bash
New-Item -ItemType Directory -Name "mon-app"
Set-Location mon-app
code .
```

Initialiser npm :

```bash
npm init -y
```

Créer un fichier :

```bash
New-Item -ItemType File -Name "app.js"
```

Ajouter du JavaScript :

```bash
Set-Content app.js 'console.log("Mon application fonctionne !");'
```

Lancer le programme :

```bash
node app.js
```

Initialiser Git :

```bash
git init
```

Voir l'état du projet :

```bash
git status
```

Ajouter les fichiers :

```bash
git add .
```

Créer le premier commit :

```bash
git commit -m "Initialisation du projet"
```

---

## 58. Les commandes à connaître absolument

## Navigation

```bash
Get-Location
Get-ChildItem
Set-Location dossier
Set-Location ..
Clear-Host
```

Alias courants :

```bash
pwd
ls
cd dossier
cd ..
cls
```

## Recherche et inspection

```bash
Get-ChildItem -File
Get-ChildItem -Directory
Get-ChildItem -Recurse
Get-ChildItem -Filter "*.js"
Get-ChildItem -Force
Get-Item fichier.txt
Test-Path fichier.txt
Select-String -Pattern "mot"
```

## Création et modification

```bash
New-Item -ItemType Directory dossier
New-Item -ItemType File fichier.txt
Set-Content fichier.txt "Contenu"
Add-Content fichier.txt "Nouvelle ligne"
Copy-Item source destination
Move-Item source destination
Rename-Item ancien nouveau
Remove-Item fichier.txt
```

## VS Code

```bash
code .
code fichier.txt
```

## Python

```bash
python --version
python main.py
python -m pip install nom-du-package
```

## Environnement virtuel Python

```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
deactivate
```

## JavaScript / Node.js

```bash
node --version
node app.js
```

## npm

```bash
npm --version
npm init -y
npm install
npm install nom-du-package
npm run dev
npm start
```

## Git

```bash
git --version
git init
git status
git add .
git commit -m "message"
git log --oneline
git pull
git push
git clone URL
```

## Arrêter un programme

```text
Ctrl + C
```

---

## 59. La règle la plus importante

Avant de lancer une commande, demande-toi toujours :

> **Dans quel dossier suis-je ?**

Vérifie avec :

```bash
Get-Location
```

ou :

```bash
pwd
```

Puis regarde le contenu :

```bash
Get-ChildItem
```

ou :

```bash
ls
```

Par exemple, avant de lancer :

```bash
npm run dev
```

tu dois généralement te trouver dans le dossier contenant :

```text
package.json
```

Vérifie avec :

```bash
Get-ChildItem -Name
```

---

## 60. Mini antisèche 🧠

```bash
# Afficher le dossier actuel
Get-Location

# Alias court
pwd

# Voir les fichiers et dossiers
Get-ChildItem

# Alias courts
ls
dir

# Voir uniquement les fichiers
Get-ChildItem -File

# Voir uniquement les dossiers
Get-ChildItem -Directory

# Rechercher récursivement
Get-ChildItem -File -Recurse

# Rechercher les fichiers JavaScript
Get-ChildItem -File -Recurse -Filter "*.js"

# Rechercher du texte
Get-ChildItem -File -Recurse | Select-String -Pattern "TODO"

# Entrer dans un dossier
Set-Location mon-dossier

# Alias court
cd mon-dossier

# Revenir au dossier parent
Set-Location ..

# Créer un dossier
New-Item -ItemType Directory mon-projet

# Créer un fichier
New-Item -ItemType File fichier.txt

# Lire un fichier
Get-Content fichier.txt

# Ouvrir le dossier actuel dans VS Code
code .

# Lancer Python
python main.py

# Lancer JavaScript
node app.js

# Initialiser un projet Node
npm init -y

# Installer les dépendances Node
npm install

# Lancer un serveur de développement
npm run dev

# Voir l'état de Git
git status

# Ajouter toutes les modifications
git add .

# Créer un commit
git commit -m "Mon message"

# Récupérer les dernières modifications
git pull

# Envoyer les commits
git push
```

---

## 61. Commandes à retenir en priorité

Si tu débutes, commence par maîtriser :

```bash
Get-Location
Get-ChildItem
Set-Location
Set-Location ..
New-Item
Get-Content
code .
Clear-Host
```

Leurs alias les plus courants sont :

```bash
pwd
ls
cd
cd ..
mkdir
cat
code .
cls
```

Pour rechercher des fichiers :

```bash
Get-ChildItem -File -Recurse -Filter "*.js"
```

Pour rechercher du contenu :

```bash
Get-ChildItem -File -Recurse |
    Select-String -Pattern "mot"
```

Pour vérifier un chemin :

```bash
Test-Path .\fichier.txt
```

Pour Python :

```bash
python main.py
```

Pour JavaScript :

```bash
node app.js
npm install
npm run dev
```

Pour Git :

```bash
git status
git add .
git commit -m "message"
git pull
git push
```

---

## 🎯 Résumé

Le terminal fonctionne toujours dans un **dossier courant**.

Les commandes PowerShell les plus importantes pour naviguer et explorer sont :

```bash
Get-Location
Get-ChildItem
Set-Location
```

Leurs alias courants sont :

```bash
pwd
ls
cd
```

`Get-ChildItem` est particulièrement utile pour :

- afficher les fichiers et dossiers ;
- rechercher des fichiers ;
- parcourir les sous-dossiers ;
- filtrer par extension ;
- afficher les fichiers cachés ;
- trier les résultats ;
- rechercher du contenu avec `Select-String`.

Exemples essentiels :

```bash
Get-ChildItem
```

```bash
Get-ChildItem -File -Recurse
```

```bash
Get-ChildItem -Filter "*.js"
```

```bash
Get-ChildItem -Force
```

```bash
Get-ChildItem -File -Recurse |
    Select-String -Pattern "TODO"
```

Pour travailler avec VS Code :

```bash
code .
```

Pour JavaScript :

```bash
node app.js
npm install
npm run dev
```

Pour Python :

```bash
python main.py
```

Et pour Git :

```bash
git status
git add .
git commit -m "message"
git push
```

Avec ces commandes, tu peux déjà réaliser une grande partie de ton travail quotidien directement depuis le terminal intégré de **VS Code sous Windows**.
