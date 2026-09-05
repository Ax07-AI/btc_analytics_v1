# Patterns

Le moteur courant est `p5.v2`.

Il détecte des pivots 3/3 causaux filtrés par prominence ATR, puis des figures chartistes déterministes avec :

- normalisation par volatilité ;
- tendance préalable pour les retournements ;
- contrôle de qualité des trendlines ;
- contraction/stabilité géométrique ;
- confirmation par clôture avec buffer ATR ;
- invalidation par réintégration ;
- score de qualité géométrique ;
- déduplication causale.

La méthodologie canonique détaillée est documentée dans :

`docs/CHART_PATTERN_METHODOLOGY.md`

Une figure n'est jamais une décision de trading. Pour l'analyse future, les anchors doivent utiliser les timestamps des transitions (`forming`, `confirmed`, `failed`, `invalidated`), jamais le statut final comme information rétroactive.
