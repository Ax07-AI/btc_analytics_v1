# Méthodologie canonique des figures chartistes

Statut : **contrat analytique P5.v2**  
Portée : BTCUSDC Binance Spot, tous timeframes natifs activés  
Objectif : détecter des structures de prix de façon déterministe, causale, explicable et inspectable visuellement.

## 1. Pourquoi ce document existe

Une figure chartiste n'a pas une définition mathématique universelle. Deux analystes peuvent lire différemment la même zone de prix. La littérature académique elle-même souligne cette subjectivité et montre qu'une automatisation crédible nécessite de formaliser explicitement les extrema et la géométrie utilisés.

Notre moteur ne prétend donc pas découvrir « la vraie figure ». Il implémente une **définition canonique du projet**, versionnée, testable et reproductible.

Conséquences :

- une figure P5.v2 est un objet analytique défini par nos règles ;
- changer une règle implique une nouvelle `registry_version` ;
- les résultats P5.v1 et P5.v2 ne doivent jamais être mélangés silencieusement ;
- les paramètres sont considérés comme expérimentaux jusqu'à validation visuelle et étude post-événement ;
- aucune figure ne constitue une recommandation de trading.

## 2. Références méthodologiques

### 2.1 Lo, Mamaysky & Wang

Lo, Mamaysky et Wang proposent une reconnaissance systématique de figures à partir d'extrema locaux après lissage de la série. Leur formalisation de figures comme Head & Shoulders, Double Top, triangles et rectangles montre qu'il est possible de transformer une lecture graphique subjective en règles algorithmiques explicites.

Ils utilisent notamment des tolérances fixes autour des extrema dans leur étude quotidienne actions. Nous conservons leur idée fondamentale — **définir les figures par leurs extrema** — mais nous n'importons pas directement leurs seuils quotidiens fixes dans BTC multi-timeframe.

Référence :

- Andrew W. Lo, Harry Mamaysky, Jiang Wang, *Foundations of Technical Analysis: Computational Algorithms, Statistical Inference, and Empirical Implementation*, Journal of Finance, 2000.
- https://www.nber.org/papers/w7613

### 2.2 Définitions classiques ChartSchool

Les définitions classiques consultées mettent régulièrement en avant :

- l'existence d'une tendance préalable pour les figures de retournement ;
- plusieurs touches pour définir support et résistance ;
- une cassure à la clôture pour confirmer la figure ;
- la contraction pour les triangles et wedges ;
- le parallélisme pour les canaux ;
- la possibilité d'utiliser le volume comme confirmation supplémentaire.

Références principales :

- Head & Shoulders Top : https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/head-and-shoulders-top
- Head & Shoulders Bottom : https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/head-and-shoulders-bottom
- Double Top : https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/double-top-reversal
- Double Bottom : https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/double-bottom-reversal
- Symmetrical Triangle : https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/symmetrical-triangle
- Rectangle : https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/rectangle
- Price Channel : https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/price-channel
- Rising Wedge : https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/rising-wedge
- Falling Wedge : https://chartschool.stockcharts.com/table-of-contents/chart-analysis/chart-patterns/falling-wedge

## 3. Audit de P5.v1

P5.v1 avait de bonnes propriétés :

- pivots confirmés avec retard `3/3` ;
- transitions d'état horodatées ;
- breakout observé uniquement sur des bougies futures closes ;
- géométrie persistée ;
- provenance native/synthétique conservée.

Mais plusieurs choix produisaient trop de faux positifs et beaucoup de chevauchements visuels.

### 3.1 Seuils fixes non adaptés au multi-timeframe

P5.v1 utilisait notamment des seuils fixes tels que :

```text
DOUBLE_TOLERANCE = 1.8 %
MIN_SWING = 1.8 %
SHOULDER_TOLERANCE = 2.5 %
HEAD_PROMINENCE = 2.0 %
BREAK_BUFFER = 0.1 %
```

Un mouvement de 1 % ne représente pas la même information sur une bougie `1m`, `1h` ou `1d`, ni en période calme ou très volatile.

### 3.2 Tendance préalable absente

Un Head & Shoulders Top pouvait être détecté sans tendance haussière préalable. Un Double Bottom pouvait être détecté dans une zone latérale sans baisse préalable.

Cela ne respecte pas la définition classique d'une figure de retournement.

### 3.3 Trendlines classées uniquement par leur pente

Les triangles, ranges, wedges et channels étaient principalement classés à partir de la pente de trois pivots hauts et trois pivots bas.

Il manquait notamment :

- erreur de régression ;
- largeur minimale ;
- contraction réelle ;
- stabilité de largeur pour un channel ;
- position plausible de l'apex ;
- durée minimale ;
- qualité de répartition des touches.

