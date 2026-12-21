"""Tests for the top-level ml serving wrappers (ml.retrieve / ml.predict_outcome).

These verify the adapter-facing contract (names, arg order, key remapping)
WITHOUT loading the real index/model, by monkeypatching the engines. The live
end-to-end path is exercised by the API's own tests once weights are present.
"""

from __future__ import annotations

from dataclasses import dataclass

import ml
import ml.predict as predict_engine
import ml.retrieval as retrieval_engine


def test_top_level_names_exposed():
    assert hasattr(ml, "retrieve") and callable(ml.retrieve)
    assert hasattr(ml, "predict_outcome") and callable(ml.predict_outcome)
    assert "retrieve" in dir(ml) and "predict_outcome" in dir(ml)


@dataclass
class _FakeCase:
    id: str
    problem: str
    category: str
    outcome: str
    barrier: str
    similarity: float


class _FakeIndex:
    def retrieve(self, query, k=20, category=None):
        return [
            _FakeCase("ora-1", "motor stopped spinning", "vacuum_cleaner", "fixed", "", 0.81),
            _FakeCase("ora-2", "dead on arrival", "vacuum_cleaner", "end_of_life", "no_parts", 0.52),
        ]


def test_retrieve_contract_shape(monkeypatch):
    monkeypatch.setattr(retrieval_engine, "load_default", lambda: _FakeIndex())
    out = ml.retrieve("vacuum won't spin", category="vacuum_cleaner", k=2)
    assert set(out) >= {"cases", "stats", "provenance"}
    assert out["stats"]["n"] == 2
    first = out["cases"][0]
    assert first["case_id"] == "ora-1"
    assert first["snippet"] == "motor stopped spinning"
    assert 0.0 <= first["similarity"] <= 1.0
    assert set(out["stats"]["outcome_counts"]) == {"fixed", "repairable", "end_of_life"}


def test_predict_outcome_contract_shape(monkeypatch):
    def fake_engine(query, category=None):
        return {
            "probs": {"fixed": 0.6, "repairable": 0.3, "end_of_life": 0.1},
            "predicted": "fixed",
            "top_prob": 0.6,
            "abstain": False,
            "abstain_reasons": [],
            "n_similar": 42,
            "top_similarity": 0.8,
            "retrieved_summary": {},
            "model_id": "m1_tfidf_lr",
            "masked": True,
        }

    monkeypatch.setattr(predict_engine, "predict_outcome", fake_engine)
    out = ml.predict_outcome("vacuum won't spin", category="vacuum_cleaner")
    assert out["probabilities"]["fixed"] == 0.6
    assert out["n"] == 42
    assert out["abstained"] is False
    assert out["calibrated"] is True
    assert out["provenance"]["model_version"] == "m1_tfidf_lr"
