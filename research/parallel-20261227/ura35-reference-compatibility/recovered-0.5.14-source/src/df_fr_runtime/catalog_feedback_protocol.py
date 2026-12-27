"""Frozen local engineering protocol, not a scientific experiment or market clock."""
FAMILY="sr02_mature_feedback_engineering_v1"
SCOPE="FIXED_DECLARATIVE_MATURE_FEEDBACK_ENGINEERING_CHECK"
SCHEMA="df-fr/fixed-catalog-mature-feedback-spec/v0.1"
ADAPTER="fixed_declarative_mature_feedback_v1"
EXPERIMENT="SR02_FEEDBACK_CHECK_01"
SEED=2026122721
ARMS=("knowledge","neutral")
INITIAL={"knowledge":[.1,.7,.1,.1],"neutral":[.25,.25,.25,.25]}
WIDTH=12
DEV=72
B=6
STEPS=6
ETA=.32
FLOOR=.2
RESET=.15
# (origin, availability): None is explicit missing; >= STEPS is not evaluated.
DUE=(2,None,5,4,6,7)
PLANTS=(15,0,2,30,4,5)  # only matured origins generated
BUDGET={"logical_steps":6,"arm_count":2,"candidate_space":36,"proposal_budget_each_arm":6,
        "proposal_slots":72,"mature_feedback_events":6,"missing_feedback_events":2,
        "not_matured_feedback_events":4,"candidate_scoring_calls":36,
        "dev_rows_scored_candidates":2592,"unique_synthetic_dev_panels":3,"dev_rows_per_panel":72}
SOURCE={
 "commit":"e4f0d576efddec55c43bd33af2ff8946e6060b28",
 "run_blob":"ab4601f4f85d272970f0c4f90ab3fdcb9f559aa8",
 "run_sha256":"61e3b88c113af2ef6a89e656c4e61fbf4f2544abfce15f2138896f8c722aa4f0",
 "profile_blob":"85fb054b2067a95dc8011d31d1500dfcecb85521",
 "profile_sha256":"1fbefd68ff6f4b9a8a062d667972c3514c0c3285855f889c98bcb8a99e59c4fe",
 "asset_id":"URA-X06-SR02-TRANSFER-20261227-1",
 "asset_content_sha256":"ea309d6d18b4e609c8dc82f0e3e8489037ab7ab3cb8d1f5b5a3ab2a9c5bdc492",
 "reuse":"posterior formula, floor mixture weights, reset, stable weighted priorities; not original run, no alpha/financial claim"
}
