from types import SimpleNamespace

import pandas as pd

from colharmonize import publish, writeback
from colharmonize.writeback import definition, value_mapping


def test_value_mapping_is_complete_or_absent():
    assert value_mapping("[]", ["a", "b"]) == (None, [])
    assert value_mapping(None, ["a"]) == (None, [])
    # MetaMend refuses a recode that leaves a reported value out: unrecoded values map to themselves.
    assert value_mapping('[["DS", "Down syndrome"]]', ["DS", "control"]) == (
        {"DS": "Down syndrome", "control": "control"}, ["control"])


def test_a_stated_identity_is_a_decision():
    recodes = '[["DS", "Down syndrome"], ["control", "control"]]'
    assert value_mapping(recodes, ["DS", "control"])[1] == []


def test_values_match_recodes_as_in_the_pooled_table():
    recodes, distinct = '[["male", "M"], ["Male", "m"]]', ["Male", "MALE ", "female"]
    mapping, undecided = value_mapping(recodes, distinct)
    recode = publish._recoder(recodes)
    assert {v: mapping[v] for v in distinct} == {v: recode(v) for v in distinct}
    assert undecided == ["female"]


def test_proposals_list_undecided_values(monkeypatch, tmp_path):
    variables = pd.DataFrame([{"variable_id": "V1", "review_status": "accepted", "name": "disease", "tier": "quick",
                               "predicate": "none", "primary_curie": "", "primary_label": "", "primary_iri": "",
                               "qualifiers": "", "n_columns": 3, "n_studies": 3}])
    recodes = {"S1": '[["DS", "Down syndrome"]]', "S2": '[["DS", "Down syndrome"]]', "S3": "[]"}
    columns = pd.DataFrame([{"study_id": s, "column": "dx", "variable_id": "V1", "recodes": r}
                            for s, r in recodes.items()])
    fields = {("S1", "dx"): ("f1", ["DS", "control"]), ("S2", "dx"): ("f2", ["DS"]), ("S3", "dx"): ("f3", ["DS"])}
    monkeypatch.setattr(publish, "build", lambda ws, ontology: (variables, columns, None))
    monkeypatch.setattr(writeback.gb, "characteristic_fields", lambda project: fields)
    (partial, full, copied), report = writeback.proposals(SimpleNamespace(root=tmp_path, metamend=tmp_path), None)
    assert partial["workflow_provenance"] == {"undecided_values": ["control"]}
    assert "1 of 2 reported values had no recode" in partial["rationale"]
    assert full["workflow_provenance"] == {"undecided_values": []} and "undecided" not in full["rationale"]
    assert copied["mappings"] is None and copied["workflow_provenance"] == {}
    assert list(report.undecided_values) == ['["control"]', "[]", "[]"]


def test_definition_states_predicate_and_term():
    v = SimpleNamespace(predicate="broad", primary_curie="EFO:0000246", primary_label="age",
                        qualifiers="event_time_anchor=enrolment")
    assert definition(v).startswith("broad age [EFO:0000246]; qualifiers: event_time_anchor=enrolment")
    none = SimpleNamespace(predicate="none", primary_curie="", primary_label="", qualifiers="")
    assert definition(none).startswith("no ontology term (none)")
