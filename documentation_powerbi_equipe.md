# Documentation d'équipe — Étape Power BI

*Document interne pour le groupe — explique ce qui a été fait, comment ça marche, et les pièges à éviter si vous reprenez ou modifiez les dashboards.*

---

## 1. Où on en est dans le projet

Rappel du pipeline complet (les étapes précédentes sont déjà faites) :

```
CSV bruts → nettoyage Python (pandas) → MinIO → BigQuery (raw)
   → dbt (staging → marts, schéma en étoile) → Power BI (ce document)
```

Le Data Warehouse final est dans BigQuery, projet **`supplychainproject-500320`**, dataset **`supplychain_marts`**. Power BI s'y connecte directement (connecteur natif BigQuery, connexion Google avec un compte ayant accès au projet — pas besoin du fichier de clé de service, qui sert seulement aux scripts Python/dbt).

On a construit **un seul fichier Power BI** (`.pbix`) avec **2 pages de rapport** :
- `Supply Chain Analytics`
- `Website Analytics`

Les deux pages partagent le même modèle de données (mêmes tables chargées une seule fois), avec des dimensions communes (`dim_product`, `dim_date`) utilisées par les deux.

---

## 2. Le modèle de données (rappel rapide)

9 tables importées depuis `supplychain_marts`, organisées en schéma en étoile :

- **`fact_sales`** (commandes) ← relié à `dim_customer`, `dim_product`, `dim_date`, `dim_region`, `dim_shipping`
- **`fact_web_traffic`** (logs de navigation) ← relié à `dim_product`, `dim_date`, `dim_department`, `dim_page`

`dim_product` et `dim_date` sont **partagées** entre les deux tables de faits — c'est normal et volontaire, ça permet en théorie de croiser les deux dashboards plus tard.

⚠️ **Ne chargez pas `raw_orders` ou d'autres tables du dataset `supplychain_raw`** dans le modèle — uniquement les 9 tables de `supplychain_marts`. On l'a fait par erreur au début, ça crée des relations ambiguës dans tout le modèle (voir section 5).

---

## 3. Dashboard 1 — Supply Chain Analytics

Basé sur `fact_sales`. Répond à la question : *comment se porte l'activité commerciale et logistique ?*

### KPIs (cartes en haut de page)

| KPI | Formule DAX | Valeur actuelle | Ce que ça mesure |
|---|---|---|---|
| **Revenue** | `SUM(fact_sales[sales])` | 36,78 M$ | Chiffre d'affaires total |
| **Profit** | `SUM(fact_sales[benefit_per_order])` | 3,97 M$ | Bénéfice total |
| **Orders** | `DISTINCTCOUNT(fact_sales[order_id])` | 66 K | Nombre de commandes distinctes (≠ nombre de lignes, une commande a plusieurs articles) |
| **Average Order Value** | `DIVIDE([Revenue], [Orders])` | 559,45 $ | Panier moyen |
| **Late Delivery Rate** | `DIVIDE(CALCULATE(COUNTROWS(fact_sales), fact_sales[late_delivery_risk]=1), COUNTROWS(fact_sales))` | 54,8 % | Part des lignes de commande livrées en retard |
| **Shipping Performance** | `1 - [Late Delivery Rate]` | 45,2 % | Part livrée à temps (mesure miroir de la précédente) |

### Visuels

- **Monthly Sales Trend** (courbe) — Revenue par mois, janvier 2015 à janvier 2018. Chute nette sur le dernier mois : le mois est partiel dans les données source, ce n'est pas une vraie baisse d'activité.
- **Revenue by Country** (barres, Top 15) — basé sur `dim_region[order_country]`. ⚠️ Les noms de pays sont en **espagnol** dans les données source (*Alemania, Argelia*...) — décision prise de ne pas les traduire pour l'instant, c'est pour ça qu'on n'a pas utilisé de visuel carte géographique (le géocodage Bing aurait probablement mal résolu ces libellés).
- **Revenue by Category** (treemap, Top 15) — basé sur `dim_product[category_name]`.
- **Revenue by Customer Segment** (anneau) — Consumer 51,9 % / Corporate 30,4 % / Home Office 17,7 %.
- **Top 10 Products** (barres) — les 10 produits générant le plus de chiffre d'affaires.

---

## 4. Dashboard 2 — Website Analytics

Basé sur `fact_web_traffic`. Répond à la question : *comment se comportent les visiteurs sur le site ?*

