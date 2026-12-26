# Evaluation protocol

From the project root, activate backend/.venv and export PYTHONPATH=backend. Run python scripts/acquire.py, python scripts/index_public.py and python scripts/benchmark.py. Downloads require authorized public access. Compare checksums to datasets/manifests/public.csv as publishers revise files. Local PDFs, text and raw release.json stay ignored.

Random seed 932 selects passages containing “shall”. The first 25 probes form development data. Each of the next 100 uses five sampled terms with one labeled originating chunk. Rank metrics truncate at five. This favors lexical overlap. Document top-one accuracy was 81% and page accuracy 80%. Ranking latency includes tokenization, excludes network and database reads. Thirty invented terms tested empty results only.

Ten components crossed with twelve explicit comparison patterns produce 120 controlled cases, including 20 revision examples. Forty true positives, seventy true negatives, ten missed postfix constraints and zero false positives. All ten misses involve “or greater”. No tuning on these results. RFI checks cover template fields only. No human validation. Earlier 100 synthetic comparisons repeated three cross-project negative pairs nine times. Scores are not directly comparable.