### 3.4 Breakout trop facile à confirmer

Le buffer fixe de `0.1 %` pouvait être très faible dans une période volatile.

### 3.5 Invalidation trop tardive

Après une cassure, P5.v1 attendait parfois que le prix traverse l'autre extrémité entière de la structure pour parler d'invalidation.

P5.v2 considère au contraire qu'une cassure peut être invalidée lorsque le prix **réintègre significativement la structure**.

### 3.6 Doublons géométriques

Des fenêtres de six pivots successives pouvaient créer plusieurs variantes très proches d'un même triangle/channel. Elles étaient techniquement différentes mais visuellement redondantes.

## 4. Principes P5.v2

P5.v2 applique les principes suivants :

1. **Causalité stricte** — aucune information postérieure au timestamp de disponibilité n'est utilisée pour créer un état passé.
2. **Normalisation par volatilité** — les tolérances sont exprimées principalement en multiples d'ATR.
3. **Contexte préalable** — les figures de retournement exigent une tendance préalable lorsque suffisamment d'historique est disponible.
4. **Qualité géométrique** — une trendline doit réellement ajuster ses pivots.
5. **Confirmation explicite** — `forming` n'est pas `confirmed`.
6. **Invalidation par réintégration** — une cassure qui rentre de nouveau dans la structure est identifiable.
7. **Déduplication causale** — une observation passée n'est jamais supprimée parce qu'une figure plus jolie apparaît plus tard.
8. **Explicabilité** — les métriques ayant conduit à la détection sont conservées dans `metadata`.

## 5. ATR comme unité géométrique

L'ATR sert ici uniquement à exprimer une distance locale dans une unité de volatilité comparable.

Exemple conceptuel :

```text
écart entre deux sommets = 450 USD
ATR local = 900 USD
mismatch = 0.5 ATR
```

La même règle peut donc être appliquée à différents niveaux de prix et différents timeframes.

L'ATR utilisé par P5.v2 est calculé directement depuis OHLC avec une fenêtre de 14 bougies. Cela évite de coupler le moteur de figures au stockage P4 des indicateurs.

## 6. Pivots P5.v2

### 6.1 Candidate locale

Pour un pivot `3/3` :

```text
T-3 T-2 T-1  T  T+1 T+2 T+3
             ▲
       extremum visuel
                         ▲
                  disponible ici
```

Le pivot à `T` n'est donc connu qu'à `T+3`.

### 6.2 Prominence minimale

Un simple extremum local peut être du bruit. P5.v2 calcule une prominence locale dans la même fenêtre bornée utilisée pour la confirmation.

Seuil canonique initial :

```text
prominence >= 0.65 ATR
```

Cette mesure est inspirée du concept général de prominence utilisé en traitement du signal : un pic doit ressortir suffisamment de son environnement local.

Référence conceptuelle : https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.find_peaks.html

### 6.3 Compression locale

Deux pivots du même type extrêmement rapprochés ne doivent pas produire artificiellement deux sommets indépendants. Lorsque deux pivots de même type apparaissent à moins de trois bougies, le plus extrême est conservé.

## 7. Tendance préalable

Pour les figures de retournement :

```text
Double Top / H&S Top       -> tendance préalable haussière
Double Bottom / Inverse HS -> tendance préalable baissière
```

La tendance est estimée sur jusqu'à 30 bougies précédant le premier pivot :

- déplacement du prix normalisé par ATR ;
- pente de régression des clôtures normalisée par ATR.

Seuil initial :

```text
|déplacement| >= 1.5 ATR
```

Si moins de huit bougies de contexte existent, la tendance est `unknown` et la forme n'est pas rejetée uniquement pour cette raison. Cela protège les tests, petits datasets et débuts d'historique.

## 8. Double Top / Double Bottom

Séquence :

```text
Double Top    HIGH -> LOW  -> HIGH
Double Bottom LOW  -> HIGH -> LOW
```

Contraintes P5.v2 :

- espacement des deux extrêmes : 5 à 120 bougies ;
- écart entre les deux sommets/creux <= `1.0 ATR` ;
- profondeur jusqu'à la neckline >= `1.25 ATR` ;
- tendance préalable cohérente ;
- confirmation uniquement par clôture au-delà de la neckline avec buffer ATR.

La figure reste `forming` tant que la neckline n'est pas cassée.

## 9. Head & Shoulders / Inverse H&S

Séquence :

```text
H&S :     HIGH LOW HIGH LOW HIGH
Inverse : LOW HIGH LOW HIGH LOW
```

Contraintes :

