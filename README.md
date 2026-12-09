# KRR — environnement industriel

Frédéric Dardinier et Gaspar Argoud.

Ouvrir `index.html` pour la documentation. Les six modules sont dans `ontology/` et les données d’exemple dans `instances.ttl`.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python validate.py
python -m unittest discover -s tests
```

Les six réponses de compétence et une requête supplémentaire sur les conflits se trouvent dans `results/answers.json`. Le scénario complet et les exemples explicites du vocabulaire sont dans `instances.ttl`. Les tests retirent les illustrations déduites avant de vérifier le raisonnement. Les tables dans `calculus/` donnent les compositions Allen et RCC8, et les modules Turtle encodent les conclusions uniques. Les imports de `ontology.ttl` identifient les six modules ; le programme les charge depuis les fichiers locaux, sans les télécharger.

Pour ouvrir `ontology.ttl` dans Protégé, conserver `catalog-v001.xml` à côté : il associe les imports aux fichiers locaux. Dans GraphDB, importer les six modules et les instances ; les règles SPARQL sont exécutées par le script Python fourni.
