# Measured project results

On Voyager, we tested whether recovered C could replace the original function at its known interface and match all ten ExeBench tests. ROC-AUC and average precision (AP) use scores before calibration.

We planned 19,068 tool and build combinations across 4,267 functions. We checked 7,924 pairs of binaries built with and without symbols. We dropped 1,377 final records whose source repository or function body also appeared in development. The main comparison uses 6 development settings with pass rates between 10% and 90%.

For Ghidra, the random forest reached ROC-AUC 0.956 (0.945 to 0.965) on development functions held out of training. Its ROC-AUC was 0.938 (0.901 to 0.964) on the development outputs that compiled and 0.916 (0.886 to 0.939) on the clean final set. [Results by tool](within_tool.csv)

## Model comparison across both tools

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

Pooled ROC-AUC was 0.961 (95% repository bootstrap interval 0.952 to 0.969). The clean final test had 2,192 Ghidra rows and AP 0.962. Pooled AUC among already-compilable development rows was 0.955.

## Coverage and tool choice

Keeping the highest-scored 70% raised the pass rate by 5.4 to 24.7 points over each setting's starting rate.

On 1,630 development pairs, choosing a tool with the model passed 70.0%, compared with 68.3% for the best fixed tool. That is +1.72 points (95% interval 0.80 to 2.82) and 66.7% of the 2.58-point oracle gap. RetDec ran only on development.

Transfer ROC-AUC was 0.858 from -O0 to -O3 and 0.642 from Ghidra to RetDec. On the optional -Os cohort it was 0.868 after training on -O0 and 0.905 after training on -O3.

We set aside 1,433 of 7,984 supported function and optimization-level attempts (17.95%) during the reference check. We examined 50 randomly sampled exclusions by hand. [Population and audit summary](reference_review.json) · [Sample notes](reference_audit_notes.csv)

We reused the original function folds and refit after dropping each kind of signature rejection from both training and validation. [Adapter decisions by output](adapter_rejections.csv) · [ROC-AUC, sample sizes, and intervals](interface_exclusions.csv)

| Development cohort | Pooled ROC-AUC | Ghidra ROC-AUC | RetDec ROC-AUC |
| --- | ---: | ---: | ---: |
| Full strict cohort | 0.961 | 0.956 | 0.914 |
| Exclude return presence | 0.963 | 0.963 | 0.901 |
| Exclude argument count | 0.960 | 0.953 | 0.929 |

The return-rule experiment set aside 6 development rows without a stable relaxed label. On 1,624 matched pairs, ignoring extra returns for void functions raised the RetDec pass rate from 10.5% to 25.7%. The router's gain over the fixed tool was +1.97 points under strict labels (1.01 to 3.12) and +2.59 points under relaxed labels (1.41 to 3.93). [Both protocols](return_sensitivity.json) · [Rerun outcomes](return_sensitivity_rows.csv)

[Compilation-stage breakdown](compile_breakdown.csv) · [Instruction permutation](instruction_subgroups.csv) · [Stripped twin outcomes](stripped_pairs.csv)

`make reproduce` refits the comparison from the numeric features, labels, and folds here. The private cache holds the original and recovered C, binaries, I/O examples, validation traces, and readability answer keys.