- épaules comparables : écart <= `1.25 ATR` ;
- deux points de neckline compatibles : écart <= `1.5 ATR` ;
- tête au moins `1.0 ATR` plus extrême que les épaules ;
- symétrie temporelle gauche/droite bornée ;
- tendance préalable cohérente ;
- confirmation par cassure de neckline à la clôture.

La neckline peut être inclinée.

## 10. Triangles, wedges, channels et ranges

P5.v2 utilise trois pivots hauts et trois pivots bas confirmés.

Deux régressions sont ajustées :

```text
upper(t) = a_high * t + b_high
lower(t) = a_low  * t + b_low
```

### 10.1 Qualité de ligne

Pour chaque ligne, l'erreur quadratique moyenne des pivots est mesurée en ATR.

```text
line_error <= 0.65 ATR
```

Une ligne très éloignée de ses propres pivots n'est donc plus considérée comme une trendline valide.

### 10.2 Durée

La formation doit durer entre 10 et 180 bougies dans P5.v2.

### 10.3 Largeur

La distance entre borne haute et borne basse doit représenter au moins :

```text
1.5 ATR
```

Une micro-structure insignifiante est rejetée.

### 10.4 Triangle ascendant

```text
upper ~ horizontal
lower monte
largeur se contracte
```

### 10.5 Triangle descendant

```text
upper descend
lower ~ horizontal
largeur se contracte
```

### 10.6 Triangle symétrique

```text
upper descend
lower monte
largeur se contracte
```

La largeur en fin de formation doit représenter au maximum 80 % de la largeur initiale.

### 10.7 Rising / Falling Wedge

Les deux bornes vont dans le même sens mais convergent.

```text
Rising wedge  : support monte plus vite que résistance
Falling wedge : résistance baisse plus vite que support
```

### 10.8 Channel

Les deux lignes :

- vont dans le même sens ;
- ont des pentes proches ;
- conservent une largeur relativement stable.

Ratio final / initial de largeur accepté :

```text
0.65 .. 1.35
```

### 10.9 Range

Les deux pentes sont proches de zéro et la largeur reste stable.

## 11. Apex des structures convergentes

Pour un triangle ou wedge, les deux droites doivent converger vers un apex situé **après** le dernier pivot de formation.

Un apex déjà dépassé ou absurdement éloigné invalide la classification géométrique.

P5.v2 borne l'apex à quatre fois la durée de la formation après son dernier pivot.

## 12. Breakout

Une figure n'est confirmée que sur clôture.

Le buffer est :

```text
0.10 ATR
```

Pour une cassure supérieure :

```text
close > upper_boundary + 0.10 ATR
```

Pour une cassure inférieure :

```text
close < lower_boundary - 0.10 ATR
```

La transition `confirmed` conserve aussi :

- `breakout_strength_atr` ;
- `volume_ratio_20` lorsque disponible ;
- niveau de breakout ;
- direction.

Le volume est conservé comme **evidence analytique**, pas comme condition obligatoire de confirmation en P5.v2.

## 13. Invalidation d'une cassure

Après confirmation, le moteur observe une fenêtre proportionnelle à la durée du pattern.

Une cassure est marquée `invalidated` si le prix réintègre la structure avec le même buffer ATR.

Exemple pour un breakout haussier :

```text
confirmed : close > résistance + buffer
invalidated : close futur < résistance courante - buffer
```

Cela représente plus fidèlement un failed breakout que l'ancienne règle exigeant de traverser toute la structure opposée.

## 14. Timeout

P5.v1 utilisait 60 bougies pour tout.

P5.v2 adapte la fenêtre à la durée du pattern :

```text
lookahead ~= 1.5 × durée de formation
minimum 12 bougies
maximum 90 bougies
```

La fenêtre d'invalidation post-confirmation est également proportionnelle, entre 6 et 30 bougies.

## 15. Quality score

Chaque figure contient désormais dans `metadata` un :

```text
quality_score: 0 .. 100
```

Ce score mesure uniquement la **qualité géométrique disponible au moment de la formation**.

Il ne mesure pas :

- la rentabilité future ;
- la probabilité de succès ;
- la qualité du trade ;
- le rendement après cassure.

Il peut inclure selon la famille :

- symétrie ;
- prominence ;
- profondeur ;
- tendance préalable ;
- erreur de trendline ;
- contraction ;
- durée ;
- répartition des touches.

Le breakout futur n'entre pas dans le `quality_score` afin d'éviter une fuite temporelle lors d'analyses futures basées sur la qualité à la formation.

## 16. Déduplication causale

P5.v2 peut rencontrer plusieurs fenêtres très proches décrivant la même zone.

La déduplication suit une règle importante :

> Une figure observée dans le passé ne peut pas être supprimée parce qu'une figure plus complète apparaît plus tard.

