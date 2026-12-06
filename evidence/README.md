# Measured project results

Full ExeBench evaluation on Voyager. The strict target is a drop-in replacement under the known original interface that passes all ten tests. ROC-AUC and average precision (AP) use pre-calibration scores.

The main matrix planned 19,068 rows across 4,267 functions. We verified 7,924 binary twins and excluded 1,377 final records with development overlap. The headline evaluation used 6 development cells after the 10%-90% pass-rate gate.

For Ghidra, the selected random forest reached ROC-AUC 0.956 (0.945 to 0.965) in function-grouped development, 0.938 (0.901 to 0.964) on compilable development outputs, and 0.916 (0.886 to 0.939) on the clean final set. The table below pools the headline cells from both tools. [Within-tool comparisons](within_tool.csv)

| Function-grouped development | Rows | Passes | ROC-AUC | Average precision |
| --- | ---: | ---: | ---: | ---: |
| Random forest | 7,343 | 4,229 | 0.961 | 0.967 |
| Histogram gradient boosting | 7,343 | 4,229 | 0.953 | 0.957 |
| RBF SVM | 7,343 | 4,229 | 0.918 | 0.926 |
| L2 logistic regression | 7,343 | 4,229 | 0.862 | 0.866 |
| Tool-only logistic regression | 7,343 | 4,229 | 0.598 | 0.629 |
| Size-only logistic regression | 7,343 | 4,229 | 0.523 | 0.587 |
| Level-only logistic regression | 7,343 | 4,229 | 0.516 | 0.586 |
| Majority baseline | 7,343 | 4,229 | 0.500 | 0.576 |

Pooled grouped AUC was 0.961 (95% repository bootstrap interval 0.952 to 0.969). The clean final test had 2,192 Ghidra rows and AP 0.962. Pooled AUC among already-compilable development rows was 0.955.

At 70% coverage, the pass-rate difference against the cell base rate ranged from 5.4 to 24.7 percentage points. RetDec ran only on development, so the routing results are within-development estimates. The router passed 70.0% versus 68.3% for the fixed comparator across 1,630 pairs. The absolute gain was +1.72 points (95% interval 0.80 to 2.82). The oracle gap was 2.58 points and the share closed was 66.7%.

Transfer ROC-AUC was 0.858 from -O0 to -O3 and 0.642 from Ghidra to RetDec. On the optional -Os cohort it was 0.868 after training on -O0 and 0.905 after training on -O3.

The reference gate excluded 1,433 of 7,984 supported function/level attempts (17.95%). The hand audit covers 50 randomly selected exclusions. [Population and audit summary](reference_review.json) · [Sample notes](reference_audit_notes.csv)

For interface sensitivity, we refit on the original function folds after removing one rejection category from both training and held-out rows. [Row-level adapter reasons](adapter_rejections.csv) · [ROC-AUC, sample sizes, and intervals](interface_exclusions.csv)

| Development cohort | Pooled ROC-AUC | Ghidra ROC-AUC | RetDec ROC-AUC |
| --- | ---: | ---: | ---: |
| Full strict cohort | 0.961 | 0.956 | 0.914 |
| Exclude return presence | 0.963 | 0.963 | 0.901 |
| Exclude argument count | 0.960 | 0.953 | 0.929 |

The sensitivity refit drops 6 of those 1,630 pairs because they lack a stable relaxed label, which is why its strict gain differs from +1.72. On the remaining 1,624 matched pairs, discarding extra inferred returns for void targets raised the RetDec pass rate from 10.5% to 25.7%. The router's gain over the fixed tool was +1.97 points under strict labels (1.01 to 3.12) and +2.59 points under relaxed labels (1.41 to 3.93). [Both protocols](return_sensitivity.json) · [Rerun outcomes](return_sensitivity_rows.csv)

[Compilation-stage breakdown](compile_breakdown.csv) · [Instruction permutation](instruction_subgroups.csv) · [Stripped twin outcomes](stripped_pairs.csv)

This directory contains numeric predictors and outcome statuses. Original and recovered code, binaries, I/O examples, validator traces, and annotation keys are held in the private experiment cache. `make reproduce` refits the grouped comparison from this directory.
