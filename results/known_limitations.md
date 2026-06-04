# Known Limitations

- The public repository is portfolio-oriented. Raw Excel files, large feature tables, trained model weights, and full intermediate outputs are intentionally excluded from Git tracking via .gitignore.
- The traffic predictor reaches 8.71% average deviation on total flow for ZGGG, but departure and arrival subtasks are 13.90% and 13.37%, and high-deviation-hour counts do not fully pass the target.
- The recovery optimizer is a runway/departure-queue MILP prototype. It is not a complete aircraft-crew-passenger integrated recovery system.
- Existing optimized outputs still contain some same-airport departure gaps below 60 seconds; strict operational separation requires a stronger all-pair, robust-conflict-set, or iterative lazy-constraint implementation.
- Local TeX compilation requires XeLaTeX/latexmk, which were not installed in this environment during repository restructuring.
