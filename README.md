# Projet Python — Sujet 5 : Qualité de l'air

Groupe : Fadiga Ibrahim Saury, Loïc, Mamane Sani Abdourahamane, Nathan,
Toure Abdoulaye, Zogo Yann Chris Evan — Programmation Python avancée,
M. Taalbi.

## Ce que fait le programme

Le programme lit `donnees.csv` (crèches, écoles, collèges, lycées,
centres de loisirs), le nettoie, récupère pour chaque établissement les
mesures horaires de PM10, PM2,5 et NO₂ auprès de l'API publique
[Open-Meteo Air Quality](https://open-meteo.com/en/docs/air-quality-api),
puis calcule les dépassements de seuil et le nombre d'élèves concernés.

Il produit quatre sorties :

| Sortie | Contenu |
|---|---|
| `rapport.csv` | une ligne par relevé valide : colonnes d'origine + moyennes, maximums et heures de dépassement |
| `rapport.json` | résultats agrégés, avec le détail des rejets par motif |
| console | lignes lues, retenues, rejetées par motif, taux de rejet, analyses et classement |
| `bilan.png` | quatre graphiques qui répondent aux questions du sujet |

## Installation

Il faut **Python 3.12 ou plus récent** : c'est la version avec laquelle
nous avons testé le projet, et les versions de pandas et NumPy notées dans
`requirements.txt` ne s'installent pas sur un Python trop ancien.

```bash
git clone <adresse du dépôt>
cd <dossier du dépôt>
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
```

## Lancement

```bash
python main.py
```

Chaque module peut aussi être testé seul, par exemple
`python -m traitement.lecture`.

Une connexion Internet est nécessaire pour l'API. Sans réseau, ou si l'API
refuse de répondre (elle limite le nombre d'appels par jour et par adresse
IP), le programme ne plante pas : il affiche le nombre de points sans
réponse et produit quand même `rapport.csv` et `rapport.json`, avec les
colonnes de l'API vides. Il suffit de le relancer plus tard.

## Organisation du code

```
main.py                  point d'entrée : enchaîne les étapes et affiche
donnees.csv              le fichier fourni, renommé comme dans les consignes,
                         jamais modifié à la main
traitement/
    lecture.py           lire le CSV, explorer, nettoyer, compter les rejets
    enrichissement.py    appels à l'API, un seul par point distinct
    analyse.py           calculs pandas et NumPy : moyennes, dépassements,
                         classement, niveau de l'air, résultats par ville
    export.py            écriture de rapport.csv, rapport.json et bilan.png
```

C'est l'organisation demandée dans les consignes : `main.py` enchaîne les
étapes et affiche, chaque module de `traitement/` renvoie ses résultats sans
rien afficher.

## Nos choix de nettoyage

Les tests sont faits **dans cet ordre**, et une ligne n'est comptée que sous
un seul motif :

1. `ligne_vide` : toutes les cases sont vides ;
2. `champ_vide` : au moins une case vide. Testé **avant** toute conversion,
   sinon une case vide serait comptée comme illisible ;
3. `coordonnees_illisibles` : latitude ou longitude qui n'est pas un nombre ;
4. `coordonnees_hors_france` : hors de la France métropolitaine
   (latitude 41 à 52, longitude −5 à 10) ;
5. `effectif_illisible` : effectif qui n'est pas un nombre (`zero`) ;
6. `effectif_invalide` : effectif négatif, nul ou non entier ;
7. `doublon` : même **établissement**, même **ville**, même **date de
   relevé**. Ces trois colonnes identifient un relevé : le même
   établissement peut apparaître à plusieurs dates (ce n'est pas un
   doublon), et deux établissements peuvent porter le même nom dans deux
   villes différentes (Lycee Petit à Reims et à Quimper). Le texte est
   normalisé (espaces, casse) **avant** la recherche des doublons.

## Ce que nous avons trouvé

Chiffres d'une de nos exécutions. L'API renvoie les prévisions des 5 jours
à venir : les chiffres de pollution changent d'un lancement à l'autre, ceux
du nettoyage restent toujours les mêmes.

**Nettoyage** : 301 lignes lues, 275 retenues, 26 rejetées (8,6 %) :
3 lignes vides, 5 champs vides, 2 coordonnées illisibles, 3 coordonnées
hors de France, 1 effectif illisible, 2 effectifs invalides, 10 doublons.

**API** : 48 points distincts, donc 48 appels au lieu de 275.

**Résultats** :

- Les **centres de loisirs** sont le type le plus exposé
  (14,01 µg/m³ en moyenne sur les trois polluants), les **crèches** le
  moins exposé (11,47 µg/m³).
- La PM2,5 a dépassé 15 µg/m³ pendant **1 540 heures** au total
  (48 points × 120 heures), avec un maximum de **51,2 µg/m³**.
- **24 750 élèves** fréquentent un établissement qui a connu au moins une
  heure de dépassement (37 établissements sur 48). Ce total est calculé
  après dédoublonnage : sans lui, les mêmes élèves seraient comptés à
  chaque relevé.
- Les établissements de **Strasbourg et Colmar** occupent les quatre
  premières places du classement : la pollution dépend surtout de la
  zone géographique, pas du type d'établissement.

- **Niveaux de l'air** (`analyse.py`) : aucun établissement n'est « Bon »
  (PM2,5 moyenne sous 5 µg/m³, la valeur annuelle recommandée par l'OMS).
  Lors d'un autre de nos lancements, 30 établissements sur 48 étaient
  « Mauvais » (au moins 15 µg/m³), soit 21 725 élèves.
- **Villes et heures** (`analyse.py`) : Strasbourg, Colmar et Chambéry
  restent en tête, avec 100 % de leurs élèves exposés au moins une heure.
  La PM2,5 moyenne est la plus haute le soir (21 h, heure de Paris, lors
  de ce même lancement).

Deux établissements très proches (par exemple les deux centres de loisirs
de Strasbourg) ont exactement les mêmes valeurs : l'API travaille sur une
grille de quelques kilomètres, et ils tombent dans la même case.

![Bilan](bilan.png)

## Outils

Python 3, csv, json, requests, NumPy, pandas, matplotlib. Nous avons utilisé
un assistant IA pour nous aider à écrire et à relire le code, comme le
permet le module. Chaque membre a intégré, testé et peut expliquer sa
partie.
