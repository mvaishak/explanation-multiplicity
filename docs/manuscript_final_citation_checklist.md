# Final citation checklist

December 4, 2026. Revised sentences were compared with the source-specific full-text checks in the preserved pre-editorial checklist. The claims retain their established meaning; no new literature claim was introduced. Source lines refer to `paper/main.tex`.

| Line | Exact citation sentence | Supporting source | Status |
|---|---|---|---|
| 21 | Their explanations can differ too, even when they predict the same class \citep{laberge2023,brunet2022}. | [Laberge et al. (2023), Section 4.1.1, Definitions 2–3](https://jmlr.org/papers/volume24/23-0149/23-0149.pdf); [Brunet et al. (2022), Sections 3.2 and 4 (CDC)](https://papers.nips.cc/paper_files/paper/2022/file/33201f38001dd381aba2c462051449ba-Paper-Conference.pdf) | Confirmed from source text |
| 30 | \citet{marx2020} define ambiguity over near-optimal classifiers as the share of points at which a good model differs from a reference prediction. | [Marx et al. (2020), Definition 3](https://proceedings.mlr.press/v119/marx20a/marx20a.pdf) | Confirmed from source text |
| 30 | \citet{hsu2022} study predictive multiplicity for probabilistic classifiers, while \citet{damour2022} describe underspecification in which predictors satisfying standard validation criteria differ on downstream behavior. | [Hsu and Calmon (2022), Sections 2–3](https://arxiv.org/pdf/2206.01295); [D’Amour et al. (2022), Introduction and Section 2](https://jmlr.org/papers/volume23/20-1335/20-1335.pdf) | Confirmed from source text |
| 32 | \citet{fisher2019} use model class reliance to bound variable importance across such models, and \citet{dong2020} study variable-importance clouds for the set of good models. | [Fisher et al. (2019), Sections 2 and 4](https://jmlr.org/papers/volume20/18-760/18-760.pdf); [Dong and Rudin (2020), author manuscript Section 2.3](https://arxiv.org/pdf/1901.03209) | Confirmed from source text |
| 32 | \citet{ewald2027} construct CASHomon sets across model classes and hyperparameters and compare global permutation importance. | [Ewald et al., Sections 3.2 and 5.3; final proceedings year 2027](https://arxiv.org/pdf/2603.15321) | Confirmed from source text |
| 34 | \citet{laberge2023} examine attribution-sign consensus across a Rashomon set, including a condition on the common sign of a prediction gap. | [Laberge et al. (2023), Section 4.1.1, Definitions 2–3](https://jmlr.org/papers/volume24/23-0149/23-0149.pdf) | Confirmed from source text |
| 36 | \citet{brunet2022} measure contradicting directions among top-$k$ Shapley explanations over model pairs and report explanation disagreement with high predictive agreement. | [Brunet et al. (2022), Sections 3.2 and 4 (CDC)](https://papers.nips.cc/paper_files/paper/2022/file/33201f38001dd381aba2c462051449ba-Paper-Conference.pdf) | Confirmed from source text |
| 36 | \citet{krishna2024} instead examine disagreement among explanation methods for a given model, a different source of variation. | [Krishna et al. (2024), Introduction and study design](https://openreview.net/pdf?id=jESY2WTZCe) | Confirmed from source text |
| 36 | I use straight-path IG as defined by \citet{sundararajan2017} and hold that attribution method fixed. | [Sundararajan et al. (2017), Section 3](https://proceedings.mlr.press/v70/sundararajan17a/sundararajan17a.pdf) | Confirmed from source text |
| 49 | Predictive ambiguity $A(S)$ is the fraction of evaluation points where some eligible model predicts differently from the selected reference, following \citet{marx2020}. | [Marx et al. (2020), Definition 3](https://proceedings.mlr.press/v119/marx20a/marx20a.pdf) | Confirmed from source text |
| 52 | It integrates each score gradient along the straight path from $b$ to the evaluation point \citep{sundararajan2017}. | [Sundararajan et al. (2017), Section 3](https://proceedings.mlr.press/v70/sundararajan17a/sundararajan17a.pdf) | Confirmed from source text |
| 72 | I also use 20 seeded stratified 60/20/20 splits of the 30,000-row UCI Default of Credit Card Clients data \citep{yeh2009}. | [Yeh (2009), UCI instances and feature list; split protocol from Credit metadata](https://archive.ics.uci.edu/dataset/350/defaultofcreditcardclients) | Confirmed from source text |

The discussion’s coefficient-sign interpretation and Appendix A’s sign-consensus comparison retain the same source support as the Brunet and Laberge entries. These are restricted mathematical comparisons, not new empirical claims about their results.

## Unresolved cited-paper claims

None. Ewald is cited using Springer’s 2027 proceedings record for ECML PKDD 2026.

Final copyedit: the IG purpose sentence now precedes the cited straight-path definition. The source claim and citation are unchanged. Raw completeness, normalization order, and the interaction-factor explanation were checked against Eq. 3 and the stored worked example.
