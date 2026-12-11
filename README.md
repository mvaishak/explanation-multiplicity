# Explanation multiplicity

Can classifiers with similar predictive performance make the same prediction while disagreeing about the direction of a feature's contribution?

This project examines explanation multiplicity through exact enumeration of finite classifier families and analytical Integrated Gradients (IG). It compares linear classifiers, classifiers with feature interactions, and classifiers with an independent nuisance feature.

Developed as a final research project for DSC 291: Explainable and Interpretable AI at UC San Diego.

## Key findings

- Across 100 synthetic runs, Interaction models exhibit 6.65% pairwise attribution sign disagreement on the original features, compared with zero for Linear and Nuisance under the primary experimental condition.
- Disagreement remains at 6.95% even where all eligible Interaction models predict the same class.
- Feature interactions permit opposing attribution signs despite positive main-feature coefficients.
- Predictive ambiguity can increase without corresponding increases in original-feature attribution sign disagreement.
- On UCI Credit data, Interaction models exhibit 21.61% attribution sign disagreement, compared with 15.04% for Linear models.

These findings are specific to the tested classifier families, coefficient grids, and eligibility rules.

## Paper and reproduction

- [Research paper](paper/main.pdf)
- [LaTeX source](paper/main.tex)
- [Reproduction guide](paper/README.md)
