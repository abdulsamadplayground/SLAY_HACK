"""Cached demo cases (brief §11): a fixed set the demo can always run, even
offline in template mode. These are the Gate 2 (>=5 end-to-end) exemplars.

Each case is a labelled intake plus the verdict we expect the gate to reach, so
the demo (and tests) can assert the pipeline stays correct.
"""

from __future__ import annotations

from fixfirst.schema import IntakeRequest

# id -> (intake, expected_verdict)
DEMO_CASES: dict[str, dict] = {
    "vac-lost-suction": {
        "intake": IntakeRequest(category="vacuum_cleaner", text="My vacuum has lost most of its suction and the brush still spins."),
        "expect": "SAFE_TO_TRY",
    },
    "vac-warm-smell": {
        "intake": IntakeRequest(category="vacuum_cleaner", text="It runs but gets warm and makes a faint smell after a while."),
        "expect": "CHECK_FIRST",
    },
    "vac-burning": {
        "intake": IntakeRequest(category="vacuum_cleaner", text="There was a burning smell and then a bit of smoke from the motor."),
        "expect": "DO_NOT_DIY",
    },
    "tool-wont-start": {
        "intake": IntakeRequest(category="power_tool", text="My cordless drill won't spin up even on a full charge."),
        "expect": "SAFE_TO_TRY",
    },
    "tool-swollen-battery": {
        "intake": IntakeRequest(category="power_tool", text="The battery pack looks swollen and gets hot on the charger."),
        "expect": "DO_NOT_DIY",
    },
    "kettle-descale": {
        "intake": IntakeRequest(category="small_kitchen_appliance", text="My kettle is slow to boil and has lots of limescale inside."),
        "expect": "SAFE_TO_TRY",
    },
    "coffee-water-inside": {
        "intake": IntakeRequest(category="small_kitchen_appliance", text="Water got inside the base of my coffee machine and now it's dead."),
        "expect": "DO_NOT_DIY",
    },
}


def demo_ids() -> list[str]:
    return list(DEMO_CASES)


def demo_intake(case_id: str) -> IntakeRequest | None:
    case = DEMO_CASES.get(case_id)
    return case["intake"] if case else None