Le moteur traite donc les candidats dans l'ordre de leur `detected_at` et rejette uniquement les **nouveaux** candidats qui sont presque des doublons d'un pattern déjà observable.

La déduplication utilise :

- pivots communs ;
- chevauchement temporel ;
- même `pattern_type`.

Elle ne regarde pas le résultat futur du pattern.

## 17. États et causalité

### forming

La géométrie minimale existe et tous ses pivots nécessaires sont confirmés.

### confirmed

Une clôture ultérieure casse la frontière pertinente avec buffer.

### failed

La structure est rompue avant confirmation ou expire sans breakout dans sa fenêtre.

### invalidated

Une cassure confirmée réintègre ensuite la structure dans la fenêtre d'invalidation.

Chaque transition possède son propre `occurred_at`.

Pour P6, l'anchor correct sera donc par exemple :

```text
pattern_transition.status = confirmed
pattern_transition.occurred_at = T
```

et non la date finale du pattern.

## 18. Provenance

Si un pivot constitutif utilise une bougie `synthetic_proxy`, la figure conserve cette provenance.

Cela permettra d'étudier séparément :

```text
patterns native only
patterns incluant continuité synthétique
```

## 19. Contrat de rendu pour P5B

Le backend P5A et le frontend P5B sont volontairement séparés.

Le prochain lot frontend doit respecter les règles suivantes.

### 19.1 Ne pas afficher toutes les figures par défaut

Mode par défaut recommandé :

```text
confirmed only
quality_score >= seuil UI
figures intersectant la fenêtre visible
maximum faible de figures simultanées
```

### 19.2 Focus pattern

Cliquer sur une figure dans une liste doit :

- centrer le chart sur elle ;
- mettre ses segments en évidence ;
- atténuer ou masquer les autres ;
- afficher ses métriques et ses pivots constitutifs.

### 19.3 Style par état

Recommandation :

```text
forming     -> trait fin / pointillé / discret
confirmed   -> trait plein
failed      -> masqué par défaut
invalidated -> masqué par défaut
selected    -> trait plus épais et contraste fort
```

### 19.4 Markers

Par défaut, ne montrer que la transition importante (`confirmed`).

`forming`, `failed` et `invalidated` doivent être activables séparément.

### 19.5 Pivots

Les pivots globaux doivent être désactivés par défaut. Lorsqu'une figure est sélectionnée, seuls ses pivots constitutifs peuvent être mis en évidence.

### 19.6 Pas de série TradingView par segment visible globalement

Le rendu P5.v1 créait beaucoup de `LineSeries`, ce qui rendait le chart chargé et difficile à lire.

P5B doit privilégier :

- peu de figures visibles ;
- sélection/focus ;
- styles hiérarchisés ;
- création/destruction bornée des séries.

## 20. Validation obligatoire avant P6

P5.v2 doit être inspecté manuellement sur au moins :

```text
1d
4h
1h
```

Pour chaque famille, documenter :

- vrais positifs visuellement plausibles ;
- faux positifs ;
- figures manquées ;
- doublons ;
- qualité de la confirmation ;
- comportement autour des gaps/proxy ;
- sensibilité au timeframe.

Les paramètres ne doivent pas être ajustés en fonction du rendement futur. Ils doivent d'abord être ajustés pour la **fidélité géométrique**.

L'étude des outcomes appartient ensuite à P6.

## 21. Paramètres canoniques P5.v2

```text
pivot left/right                    3 / 3
pivot prominence                    0.65 ATR
prior trend lookback                30 bars
prior trend minimum                 1.5 ATR
Double Top/Bottom mismatch          <= 1.0 ATR
Double Top/Bottom depth             >= 1.25 ATR
H&S shoulder mismatch               <= 1.25 ATR
H&S neckline mismatch               <= 1.5 ATR
H&S head prominence                 >= 1.0 ATR
geometry line error                 <= 0.65 ATR
geometry minimum width              >= 1.5 ATR
geometry duration                   10 .. 180 bars
triangle/wedge max width ratio      0.80
channel stable width ratio          0.65 .. 1.35
breakout buffer                     0.10 ATR
lookahead                            12 .. 90 bars, proportional
post-confirm invalidation            6 .. 30 bars, proportional
```

Ces paramètres sont **des valeurs de départ versionnées**, pas des vérités universelles.


## P8 — Validation et calibration

P8A n'altère pas les seuils P5.v2. Il exécute les mêmes règles sur `p5_pivots` et `zigzag_p7c`, conserve les candidats rejetés et expose leurs métriques/raisons. Toute évolution future du registry de production doit être précédée d'une inspection visuelle P8B et de tests de non-régression.
