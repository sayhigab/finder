<div align="center">
  <img src="docs/assets/finder.svg" alt="Finder : une loupe sur une image de piège photographique" width="240" />
  <h1>Finder</h1>
  <p><a href="README.md">English</a> · <a href="README.pt-BR.md">Português (BR)</a> · <a href="README.es.md">Español</a> · <strong>Français</strong> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.tr.md">Türkçe</a> · <a href="README.ru.md">Русский</a> · <a href="README.uk.md">Українська</a></p>
  <p><strong>Votre modèle de vision apprend-il les bons indices ?</strong></p>
  <p>Finder audite les classificateurs d'images et leurs données grâce à des vérifications locales et reproductibles des raccourcis et des fuites de données.</p>
  <a href="LICENSE">Licence MIT</a> · <a href="docs/METHODOLOGY.md">Méthodologie</a> · <a href="experiments/REAL_PILOT.md">Étude pilote sur des images réelles</a> · <a href="CONTRIBUTING.md">Contribuer</a>
</div>

> **Prototype de recherche.** Finder mesure la sensibilité à des modifications contrôlées des images et vérifie les partitions déclarées du jeu de données. Il ne certifie pas un classificateur, ne démontre pas de lien de causalité et n'établit pas qu'un modèle préentraîné n'a jamais vu une image de test.

*La méthodologie détaillée et le rapport sur les images réelles accessibles par les liens sont en anglais ; ce README, son graphique et le benchmark synthétique sont traduits.*

## Pourquoi Finder ?

Un modèle entraîné à identifier des animaux peut reconnaître le décor plutôt que l'animal. Ses performances peuvent chuter si la caméra change de site. Finder vérifie le chevauchement des partitions, masque des régions d'une même image et compare les prédictions et les résultats par caméra. Le rapport se consulte hors ligne. Finder est un outil d'audit, pas un modèle d'identification d'espèces.

