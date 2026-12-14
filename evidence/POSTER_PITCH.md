# Poster pitch

When the source code is missing, a decompiler gives you C to work with. It can look right and still give the wrong answer. We used ExeBench to check whether the recovered C could replace the original function and match ten test cases.

On our final Ghidra test, the model ranked a passing output above a failing one about 92% of the time. In development, keeping the top 70% by score raised the pass rate by up to 25 percentage points. Switching between Ghidra and RetDec gained about two points there. We had to rule out 18% of the supported build attempts at the reference check before we could judge the decompilers on the rest.
