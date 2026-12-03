# Measured project results

Full ExeBench evaluation on Voyager. See the final report for the label and split protocol.

The main matrix planned 19,068 rows across 4,267 functions. We verified 7,924 binary twins and excluded 1,377 final records with development overlap. The headline evaluation used 6 development cells after the 10%-90% pass-rate gate.

| Function-grouped development | Rows | Passes | ROC-AUC | Average precision |
| --- | ---: | ---: | ---: | ---: |
| Random forest | 7,343 | 4,229 | 0.960 | 0.966 |
| Histogram gradient boosting | 7,343 | 4,229 | 0.955 | 0.960 |
| RBF SVM | 7,343 | 4,229 | 0.920 | 0.928 |
| L2 logistic regression | 7,343 | 4,229 | 0.862 | 0.872 |
| Optimization-level logistic regression | 7,343 | 4,229 | 0.516 | 0.586 |
| Majority baseline | 7,343 | 4,229 | 0.500 | 0.576 |

Random forest was selected by development AP. Its grouped AUC was 0.960 (95% repository bootstrap interval 0.951 to 0.968). Its clean final test had 2,192 rows, AUC 0.916 and AP 0.958. AUC among already-compilable development rows was 0.952.

At 70% coverage, the pass-rate difference against the cell base rate ranged from 5.4 to 24.7 percentage points. The router passed 70.0% versus 68.3% for the fixed comparator across 1,630 pairs. The absolute gain was +1.72 points (95% interval 0.80 to 2.82). The oracle gap was 2.58 points and the share closed was 66.7%.

Transfer ROC-AUC was 0.852 from -O0 to -O3 and 0.654 from Ghidra to RetDec. On the optional -Os cohort it was 0.864 after training on -O0 and 0.903 after training on -O3. The packet generation identified 120 main outputs and ten practice items. See the report for the status of the independent human ratings.

This directory contains numeric predictors and outcome statuses. Original and recovered code, binaries, I/O examples, validator traces, and annotation keys are held in the private experiment cache. `make results` regenerates the statistics and figures.
