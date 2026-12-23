# Validation du prototype (2026-12-22)

Environnement : Python 3.12.16, NumPy 2.3.5, Pillow 13.0.0, scikit-learn 1.8.0. CPU uniquement, graine 42. 200 images synthétiques d'entraînement ; 160 images de test : 80 provenant des caméras déclarées dans l'entraînement et 80 d'une caméra simulée distincte, où l'association entre arrière-plan et étiquette est volontairement inversée.

| Classificateur | Taux sur les caméras connues | Taux sur la caméra réservée au test |
|---|---:|---:|
| Régression logistique utilisant l'image entière | 100 % | 0 % |
| Contrôle avec seuillage du premier plan | 100 % | 100 % |

Chevauchements de groupes : 2 ; chevauchements d'événements et de pixels décodés identiques entre partitions : 0. Le classificateur utilisant l'image entière conserve 100 % lorsque le premier plan est masqué sur les caméras connues ; il chute à 82,5 % lorsque l'arrière-plan est masqué. Sur la caméra réservée au test, retirer l'arrière-plan rétablit 50 %, et non 100 %. Le contrôle perd 50 points de pourcentage avec le premier plan masqué et conserve 100 % avec l'arrière-plan masqué. Il s'agit de résultats synthétiques mesurés, non de résultats sur la faune. La corrélation exagérée teste la méthode ; le contrôle n'est pas un modèle généraliste.

À cette époque, neuf vérifications unittest ont réussi : géométrie, superficie de contrôle et reproductibilité, chevauchements entre partitions, métadonnées d'entraînement et contrôles appariés manquants, validation du manifeste et du prédicteur, macro-F1 et benchmark contrôlé.

Conditions de publication définies à l'époque : validation indépendante sur des images réelles avec partitions connues, droits relatifs aux données et modèles, amélioration des estimations d'incertitude, licence publique, vérification du nom, examen du code et de la sécurité, étude de cas reproductible sur des données réelles.
