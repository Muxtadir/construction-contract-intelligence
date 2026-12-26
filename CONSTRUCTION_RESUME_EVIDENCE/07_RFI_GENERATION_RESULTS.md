# Evaluation plan and current measurements

The included `evaluation/results/local_demo.json` contains the only measured results in this repository. They are from a tiny original synthetic fixture, not customer data, not a human assessment, and not a production benchmark. The measurements validate data plumbing and deterministic checks only.

The target held-out evaluation should split by project/document family and compare keyword-only, vector-only, hybrid RRF, and reranked retrieval. It should report Recall@1/3/5, Precision@5, MRR, nDCG@5, citation precision/completeness, abstention, conflict precision/recall/F1, RFI field completeness, latency and throughput with sample sizes and raw outputs. No unmeasured metric should be presented as a result.