![Taux de bonnes classifications observés lors du benchmark synthétique contrôlé et de l'étude pilote sur des images réelles](docs/assets/benchmark.fr.svg)

L'expérience synthétique inverse volontairement la corrélation de l'arrière-plan pour les caméras réservées au test. Le modèle utilisant l'image entière passe de 100 % à 0 % ; un modèle de référence contrôlé n'utilisant que le premier plan reste à 100 %. La petite étude pilote de Caltech confirme que l'audit fonctionne sur des photographies d'animaux sauvages, mais son premier classificateur n'atteint que 50 % sur de nouvelles caméras. Aucun de ces résultats ne démontre l'efficacité d'un modèle en conditions réelles. Deux autres modèles de référence exploratoires, fondés sur des caractéristiques extraites des images, ont également présenté des écarts de performance sur la même petite partition réutilisée : consultez les notes de l'étude pilote pour obtenir tous les résultats.

**Nouvelle étude sur 400 images :** l’[évaluation selon un protocole prédéfini](experiments/LOCKED_RESULTS.md) a mesuré 78 % sur les caméras connues et 56 % sur les nouvelles caméras avec MobileNetV3 gelé, en dessous de l’objectif prédéfini de 65 % sur les caméras réservées. Le modèle à pixels bruts a atteint 72 % et 56,5 %. Ce résultat négatif est intégralement documenté ; il ne démontre ni un raccourci causal ni une efficacité réelle.

**Étude indépendante SWG (288 images, 18 groupes de sites) :** les [résultats du protocole prédéfini](experiments/SWG_RESULTS.md) atteignent 82,6 % d’exactitude sur les sites réservés avec ResNet50 gelé et 84,7 % avec MobileNetV3. La réponse au masquage de l’objet diffère selon le modèle ; ces résultats sont descriptifs, non causaux.

## Testez Finder par vous-même

Pour le premier test, vous n'avez besoin ni de photographies d'animaux sauvages, ni d'un modèle entraîné, ni d'une clé d'API. La démonstration génère 360 images synthétiques, entraîne deux petits classificateurs sur 200 d'entre elles et les évalue sur les 160 restantes. Elle nécessite Python 3.10+, Git et une connexion Internet pour installer les dépendances. Aucun GPU n'est requis.

[Installation sans Git ni clonage du dépôt](docs/INSTALL.md) (guide en anglais).

1. Ouvrez un terminal (PowerShell sous Windows ; Terminal sous Linux/macOS). Copiez le bloc correspondant à votre système d'exploitation, une ligne à la fois. Les commandes téléchargent Finder, créent un environnement Python isolé, installent les dépendances et exécutent le benchmark. Si git ou python ne sont pas reconnus, installez Git et Python depuis leurs sites officiels, puis rouvrez le terminal. Si le dossier finder existe déjà, ignorez la ligne git clone et placez-vous dans ce dossier.

### 2. Windows (PowerShell)

```powershell
git clone https://github.com/sayhigab/finder.git
cd finder
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[demo]"
.\.venv\Scripts\python.exe -m finder_audit demo --output runs/demo
```

### 2. Linux/macOS

```bash
git clone https://github.com/sayhigab/finder.git
cd finder
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[demo]"
.venv/bin/python -m finder_audit demo --output runs/demo
```

### 3. Ouvrez votre rapport

Lorsque le terminal affiche un chemin après Report:, ouvrez le fichier runs/demo/report.html dans votre navigateur. Depuis le dossier finder, utilisez la commande ci-dessous sous Windows ou ouvrez le fichier depuis votre gestionnaire de fichiers sous Linux/macOS. Le fichier audit.json contient les prédictions appariées dans un format lisible par machine. Pour répéter la démonstration, choisissez un nouveau dossier de sortie, tel que runs/demo-2.

```powershell
Start-Process .\runs\demo\report.html
```

### 4. Comprenez ce que vous voyez

Le modèle utilisant l'image entière obtient 100 % sur les caméras connues, mais 0 % sur les nouvelles caméras dans ce benchmark synthétique délibérément biaisé. Le modèle de contrôle limité au premier plan conserve 100 % dans les deux cas. Examinez les lignes des entrées originales et masquées, le nombre d'échantillons, la baisse du taux de bonnes classifications et les changements d'étiquettes. La démonstration vérifie un raccourci artificiel connu ; elle ne représente pas les performances en conditions réelles. L'étude pilote sur des photographies réelles est documentée séparément.

### 5. Essayez l'audit avec un exemple fonctionnel

Une fois la démonstration terminée, l'adaptateur d'exemple inclus peut auditer le manifeste généré à l'aide d'une règle simple portant sur la forme des figures. Il s'agit uniquement d'une démonstration, et non d'un modèle entraîné ou calibré. Exécutez le bloc correspondant à votre système d'exploitation, puis ouvrez runs/demo-custom/report.html. Utilisez un nouveau dossier de sortie pour chaque nouvelle exécution.

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\python.exe -m finder_audit audit --manifest runs/demo/synthetic/manifest.csv --predictor finder_audit.demo_adapter:predict --output runs/demo-custom --near-duplicates
```

**Linux/macOS**

```bash
.venv/bin/python -m finder_audit audit --manifest runs/demo/synthetic/manifest.csv --predictor finder_audit.demo_adapter:predict --output runs/demo-custom --near-duplicates
```

## Auditez votre propre modèle (avancé)

[Auditer un modèle ONNX / torch.export ou TorchScript local](docs/LOCAL_MODELS.md) (guide en anglais), sans écrire d’adaptateur Python.

[Comparer les expériences dans MLflow local](docs/MLFLOW.md) (guide en anglais).

[Lire, traduire ou résumer le rapport HTML local](docs/REPORT.md) (guide en anglais).

Créez un fichier CSV en UTF-8 contenant des chemins relatifs au manifeste.

```csv
image,label,split,group,sequence,x0,y0,x1,y1
images/frame.png,deer,test,camera-42,event-1,20,15,100,80
```

Chaque ligne représente une seule image étiquetée et une boîte englobante (coordonnées en pixels, borne supérieure exclue). Les groupes représentent les emplacements des caméras ; les séquences désignent des événements de capture déclarés, sans établir leur indépendance statistique. Utilisez un adaptateur Python local, importable et **de confiance**, dont la fonction renvoie l'étiquette prédite et un score de confiance.

L'exemple ci-dessous définit le contrat de l'adaptateur ; il ne s'agit pas d'un modèle autonome. Remplacez le code d'exemple par l'inférence de votre propre modèle entraîné ; l'adaptateur doit être importable et de confiance.

```python
def predict(image):
    # Run your own model on a PIL RGB image; return its predicted label and score.
    ...
```

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\python.exe -m finder_audit audit --manifest data/manifest.csv --predictor my_adapter:predict --output runs/my-audit
```

**Linux/macOS**

```bash
.venv/bin/python -m finder_audit audit --manifest data/manifest.csv --predictor my_adapter:predict --output runs/my-audit
```

Finder signale les chevauchements de groupes et de séquences, les doublons dont les pixels décodés sont identiques, les métriques par groupe et par classe, le taux de bonnes classifications avec une pondération égale pour chaque caméra et les résumés du bootstrap par caméra soumis à des seuils minimaux d'effectif, les changements appariés d'étiquettes, le taux de bonnes classifications avec le premier plan ou l'arrière-plan masqué et, lorsque cela est possible, les contrôles sur des zones de l'arrière-plan de superficie équivalente. Il ne copie pas les images d'origine ni les chemins locaux des fichiers dans les rapports. Les noms de groupes et les étiquettes de classes peuvent néanmoins être sensibles.

Facultatif : ajoutez `--near-duplicates` à la commande d'audit pour signaler les similitudes perceptuelles entre partitions (hachage par différence sur 64 bits). Les paires candidates nécessitent une vérification, notamment pour les arrière-plans de caméras fixes ; une recherche tronquée est explicitement signalée comme incomplète. Consultez la [méthodologie](docs/METHODOLOGY.md).

**Audit du jeu de données seul :** utilisez `finder-audit scan` pour vérifier les chevauchements et produire une file de vérification sans modèle. Le pHash secondaire facultatif classe les candidats sans en retirer. `finder-audit review` valide les décisions humaines, `finder-audit iwildcam` vérifie les métadonnées WILDS et chaque exécution consigne la provenance locale dans `run.json`. Consultez les [commandes, sources et limites](docs/UPSTREAM_DESIGN.md) et la [comparaison mesurée des hachages](experiments/HASH_CHALLENGE.md). Pour les paquets Camtrap DP 1.0.2 locaux, consultez la [vérification des métadonnées et importation locale contrôlée](docs/CAMTRAP_DP.md). En microscopie, la [vérification des métadonnées de puits](docs/MICROSCOPY_WELLS.md) examine la répartition déclarée des puits, plaques et lots sans ouvrir les images. L’[inventaire des sites et canaux](docs/MICROSCOPY_SITES.md) vérifie la couverture des fichiers par acquisition, puits et champ de vision. La [vérification des TIFF locaux](docs/MICROSCOPY_TIFFS.md) contrôle les canaux en niveaux de gris sélectionnés sans réduire leur profondeur de bits. Le [contrat d’entrée explicite](docs/MICROSCOPY_TENSORS.md) prépare les canaux ordonnés en float32 sans conversion RGB ni mise à l’échelle ajustée aux données. La [vérification ONNX locale de confiance](docs/MICROSCOPY_ONNX.md) contrôle la compatibilité des entrées et sorties du classificateur sans prétendre mesurer son exactitude. L’[audit apparié de remplacement des canaux](docs/MICROSCOPY_ABLATION.md) mesure les variations de probabilité de la cible fixe avec une référence explicite et un contrôle sans modification. Le [pilote entraîné avec des plaques réservées au test](experiments/CPJUMP1_CELLLINE_RESULTS.md) audite un modèle simple à deux canaux sur des images réelles et signale un facteur de confusion lié à l’ordre d’acquisition (résultats en anglais). Le [contrôle de l’ordre d’acquisition](docs/MICROSCOPY_ACQUISITION.md) signale la séparation des classes selon l’ordre déclaré, même entre plaques distinctes. Pour les étiquettes de séquence, les [métriques par événement](docs/SEQUENCE_PREDICTIONS.md) évaluent les événements complets sans supposer des étiquettes vérifiées pour chaque image. Utilisez `finder-audit sequence-scores` pour évaluer les probabilités de toutes les images avec des étiquettes par événement et des métriques par groupe connu/nouveau. L’[audit de proximité temporelle](docs/EVENT_TEMPORAL.md) compte les paires d’événements entre partitions selon les intervalles et horloges explicitement déclarés. Les [composantes temporelles](docs/TEMPORAL_COMPONENTS.md) regroupent les voisins transitifs à un intervalle explicite sans réaffecter les enregistrements. Le [support des candidats par événement](docs/CANDIDATE_SUPPORT.md) compte les paires uniques d'événements d'une analyse vérifiée sans considérer chaque paire d'images similaires comme indépendante. La [chronologie de test fixe](docs/EVENT_CHRONOLOGY.md) compare le support hypothétique d'entraînement avant une fenêtre de test future inchangée, avec des intervalles de temps explicites. La [comparaison appariée des prédictions](docs/PAIRED_EVENT_PREDICTIONS.md) compare deux ensembles complets sur les mêmes événements de test déclarés, sans écarter les enregistrements non appariés. L’option `--class-support` ajoute l’exactitude équilibrée et signale la concentration des prédictions sur une seule classe. Pour des probabilités complètes par image de séquence, utilisez `finder-audit paired-sequence-scores` avec un ordre de classes commun. Ajoutez `--class-support` pour obtenir le rappel anonymisé par classe et l’exactitude équilibrée dans chaque périmètre de test fixe. Dans les deux commandes de probabilités par séquence, ajoutez `--calibration` pour examiner le score de Brier, la perte logarithmique et la fiabilité de la confiance par événement ; les petits échantillons limitent l’interprétation.

[Audit contrôlé de position](docs/POSITION_AUDIT.md) : comparez le contenu visuel intact déplacé dans un cadre fixe avec remplissage, à partir des probabilités d’événements complets et d’un contrôle central répété. La sensibilité à la position ne prouve pas l’apprentissage de raccourcis.

[Défi indépendant Copydays](experiments/COPYDAYS_RESULTS.md) : les hachages fixes ont manqué la plupart des copies fortement modifiées (8/229 même avec leur union). Un scan complet ne prouve pas l’absence de fuite.

[Révision visuelle hors ligne](docs/VISUAL_REVIEW.md) (guide en anglais) : comparez les miniatures et téléchargez le CSV complet. Le fichier HTML privé contient les images.

La [recherche géométrique expérimentale](docs/GEOMETRY.md) recherche des régions locales correspondantes sans préfiltrage par hachage.

## Résultats et état du projet

- [Benchmark synthétique contrôlé](docs/SYNTHETIC_BENCHMARK.fr.md) : 200 images d'entraînement, 160 images de test.
- [Étude pilote sur des images réelles](experiments/REAL_PILOT.md) : 120 photographies, six caméras, deux espèces, une image sélectionnée par événement.
- [Méthodologie et limites](docs/METHODOLOGY.md) : conception expérimentale, interprétation et critères de preuve.
- [Feuille de route](ROADMAP.md) : modèle de référence plus robuste sur des données réelles, estimation de l'incertitude tenant compte des groupes et intégrations.

## Développement

```bash
python -m unittest discover -s tests -v
```

Le code est distribué sous [licence MIT](LICENSE) ; cela ne modifie pas les licences des données externes ni celles des poids des modèles. Ce dépôt ne contient aucune image d'animaux sauvages ni aucun poids de modèle provenant de sources externes.

Fondements scientifiques : [Recognition in Terra Incognita](https://arxiv.org/abs/1807.04975) · [WILDS](https://wilds.stanford.edu/datasets/) · [Caltech Camera Traps](https://lila.science/datasets/caltech-camera-traps) · [Camtrap DP](https://camtrap-dp.tdwg.org/).
