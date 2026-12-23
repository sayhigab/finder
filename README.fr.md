<div align="center">
  <img src="docs/assets/finder.svg" alt="Finder : une loupe sur une image de piège photographique" width="240" />
  <h1>Finder</h1>
  <p><a href="README.md">English</a> · <a href="README.pt-BR.md">Português (BR)</a> · <a href="README.es.md">Español</a> · <strong>Français</strong> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.tr.md">Türkçe</a> · <a href="README.ru.md">Русский</a> · <a href="README.uk.md">Українська</a></p>
  <p><strong>Découvrez sur quoi repose réellement un modèle de vision.</strong></p>
  <p>Audits locaux et reproductibles de l'apprentissage par raccourcis et des fuites de données dans les classificateurs d'images.</p>
  <a href="LICENSE">Licence MIT</a> · <a href="docs/METHODOLOGY.md">Méthodologie</a> · <a href="experiments/REAL_PILOT.md">Étude pilote sur des images réelles</a> · <a href="CONTRIBUTING.md">Contribuer</a>
</div>

> **Prototype de recherche.** Finder mesure la sensibilité à des modifications contrôlées des images et vérifie les partitions déclarées du jeu de données. Il ne certifie pas un classificateur, ne démontre pas de lien de causalité et n'établit pas qu'un modèle préentraîné n'a jamais vu une image de test.

*Les documents techniques accessibles par les liens et le graphique restent en anglais.*

## Pourquoi Finder ?

Un classificateur peut reconnaître l'emplacement d'une caméra plutôt que l'animal présent dans l'image. Les bons résultats obtenus sur des sites connus peuvent disparaître lorsque le modèle découvre un nouveau site. Finder réunit, dans un seul flux de travail, les vérifications des partitions, les interventions appariées sur les images, les métriques par groupe et un rapport hors ligne.

![Taux de bonnes classifications observés lors du benchmark synthétique contrôlé et de l'étude pilote sur des images réelles](docs/assets/benchmark.svg)

L'expérience synthétique inverse volontairement la corrélation de l'arrière-plan pour les caméras réservées au test. Le modèle utilisant l'image entière passe de 100 % à 0 % ; un modèle de référence contrôlé n'utilisant que le premier plan reste à 100 %. La petite étude pilote de Caltech confirme que l'audit fonctionne sur des photographies d'animaux sauvages, mais son premier classificateur n'atteint que 50 % sur de nouvelles caméras. Aucun de ces résultats ne démontre l'efficacité d'un modèle en conditions réelles. Deux autres modèles de référence exploratoires, fondés sur des caractéristiques extraites des images, ont également présenté des écarts de performance sur la même petite partition réutilisée : consultez les notes de l'étude pilote pour obtenir tous les résultats.

## Démarrage rapide

Python 3.10 ou une version ultérieure est nécessaire. Aucun GPU ni clé d'API ne sont requis.

```bash
git clone https://github.com/sayhigab/finder.git
cd finder
python -m venv .venv
# Activate: source .venv/bin/activate (Linux/macOS)
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e ".[demo]"
finder-audit demo --output runs/demo
```

Ouvrez `runs/demo/report.html` dans un navigateur. Le JSON associé contient les prédictions appariées. La démonstration entraîne des classificateurs au lieu de reproduire des scores prédéfinis.

## Auditez votre propre modèle

Créez un fichier CSV en UTF-8 contenant des chemins relatifs au manifeste.

```csv
image,label,split,group,sequence,x0,y0,x1,y1
images/frame.png,deer,test,camera-42,event-1,20,15,100,80
```

Chaque ligne représente une seule image étiquetée et une boîte englobante (coordonnées en pixels, borne supérieure exclue). Les groupes représentent les emplacements des caméras ; les séquences correspondent à des événements de capture indépendants. Utilisez un adaptateur Python local, importable et **de confiance**, dont la fonction renvoie l'étiquette prédite et un score de confiance.

```python
def predict(image):
    # Run your own model on a PIL RGB image; return its predicted label and score.
    ...
```

```bash
finder-audit audit --manifest data/manifest.csv --predictor my_adapter:predict --output runs/my-audit
```

Finder signale les chevauchements de groupes et de séquences, les doublons dont les pixels décodés sont identiques, les métriques par groupe et par classe, le taux de bonnes classifications avec une pondération égale pour chaque caméra et les résumés du bootstrap par caméra soumis à des seuils minimaux d'effectif, les changements appariés d'étiquettes, le taux de bonnes classifications avec le premier plan ou l'arrière-plan masqué et, lorsque cela est possible, les contrôles sur des zones de l'arrière-plan de superficie équivalente. Il ne copie pas les images d'origine ni les chemins locaux des fichiers dans les rapports. Les noms de groupes et les étiquettes de classes peuvent néanmoins être sensibles.

Facultatif : ajoutez `--near-duplicates` à la commande d'audit pour signaler les similitudes perceptuelles entre partitions (hachage par différence sur 64 bits). Les paires candidates nécessitent une vérification, notamment pour les arrière-plans de caméras fixes ; une recherche tronquée est explicitement signalée comme incomplète. Consultez la [méthodologie](docs/METHODOLOGY.md).

## Résultats et état du projet

- [Benchmark synthétique contrôlé](docs/SYNTHETIC_BENCHMARK.md) : 200 images d'entraînement, 160 images de test.
- [Étude pilote sur des images réelles](experiments/REAL_PILOT.md) : 120 photographies, six caméras, deux espèces, une image sélectionnée par événement.
- [Méthodologie et limites](docs/METHODOLOGY.md) : conception expérimentale, interprétation et critères de preuve.
- [Feuille de route](ROADMAP.md) : modèle de référence plus robuste sur des données réelles, estimation de l'incertitude tenant compte des groupes et intégrations.

## Développement

```bash
python -m unittest discover -s tests -v
```

Le code est distribué sous [licence MIT](LICENSE) ; cela ne modifie pas les licences des données externes ni celles des poids des modèles. Ce dépôt ne contient aucune image d'animaux sauvages ni aucun poids de modèle provenant de sources externes.

Fondements scientifiques : [Recognition in Terra Incognita](https://arxiv.org/abs/1807.04975) · [WILDS](https://wilds.stanford.edu/datasets/) · [Caltech Camera Traps](https://lila.science/datasets/caltech-camera-traps) · [Camtrap DP](https://camtrap-dp.tdwg.org/).
