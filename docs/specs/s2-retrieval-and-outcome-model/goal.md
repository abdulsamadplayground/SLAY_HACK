# Goal (S2, Must)

Similar-case retrieval + calibrated outcome prediction. Measure embedding throughput before indexing and size the index. Given an evidence query + category, return top-k similar cases (similarity, outcome, barrier) and a stats summary computed in code. Train M1 (TF-IDF+LR), M2 (embedding+LR), M3 (kNN), calibrate, select by validation log loss. Abstain per brief §9.4. Store model/index/thresholds with version + data stamps. Acceptance: Gate 1 item 4 evaluated and recorded; unit tests for retrieval + abstention.