⚠️ **Période couverte différente** : les logs web couvrent seulement **septembre 2017 à janvier 2018** (5 mois), contre 2015-2018 pour les commandes. Ne pas chercher à comparer directement les deux dashboards mois par mois sur toute la période — les fenêtres temporelles ne se recoupent pas.

### KPIs

| KPI | Formule DAX | Valeur actuelle | Ce que ça mesure |
|---|---|---|---|
| **Total Page Views** | `SUM(fact_web_traffic[page_views])` | 467 K | Nombre total de pages vues (1 ligne = 1 vue) |
| **Add to Cart Events** | `SUM(fact_web_traffic[add_to_cart])` | 133 K | Nombre d'ajouts au panier |
| **Add to Cart Rate** | `DIVIDE([Add to Cart Events], [Total Page Views])` | 28,4 % | Ajouts au panier ÷ **toutes** les vues (vue produit + ajout panier confondus) |

ℹ️ Le funnel (voir plus bas) affiche un taux différent (**39,7 %**) car il divise par les seules vues de type "View Product" — deux définitions valides du taux de conversion, pas une erreur.

### Visuels

- **Visits by Hour** (carte de chaleur / matrice) — heures (lignes) × jours de la semaine (colonnes), valeurs = Total Page Views, dégradé blanc → rouge. **Pic net le jeudi entre 19h et 22h** (jusqu'à ~10 275 vues à 21h, contre ~3 300 les autres jours à la même heure) — à creuser si quelqu'un a une explication métier (promo, newsletter envoyée ce jour-là...).
- **Visits by Month** (courbe) — sept. 2017 à janv. 2018 uniquement (cf. avertissement plus haut).
- **Product Popularity** (entonnoir) — `View Product` (334K) → `Add To Cart` (133K), conversion 39,7 %.
- **Category Popularity** (anneau) — répartition par `dim_department[category]` (une trentaine de petites catégories : shop by sport, women's apparel, electronics...).
- **Top Viewed Products** (barres, Top 10) — ⚠️ on a dû **filtrer une valeur "(Vide)"** qui dominait le classement : une partie des logs ne trouve pas de correspondance exacte dans le catalogue produit (`dim_product`). C'est une vraie limite de qualité de données, pas juste un filtre cosmétique — à garder en tête si quelqu'un branche du Machine Learning sur ces données plus tard.
- **Visits by Department** (barres) — basé sur `dim_department[department]` (6 grands rayons : outdoors, apparel, footwear, fan shop, fitness, golf). Ne pas confondre avec `category` (utilisé dans Category Popularity) — ce sont deux champs différents de la même dimension.

---

## 5. Pièges rencontrés — pour ne pas les refaire

| Piège | Symptôme | Solution |
|---|---|---|
| Table `raw_orders` chargée par erreur | Lignes en pointillé dans le diagramme de relations | Supprimer la table via Power Query (Transformer les données → clic droit → Supprimer) |
| Courbe temporelle dans le désordre | Mois mélangés sur l'axe (août, mars, décembre...) | Utiliser le champ `full_date` avec la hiérarchie de dates automatique (pas deux champs séparés Année/Mois) |
| Cartes KPI qui changent de valeur sans raison | On a cliqué sur un point d'un graphique, qui filtre toute la page | Cliquer sur une zone vide du canevas pour désélectionner |
| Pourcentages d'un visuel qui ne totalisent pas 100 % | Filtre hérité d'un autre visuel resté actif au niveau de la page | Vérifier le volet Filtres (section "Filtres sur cette page") |
| Erreur de validation à l'import d'un thème JSON personnalisé | Message "must be object... matching schema" | Les couleurs dans `visualStyles` doivent être au format `{"solid": {"color": "#hex"}}`, pas une simple chaîne de texte |

---

## 6. Fichiers utiles dans le projet

- `powerbi_theme.json` — thème clair (palette bleu/teal/orange).
- `powerbi_theme_dark.json` — thème sombre (fond quasi-noir, cartes "flottantes").
  → À importer via **Affichage → Thèmes → Parcourir pour les thèmes**.

---

## 7. Et après ?

Cette étape Power BI alimente la suite du projet : le Data Warehouse (`supplychain_marts`) devient la source des modèles de Machine Learning (prévision de la demande, prédiction de retard de livraison, prédiction de profit, segmentation client), suivis avec MLflow et exposés via une API FastAPI. Si vous reprenez le projet à ce stade, gardez en tête les limites de données identifiées en section 3 et 4 (jointure produit/logs incomplète, pays en espagnol) — elles peuvent introduire des biais dans les futurs modèles.
