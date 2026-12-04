# Measured project results

Full ExeBench evaluation on Voyager. See the final report for the label and split protocol.

The main matrix planned 19,068 rows across 4,267 functions. We verified 7,924 binary twins and excluded 1,377 final records with development overlap. The headline evaluation used 6 development cells after the 10%-90% pass-rate gate.

For Ghidra, the selected random forest reached ROC-AUC 0.955 (0.944 to 0.964) in function-grouped development, 0.933 (0.898 to 0.961) on compilable development outputs, and 0.916 (0.887 to 0.940) on the clean final set. The table below pools the headline cells from both tools. [Within-tool comparisons](within_tool.csv)

| Function-grouped development | Rows | Passes | ROC-AUC | Average precision |
| --- | ---: | ---: | ---: | ---: |
| Random forest | 7,343 | 4,229 | 0.960 | 0.966 |
| Histogram gradient boosting | 7,343 | 4,229 | 0.955 | 0.960 |
| RBF SVM | 7,343 | 4,229 | 0.920 | 0.928 |
| L2 logistic regression | 7,343 | 4,229 | 0.862 | 0.872 |
| Tool-only logistic regression | 7,343 | 4,229 | 0.598 | 0.629 |
| Size-only logistic regression | 7,343 | 4,229 | 0.523 | 0.587 |
| Level-only logistic regression | 7,343 | 4,229 | 0.516 | 0.586 |
| Majority baseline | 7,343 | 4,229 | 0.500 | 0.576 |

Pooled grouped AUC was 0.960 (95% repository bootstrap interval 0.951 to 0.968). The clean final test had 2,192 Ghidra rows and AP 0.958. Pooled AUC among already-compilable development rows was 0.952.

At 70% coverage, the pass-rate difference against the cell base rate ranged from 5.4 to 24.7 percentage points. The router passed 70.0% versus 68.3% for the fixed comparator across 1,630 pairs. The absolute gain was +1.72 points (95% interval 0.80 to 2.82). The oracle gap was 2.58 points and the share closed was 66.7%.

Transfer ROC-AUC was 0.852 from -O0 to -O3 and 0.654 from Ghidra to RetDec. On the optional -Os cohort it was 0.864 after training on -O0 and 0.903 after training on -O3.

The reference gate excluded 1,433 of 7,984 supported function/level attempts (17.95%). The hand audit covers 50 randomly selected exclusions. [Population and audit summary](reference_review.json) · [Sample notes](reference_audit_notes.csv)

On 1,624 matched pairs, discarding extra inferred returns for void targets raised the RetDec pass rate from 10.5% to 25.7%. The router's gain over the fixed tool was +1.97 points under strict labels (1.01 to 3.12) and +2.59 points under relaxed labels (1.41 to 3.93). [Both protocols](return_sensitivity.json) · [Rerun outcomes](return_sensitivity_rows.csv)

[Compilation-stage breakdown](compile_breakdown.csv) · [Instruction permutation](instruction_subgroups.csv) · [Stripped twin outcomes](stripped_pairs.csv)

This directory contains numeric predictors and outcome statuses. Original and recovered code, binaries, I/O examples, validator traces, and annotation keys are held in the private experiment cache. `make reproduce` refits the grouped comparison from this directory.
