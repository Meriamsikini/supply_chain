---
title: "Plateforme Analytique Supply Chain — De l'ingestion des données à la restitution Business Intelligence"
---

# PAGE DE GARDE

**[Nom de l'établissement]**
**Master Big Data & Intelligence Artificielle**
**Module : Business Intelligence**

# RAPPORT DE PROJET

## Plateforme Analytique Supply Chain
### De l'ingestion des données à la restitution Business Intelligence

**Présenté par :** [Nom de l'étudiant·e]
**Encadré par :** [Nom de l'enseignant·e]
**Année universitaire :** 2025 / 2026

---

## Résumé

Ce rapport présente la conception et la mise en œuvre d'une plateforme analytique de bout en bout, depuis l'ingestion de données brutes hétérogènes (commandes et logs de navigation web) jusqu'à leur restitution sous forme de tableaux de bord décisionnels. Le projet s'appuie sur une architecture moderne associant stockage objet (MinIO), entrepôt de données cloud (Google BigQuery), modélisation dimensionnelle outillée par dbt, et restitution via Power BI. Deux tableaux de bord ont été produits — l'un orienté performance commerciale et logistique (*Supply Chain Analytics*), l'autre orienté comportement utilisateur sur le site web (*Website Analytics*) — tous deux construits sur un schéma en étoile testé et validé. Le rapport détaille les choix d'architecture, la démarche de modélisation, les difficultés techniques rencontrées et leur résolution, ainsi que les enseignements métier tirés des données. Il se conclut par les perspectives d'extension du projet vers le Machine Learning, le suivi d'expériences avec MLflow et l'exposition de modèles via une API FastAPI.

**Mots-clés :** Business Intelligence, Data Warehouse, BigQuery, dbt, modélisation dimensionnelle, Power BI, schéma en étoile, supply chain.

---

## Table des matières

1. Introduction générale
2. Cadre théorique et état de l'art
3. Présentation des données
4. Architecture de la solution
5. Conception du Data Warehouse
6. Mise en œuvre du pipeline ETL/ELT
7. Restitution Business Intelligence (Power BI)
8. Résultats et analyse
9. Difficultés rencontrées et démarche de résolution
10. Perspectives
11. Conclusion générale
12. Bibliographie / Webographie
13. Annexes

---

## 1. Introduction générale

### 1.1 Contexte et problématique

Les entreprises de distribution et de e-commerce génèrent quotidiennement de grands volumes de données hétérogènes : transactions de vente, données logistiques, journaux de navigation des clients sur leurs plateformes web. Prises isolément, ces données ne permettent pas une vision consolidée de la performance de l'entreprise. La Business Intelligence (BI) répond à ce besoin en structurant ces données brutes dans un entrepôt de données interrogeable, puis en les restituant sous une forme exploitable par les décideurs : tableaux de bord, indicateurs clés de performance (KPI), analyses de tendance.

Ce projet propose de construire, de bout en bout, une chaîne décisionnelle complète à partir de deux sources de données réelles d'un acteur de la distribution (DataCo) : un jeu de données de commandes et un jeu de données de logs de navigation web. L'enjeu n'est pas seulement technique (assembler des outils) mais méthodologique : garantir la qualité, la cohérence et la traçabilité des données depuis leur ingestion jusqu'à leur exploitation décisionnelle.

### 1.2 Objectifs du projet

- Construire un pipeline d'ingestion et de nettoyage de données brutes (ETL).
- Concevoir un entrepôt de données structuré selon les principes de la modélisation dimensionnelle (schéma en étoile).
- Industrialiser les transformations de données avec un outil d'analytics engineering (dbt), incluant des tests automatisés de qualité de données.
- Restituer les données sous forme de tableaux de bord interactifs répondant à des besoins métier identifiés (performance commerciale, logistique, comportement web).
- Poser les bases d'une extension du projet vers le Machine Learning prédictif.

### 1.3 Périmètre du rapport

Ce rapport couvre l'intégralité de la chaîne BI : de l'ingestion des fichiers sources jusqu'à la production des deux tableaux de bord Power BI. Les étapes ultérieures du projet global (Machine Learning, MLflow, exposition via API) sont évoquées en perspective (section 10) mais ne font pas l'objet d'une mise en œuvre détaillée dans ce document, le périmètre de ce rapport étant centré sur le module Business Intelligence.

---

## 2. Cadre théorique et état de l'art

### 2.1 De la donnée brute à la décision : le rôle de la BI

La Business Intelligence regroupe l'ensemble des méthodes et outils permettant de collecter, structurer, analyser et restituer des données pour appuyer la prise de décision. Elle se distingue des systèmes transactionnels (OLTP) par son orientation analytique (OLAP) : alors qu'un système transactionnel optimise l'écriture rapide de petites transactions unitaires, un système décisionnel optimise la lecture de gros volumes pour des besoins d'agrégation et d'analyse historique.

### 2.2 Data Warehouse et modélisation dimensionnelle

Le concept d'entrepôt de données (*Data Warehouse*) a été popularisé par deux approches concurrentes :

- **L'approche Inmon** (top-down), qui prône la construction d'un entrepôt central normalisé (3NF) avant la création de magasins de données (*data marts*) thématiques.
- **L'approche Kimball** (bottom-up), qui privilégie la construction directe de *data marts* dimensionnels organisés en **schéma en étoile** (*star schema*) : une table de faits centrale (mesures quantitatives) entourée de tables de dimensions (axes d'analyse qualitatifs).

C'est l'approche Kimball qui a été retenue pour ce projet, pour deux raisons : elle correspond davantage à un périmètre de projet académique circonscrit (deux sujets d'analyse identifiés : ventes et trafic web), et elle s'intègre naturellement à l'outil de transformation retenu (dbt), dont l'écosystème (notamment le package `dbt_utils`) est conçu autour de la génération de clés de substitution (*surrogate keys*) pour des tables de dimensions.

### 2.3 ETL vs ELT

L'approche **ETL** (*Extract, Transform, Load*) transforme la donnée avant son chargement dans l'entrepôt, tandis que l'approche **ELT** (*Extract, Load, Transform*) charge la donnée brute puis la transforme directement dans l'entrepôt cible, en s'appuyant sur la puissance de calcul de celui-ci. Ce projet combine les deux logiques :

- Une phase **ETL légère** en Python (nettoyage syntaxique, typage, suppression de colonnes sensibles) avant le dépôt des données dans la zone de stockage intermédiaire.
- Une phase **ELT** structurante via **dbt**, qui exécute l'ensemble des transformations analytiques (jointures, calcul des clés de substitution, agrégations) directement dans BigQuery, sous forme de requêtes SQL versionnées.

### 2.4 Présentation argumentée des outils retenus

| Outil | Rôle dans le pipeline | Justification du choix |
|---|---|---|
| **Python / pandas** | Nettoyage initial des fichiers sources | Écosystème mature pour la manipulation de données tabulaires, contrôle fin sur les règles de nettoyage |
| **MinIO** | Stockage objet intermédiaire (zone "bronze") | Compatible API S3, déployable localement via Docker, sépare la couche de stockage brut de l'entrepôt analytique |
| **Google BigQuery** | Entrepôt de données cloud (zones raw / staging / marts) | Architecture serverless, séparation stockage/calcul, facturation à l'usage, intégration native avec dbt |
| **dbt (data build tool)** | Transformation et modélisation analytique | Versionning SQL, tests de qualité de données intégrés, documentation auto-générée, approche modulaire (staging → marts) |
| **Power BI Desktop** | Restitution décisionnelle | Connecteur natif BigQuery, modélisation de relations en mémoire (VertiPaq), langage DAX pour les indicateurs |
| **Docker** | Conteneurisation de MinIO | Portabilité et reproductibilité de l'environnement de stockage |

Une alternative aurait consisté à utiliser un entrepôt on-premise (PostgreSQL) avec un outil de visualisation open-source (Metabase, Superset). Ce choix a été écarté afin de manipuler des outils représentatifs des standards actuels du marché de la Data Engineering et de la BI cloud (BigQuery, dbt, Power BI), davantage alignés avec les attentes professionnelles du secteur.

---

## 3. Présentation des données

### 3.1 Sources de données

Deux jeux de données bruts constituent le périmètre du projet :

1. **`DataCoSupplyChainDataset.csv`** (~96 Mo) : historique des commandes d'un distributeur (DataCo), couvrant la période de janvier 2015 à janvier 2018. Chaque ligne représente une ligne de commande (*order item*), avec des informations sur le client, le produit, la logistique (statut de livraison, délais) et les montants financiers (ventes, profit, remises).
2. **`tokenized_access_logs.csv`** (~95 Mo) : journal des consultations de pages sur le site web du distributeur (produit consulté, catégorie, page, date/heure, adresse IP anonymisée). Cette source couvre une période plus courte (septembre 2017 à janvier 2018).

### 3.2 Qualité initiale des données

Un examen préalable des données brutes a mis en évidence plusieurs particularités à traiter :

- Présence de colonnes à caractère personnel (adresse e-mail, mot de passe en clair, image produit) à exclure pour des raisons de conformité et de pertinence analytique.
- Valeurs manquantes dans les colonnes numériques et catégorielles.
- Noms de colonnes hétérogènes (espaces, parenthèses, casse mixte), incompatibles avec les conventions de nommage de BigQuery/dbt.
- Libellés de pays et de régions rédigés en espagnol (ex. *Alemania*, *Argelia*) plutôt qu'en anglais — particularité notée comme limite pour toute visualisation cartographique future.
- Couverture temporelle disjointe entre les deux sources (commandes : 2015-2018 ; logs web : 2017-2018), à prendre en compte dans l'interprétation croisée des deux tableaux de bord.

### 3.3 Besoins métier identifiés

À partir de ces données, deux axes d'analyse métier ont été retenus :

- **Performance commerciale et logistique** : suivi du chiffre d'affaires, de la profitabilité, du volume de commandes, et de la performance de livraison.
- **Comportement des visiteurs du site web** : volume de consultation, taux de conversion (consultation → ajout au panier), produits et catégories les plus populaires, rythme de fréquentation.

---

## 4. Architecture de la solution

### 4.1 Vue d'ensemble

L'architecture retenue suit un flux linéaire en quatre couches :

```
Fichiers CSV bruts
        │  (Python / pandas : nettoyage, typage, export Parquet)
        ▼
   Zone "bronze" (MinIO, stockage objet S3-compatible, conteneur Docker)
        │  (chargement vers BigQuery)
        ▼
 BigQuery — dataset "raw" (supplychain_raw : raw_orders, raw_logs)
        │  (dbt : staging)
        ▼
 BigQuery — dataset "staging" (supplychain_staging : stg_orders, stg_logs)
        │  (dbt : marts — dimensions et faits)
        ▼
 BigQuery — dataset "marts" (supplychain_marts : schéma en étoile)
        │  (connecteur BigQuery natif)
        ▼
      Power BI Desktop — restitution décisionnelle
```

### 4.2 Justification du découpage en zones

Le découpage en trois zones BigQuery distinctes (*raw*, *staging*, *marts*) reprend un standard répandu en analytics engineering :

- **raw** : copie fidèle de la donnée source, sans transformation, pour garantir la traçabilité et permettre un retraitement complet en cas d'erreur en aval.
- **staging** : vues légères qui sélectionnent et renomment les colonnes utiles, sans logique métier complexe — une étape de stabilisation de l'interface entre la donnée brute et les modèles analytiques.
- **marts** : tables matérialisées contenant le schéma en étoile final, optimisées pour la consommation par les outils de restitution.

### 4.3 Organisation du projet

Le projet est structuré comme suit :

```
Supplychain-platform/
├── config/              # Configuration (accès MinIO)
├── scripts/             # ETL Python, chargement MinIO → BigQuery
├── data/raw/            # Données sources (non versionnées)
├── data/cleaned/        # Données nettoyées (Parquet)
├── docker/              # docker-compose.yml (service MinIO)
├── credentials/         # Clé de service GCP (non versionnée)
└── supplychain_dbt/     # Projet dbt (staging, marts, tests, documentation)
```

---

## 5. Conception du Data Warehouse

### 5.1 Choix du modèle : schéma en étoile

Le Data Warehouse est structuré en **deux schémas en étoile** partageant des dimensions communes (dimensions dites *conformées*) :

- Un schéma centré sur **`fact_sales`** (analyse commerciale).
- Un schéma centré sur **`fact_web_traffic`** (analyse du trafic web).

Les dimensions **`dim_product`** et **`dim_date`** sont partagées entre les deux tables de faits, ce qui permet une analyse croisée potentielle (par exemple, comparer la popularité d'un produit en navigation et ses ventes réelles).

### 5.2 Table de faits `fact_sales`

| Caractéristique | Détail |
|---|---|
| Grain | Une ligne par article commandé (*order item*) |
| Clés étrangères | `customer_key`, `product_key`, `date_key`, `region_key`, `shipping_key` |
| Mesures | `sales`, `benefit_per_order`, `order_item_quantity`, `order_item_discount`, `order_profit_per_order`, `days_for_shipping_real`, `days_for_shipment_scheduled`, `late_delivery_risk` |

### 5.3 Table de faits `fact_web_traffic`

| Caractéristique | Détail |
|---|---|
| Grain | Une ligne par consultation de page |
| Clés étrangères | `date_key`, `product_key`, `department_key`, `page_key` |
| Mesures | `page_views` (toujours 1), `add_to_cart` (indicateur binaire) |
| Clé de fait | `traffic_id`, générée par `ROW_NUMBER()` faute de clé naturelle dans la source |

### 5.4 Dimensions

| Dimension | Clé de substitution | Attributs principaux |
|---|---|---|
| `dim_customer` | `customer_key` (hash de `customer_id`) | Segment client, localisation |
| `dim_product` | `product_key` (hash de `product_card_id`) | Nom, catégorie, département, prix |
| `dim_date` | `date_key` (hash de la date) | Année, trimestre, mois, semaine, jour |
| `dim_region` | `region_key` (hash composite) | Marché, région, pays, état |
| `dim_shipping` | `shipping_key` (hash composite) | Mode de livraison, statut de livraison |
| `dim_department` | `department_key` (hash composite) | Département et catégorie du site web |
| `dim_page` | `page_key` (hash de l'URL) | URL, action de page (consultation / ajout panier) |

Les clés de substitution sont générées par la macro `dbt_utils.generate_surrogate_key`, qui produit un hash MD5 des attributs naturels — une pratique standard permettant de découpler les clés techniques des identifiants métier, tout en gérant nativement les valeurs nulles.

### 5.5 Qualité et tests de données

Chaque dimension et chaque table de faits est couverte par des tests dbt automatisés :

- **`unique`** et **`not_null`** sur les clés de substitution et les clés métier des dimensions.
- **`relationships`** sur l'ensemble des clés étrangères des tables de faits, garantissant l'intégrité référentielle vis-à-vis des dimensions.

L'ensemble des tests (28 au total) est exécuté à chaque construction du modèle (`dbt build`) et a été validé avec succès, garantissant la cohérence du schéma avant toute exploitation décisionnelle.

---

## 6. Mise en œuvre du pipeline ETL/ELT

### 6.1 Étape Python : extraction et nettoyage

Le script `scripts/etl.py` réalise les opérations suivantes sur les deux fichiers sources :

- Normalisation des noms de colonnes (minuscules, suppression des caractères spéciaux) pour assurer la compatibilité avec BigQuery et dbt.
- Suppression des doublons et des espaces parasites dans les champs textuels.
- Conversion des colonnes de date.
- Suppression des colonnes à caractère personnel ou non pertinentes (`customer_email`, `customer_password`, `product_image`).
- Imputation des valeurs manquantes (médiane pour les colonnes numériques, valeur `"Unknown"` pour les colonnes catégorielles).
- Export au format **Parquet**, plus compact et plus performant que le CSV pour les traitements analytiques en aval.

### 6.2 Étape MinIO : zone de stockage intermédiaire

Les fichiers Parquet nettoyés sont déposés dans un bucket MinIO (`scripts/minio_loader.py`), déployé localement via Docker. Cette étape matérialise une séparation claire entre la donnée nettoyée mais non encore intégrée à l'entrepôt, et la donnée chargée dans BigQuery.

### 6.3 Étape BigQuery : chargement

Le script `scripts/load_to_bigquery.py` télécharge les fichiers Parquet depuis MinIO et les charge dans les tables `raw_orders` et `raw_logs` du dataset `supplychain_raw`, en mode `WRITE_TRUNCATE` (réécriture complète à chaque exécution).

### 6.4 Étape dbt : transformation analytique

Le projet dbt `supplychain_dbt` organise la transformation en deux couches :

- **Staging** (`models/staging/`) : vues `stg_orders` et `stg_logs`, qui sélectionnent les colonnes utiles depuis les tables sources déclarées (`sources.yml`).
- **Marts** (`models/marts/`) : tables matérialisées des dimensions et des faits, construites par des requêtes SQL templatées avec le langage Jinja propre à dbt (références `{{ ref(...) }}` et `{{ source(...) }}`, garantissant la traçabilité du graphe de dépendances).

L'exécution de `dbt build` reconstruit l'ensemble du graphe de transformation et exécute automatiquement les tests de qualité associés.

---

## 7. Restitution Business Intelligence (Power BI)

### 7.1 Connexion à la source de données

Power BI Desktop se connecte directement à BigQuery via son connecteur natif (authentification interactive Google OAuth), en mode **Import**, ce qui charge les données en mémoire (moteur VertiPaq) pour garantir des temps de réponse compatibles avec une utilisation interactive.

### 7.2 Modélisation dans Power BI

Les neuf tables du dataset `supplychain_marts` sont importées dans un modèle unique, sur lequel les relations sont définies conformément au schéma en étoile conçu en amont (relations *plusieurs-vers-un*, à sens de filtrage unique, dimension → fait). La table `dim_date` est désignée comme table de dates officielle du modèle, activant les fonctionnalités d'intelligence temporelle natives.

### 7.3 Dashboard 1 — Supply Chain Analytics

Construit sur `fact_sales` et ses dimensions associées, ce tableau de bord présente :

- **Indicateurs clés** : chiffre d'affaires (36,78 M$), profit (3,97 M$), nombre de commandes (66 K), panier moyen (559,45 $), taux de retard de livraison (54,8 %), taux de livraison dans les délais (45,2 %).
- **Tendance mensuelle du chiffre d'affaires** (courbe temporelle, janvier 2015 – janvier 2018).
- **Chiffre d'affaires par pays** (graphique en barres, top 15).
- **Chiffre d'affaires par catégorie de produit** (treemap, top 15).
- **Répartition du chiffre d'affaires par segment client** (graphique en anneau).
- **Top 10 des produits** générant le plus de chiffre d'affaires (graphique en barres).

### 7.4 Dashboard 2 — Website Analytics

Construit sur `fact_web_traffic` et ses dimensions associées, ce tableau de bord présente :

- **Indicateurs clés** : nombre total de pages vues (467 K), nombre d'ajouts au panier (133 K), taux de conversion (28,4 %).
- **Carte de chaleur des visites par heure et par jour de la semaine** (matrice avec mise en forme conditionnelle), mettant en évidence un pic de fréquentation le jeudi soir.
- **Évolution mensuelle des visites** (courbe temporelle, septembre 2017 – janvier 2018).
- **Entonnoir de conversion** (consultation produit → ajout au panier), avec un taux de conversion par étape de 39,7 %.
- **Popularité des catégories** (graphique en anneau).
- **Top des produits consultés** et **fréquentation par département** (graphiques en barres).

### 7.5 Habillage visuel

Un thème graphique personnalisé (fichier JSON de thème Power BI) a été conçu pour homogénéiser la palette de couleurs, la typographie et la mise en forme des cartes d'indicateurs sur les deux pages du rapport, en cohérence avec les codes visuels usuels des tableaux de bord décisionnels modernes.

---

## 8. Résultats et analyse

### 8.1 Enseignements métier — performance commerciale

- Le segment **Consumer** (particuliers) génère la majorité du chiffre d'affaires (51,9 %), loin devant **Corporate** (30,4 %) et **Home Office** (17,7 %) — une information utile pour orienter les priorités commerciales.
- Les États-Unis, la France et le Mexique constituent les trois premiers marchés en valeur, dans un classement dominé par un petit nombre de pays à fort volume.
- Le **taux de retard de livraison (54,8 %)** constitue un signal d'alerte opérationnel majeur : plus d'une commande sur deux est livrée en retard par rapport à la date programmée, ce qui appelle une investigation complémentaire sur les causes logistiques.

### 8.2 Enseignements métier — comportement web

- La fréquentation du site présente un **pic très marqué le jeudi soir entre 19h et 22h** (jusqu'à environ 10 275 vues sur la seule heure 21h, contre une moyenne de l'ordre de 3 300 vues pour les autres jours à la même heure) — un signal fort qui mériterait d'être confronté à un calendrier d'opérations marketing ou promotionnelles pour en identifier la cause.
- Le taux de conversion consultation → ajout au panier se situe entre **28,4 %** (rapporté à l'ensemble des événements de navigation) et **39,7 %** (rapporté aux seules consultations de page produit selon la logique d'entonnoir), deux lectures complémentaires d'un même phénomène.
- La fenêtre temporelle des données de navigation (5 mois) est nettement plus courte que celle des données de commandes (37 mois), ce qui limite toute mise en relation directe et continue entre navigation et achat sur l'ensemble de la période.

### 8.3 Limites identifiées

- **Qualité de jointure produit/logs** : une part significative des événements de navigation ne trouve pas de correspondance exacte avec le référentiel produit (`dim_product`), probablement en raison d'écarts de formatage entre le nom de produit journalisé côté web et le nom de produit du catalogue commercial. Cette zone d'ombre a dû être neutralisée par filtrage dans les visuels concernés, et constitue un point de vigilance pour toute exploitation future de ces données (en particulier pour le Machine Learning, où une jointure incomplète peut introduire un biais).
- **Hétérogénéité linguistique** : les libellés de pays figurant dans la donnée source sont rédigés en espagnol, ce qui a conduit à écarter la visualisation cartographique géographique au profit d'un graphique en barres, plus robuste à cette particularité.
- **Couverture temporelle disjointe** entre les deux sources de données (cf. 8.2).

---

## 9. Difficultés rencontrées et démarche de résolution

La construction des tableaux de bord a mis en évidence plusieurs difficultés techniques, dont la résolution méthodique illustre une démarche de validation continue des résultats produits.

| Difficulté rencontrée | Cause identifiée | Résolution |
|---|---|---|
| Table source brute (`raw_orders`) chargée par erreur dans le modèle Power BI | Sélection involontaire d'une table hors périmètre du schéma en étoile lors de la connexion | Suppression de la table via l'éditeur Power Query ; le retrait a éliminé les relations ambiguës associées |
| Tri chronologique incorrect d'une courbe temporelle | Combinaison de deux champs catégoriels distincts (année, mois) sans hiérarchie native | Remplacement par la hiérarchie de dates automatique de Power BI sur le champ `full_date`, garantissant un ordre chronologique fiable |
| Filtrage croisé inattendu entre visuels d'une même page | Sélection active d'un point de données propageant un filtre implicite aux autres visuels | Compréhension du mécanisme de filtrage croisé natif de Power BI ; désélection pour rétablir la vue globale |
| Pourcentages d'un graphique en anneau ne totalisant pas 100 % | Filtre de page hérité d'un visuel précédent, appliqué involontairement à l'ensemble de la page | Audit systématique des filtres actifs (niveau visuel et niveau page) et suppression du filtre parasite |
| Valeur "(Vide)" dominante dans le classement des produits les plus consultés | Jointure incomplète entre les logs web et le référentiel produit | Filtrage explicite des valeurs vides dans le visuel concerné, et documentation de la limite de données sous-jacente |
| Mise en forme conditionnelle d'une carte de chaleur inversée | Échelle de couleur configurée du minimum vers le maximum dans le mauvais sens | Inversion des couleurs extrêmes de l'échelle de dégradé |
| Erreurs de validation lors de l'import d'un thème graphique personnalisé | Non-respect du schéma attendu par Power BI pour les propriétés de couleur (objet `Fill` requis plutôt qu'une simple chaîne de caractères) | Correction du fichier JSON de thème en encapsulant chaque couleur dans la structure `{"solid": {"color": "#hex"}}` |

Cette succession de difficultés, bien que mineures individuellement, souligne l'importance d'une démarche de **vérification systématique des résultats produits** (cohérence des totaux entre visuels, audit des filtres actifs, contrôle de la logique de jointure) plutôt que d'une confiance a priori dans le rendu visuel d'un outil de BI.

---

## 10. Perspectives

Le périmètre de ce rapport s'arrête à la restitution décisionnelle. Le projet, dans sa version étendue, prévoit trois étapes ultérieures s'appuyant directement sur l'entrepôt de données construit :

### 10.1 Machine Learning

L'entrepôt de données (et non plus les fichiers CSV bruts) deviendrait la source d'alimentation de modèles prédictifs, via des requêtes directes ou des jointures enrichies sur les tables de faits et de dimensions, par exemple :

```sql
SELECT
    f.*,
    p.category_name,
    c.customer_segment,
    r.market,
    d.month,
    d.year
FROM fact_sales f
JOIN dim_product p USING(product_key)
JOIN dim_customer c USING(customer_key)
JOIN dim_region r USING(region_key)
JOIN dim_date d USING(date_key)
```

Quatre cas d'usage prédictifs sont envisagés : la prévision de la demande (séries temporelles), la prédiction de retard de livraison (classification binaire, alimentée notamment par les enseignements de la section 8.1), la prédiction du profit par commande (régression), et la segmentation de la clientèle (clustering non supervisé).

### 10.2 Suivi des expériences avec MLflow

MLflow permettrait de tracer systématiquement les expérimentations de modélisation (hyperparamètres, métriques de performance), de comparer les modèles entre eux, et de versionner le modèle retenu en vue de sa mise en production.

### 10.3 Exposition via une API FastAPI

Les modèles retenus seraient exposés sous forme de points d'accès REST (`/predict-demand`, `/predict-delay`, `/predict-profit`), permettant leur intégration dans des systèmes applicatifs tiers au-delà du seul périmètre décisionnel.

---

## 11. Conclusion générale

Ce projet a permis de mettre en œuvre une chaîne Business Intelligence complète et représentative des pratiques actuelles de l'analytics engineering : ingestion et nettoyage de données hétérogènes, stockage intermédiaire, entreposage cloud structuré en zones, modélisation dimensionnelle outillée et testée, et restitution décisionnelle interactive. Au-delà de l'aspect technique, la démarche a permis d'extraire des enseignements métier concrets — concentration du chiffre d'affaires sur un segment client, taux de retard de livraison préoccupant, pic de fréquentation web à approfondir — tout en mettant en lumière des limites de qualité de données qui devront être traitées avec attention dans la suite du projet, en particulier au moment d'alimenter des modèles de Machine Learning. La rigueur apportée à la vérification systématique des résultats (cohérence des totaux, audit des filtres, contrôle des jointures) constitue, à ce titre, un enseignement méthodologique aussi important que la maîtrise des outils eux-mêmes.

---

## 12. Bibliographie / Webographie

- Kimball, R., Ross, M. — *The Data Warehouse Toolkit: The Definitive Guide to Dimensional Modeling*. Wiley.
- Inmon, W.H. — *Building the Data Warehouse*. Wiley.
- Documentation officielle dbt — docs.getdbt.com
- Documentation officielle Google BigQuery — cloud.google.com (section BigQuery)
- Documentation officielle Power BI — learn.microsoft.com (section Power BI)
- Dataset source : *DataCo Smart Supply Chain for Big Data Analysis* (Kaggle)

*[Section à compléter avec les références spécifiques au cours et toute lecture complémentaire mobilisée.]*

---

## 13. Annexes

### Annexe A — Extrait du script de nettoyage Python (`scripts/etl.py`)

```python
def clean_column_names(df):
    new_columns = []
    for col in df.columns:
        col = col.strip().lower()
        col = re.sub(r"[()]", "", col)
        col = re.sub(r"[^a-zA-Z0-9]", "_", col)
        col = re.sub(r"_+", "_", col)
        col = col.strip("_")
        new_columns.append(col)
    df.columns = new_columns
    return df
```

### Annexe B — Extrait de modèle dbt (`dim_customer.sql`)

```sql
{{ config(materialized='table') }}

SELECT DISTINCT
     {{ dbt_utils.generate_surrogate_key(['customer_id']) }} AS customer_key,
    customer_id,
    customer_fname,
    customer_lname,
    customer_segment,
    customer_city,
    customer_state,
    customer_country,
    customer_zipcode
FROM {{ ref('stg_orders') }}
```

### Annexe C — Mesures DAX principales (Power BI)

```dax
Revenue = SUM(fact_sales[sales])
Profit = SUM(fact_sales[benefit_per_order])
Orders = DISTINCTCOUNT(fact_sales[order_id])
Average Order Value = DIVIDE([Revenue], [Orders])
Late Delivery Rate =
    DIVIDE(
        CALCULATE(COUNTROWS(fact_sales), fact_sales[late_delivery_risk] = 1),
        COUNTROWS(fact_sales)
    )
Shipping Performance = 1 - [Late Delivery Rate]

Total Page Views = SUM(fact_web_traffic[page_views])
Add to Cart Events = SUM(fact_web_traffic[add_to_cart])
Add to Cart Rate = DIVIDE([Add to Cart Events], [Total Page Views])
```

### Annexe D — Captures d'écran des tableaux de bord

*[Insérer ici les captures d'écran des dashboards "Supply Chain Analytics" et "Website Analytics", ainsi que du diagramme du modèle de données Power BI.]*

### Annexe E — Dictionnaire de données (schéma en étoile)

*[Insérer ici le tableau complet des champs de chaque dimension et table de faits, avec leur type et leur description, disponible dans la documentation auto-générée par dbt (`dbt docs generate`).]*
