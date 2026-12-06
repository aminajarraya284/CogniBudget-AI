# CogniBudget AI

Conseiller de migration pour l’ingénieur qui exploite une application LLM. Choisissez une configuration et les capacités indispensables à votre service. CogniBudget compare les candidates à date et longueur de sortie identiques et calcule les variations d’énergie, de carbone et d’eau pour votre volume de requêtes. Le moteur tourne localement, sans clé API.

## Essayer en deux minutes

Prérequis : Python 3.12 et Git. Les commandes suivantes s’exécutent depuis le répertoire du projet.

```powershell
git clone https://github.com/aminajarraya284/CogniBudget-AI.git
cd CogniBudget-AI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Sous Linux ou macOS, activez l’environnement avec `source .venv/bin/activate`. Ouvrez l’adresse locale affichée. En l’absence de CSV officiel, une bannière signale un **exemple entièrement fictif**. Sélectionnez la référence Atelier A et le profil Programmation. Atelier C illustre un refus, Atelier B une recommandation et Atelier D une mesure manquante. Examinez les variations par requête, changez le volume puis exportez la comparaison. Ces exemples servent à essayer le logiciel.

## Utiliser le catalogue officiel

Placez votre copie autorisée du fichier original à `data/raw/master_environmental_dataset.csv`, puis rechargez la page. L’application sélectionne automatiquement ce catalogue. Le CSV reste en lecture seule. Les scores manquants restent inconnus. La clé de comparaison inclut la date, la longueur générée, le modèle, l’identifiant API, l’hébergeur et le matériel. [Dossier des organisateurs MindShift](https://drive.google.com/drive/folders/1yGnxNMN06pxZGgIQu22h3X6-oS3PShjI)

1. Choisissez votre référence, le profil et ses capacités obligatoires. Ajustez les seuils, la tolérance, le contexte et les contraintes opérationnelles.
2. Examinez le verdict global puis celui d’une candidate. **REJECT** indique une violation connue. **EVALUATE** indique qu’il manque une mesure obligatoire. **RECOMMEND** exige une énergie plus faible et le respect de chaque critère demandé. **KEEP** conserve la référence en l’absence d’alternative démontrée.
3. Comparez les trois impacts estimés et le temps de réponse. Le gain potentiel suppose la migration. Le gain accessible compte zéro si le verdict conserve la référence. Une hausse d’impact apparaît comme un gain négatif. Les profils sont éditables et toute migration réelle demande un essai sur les tâches du client.

La référence et la candidate conservent leur identité exacte lorsque vous modifiez le profil ou les contraintes. Le verdict et le classement sont recalculés. Si une configuration disparaît de la comparaison, un avertissement la nomme et vous demande une nouvelle sélection.

## Tests et reproduction

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Les tests publics contrôlent le moteur, l’audit et l’interface avec des entrées fictives. Avec le CSV officiel, exécutez également :

```powershell
python experiments/reproduce_audit.py data/raw/master_environmental_dataset.csv --out outputs/audit
python experiments/hidden_regression.py
python experiments/selective.py
python experiments/profiles.py
python experiments/profile_local.py
```

L’audit calcule couverture, dominance à population constante, charge commune, stabilité et masquage d’une capacité. Le premier script ML reproduit la partition historique exploratoire et écrit `experiments/hidden_regression_results.json`. L’évaluation sélective compare ordre fixe, ordre aléatoire reproductible, priorité factuelle, fréquence historique, régression logistique et Extra Trees. Chaque paire de test exclut ses deux groupes de familles et d’identifiants de l’apprentissage, effectué sur un instantané antérieur. Les sorties par longueur et par date restent séparées dans `outputs/phase2/`. L’expérience des profils compare aussi les contraintes premier token et temps total. Le profileur affiche les temps et la mémoire dans le terminal.

## Données externes et vidéo

L’application utilise exclusivement le catalogue local ou son exemple fictif. L’inspection de recherche optionnelle interroge cinq sources publiques et écrit ses résultats en local. R2-Bench sert également à un essai de validation indépendante par tâche. Aucun corpus externe n’entre dans les recommandations.

```powershell
python experiments/external.py
```

Sources inspectées : [LLMRouterBench](https://huggingface.co/datasets/NPULH/LLMRouterBench), [R2-Bench](https://huggingface.co/datasets/JiaqiXue/R2-Bench), [RouterBench](https://huggingface.co/datasets/withmartian/routerbench), [RouterArena](https://huggingface.co/datasets/RouteWorks/RouterArena), [OptimalThinkingBench](https://huggingface.co/datasets/facebook/optimal_thinking_bench).

Pour enregistrer la démonstration fictive, utilisez un clone sans CSV officiel et Chrome installé. Dans un premier terminal :

```powershell
python -m pip install -r requirements-demo.txt
python -m playwright install ffmpeg
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8502 --browser.gatherUsageStats false
```

Dans un second terminal, activez le même environnement puis exécutez `python experiments/demo_phase2.py`. Le MP4, les captures et les exports sont écrits dans `demo/`. Pour un enregistrement privé sur un autre catalogue, passez `--scenarios chemin.json` avec une liste de triplets modèle de référence, modèle candidat et verdict attendu. Le script exige un modèle unique pour chaque sélection.

## Licence et données

La licence MIT couvre le code du projet, y compris le code d’audit repris. Le dépôt public contient le code et ses instructions. Les données officielles, jeux externes, fichiers dérivés, résultats et médias produits à partir de ces données restent hors dépôt. Les propriétaires des sources conservent leurs droits.
