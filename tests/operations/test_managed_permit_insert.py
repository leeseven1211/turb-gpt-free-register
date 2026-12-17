"""普通 Permit INSERT 可缓存，SQL 和独立票据参数保持原行为。"""
from tests.storage_support import managed_permit_insert as facts


def test_permit_insert_keeps_exact_sql_and_is_cacheable():
    result, statements = facts.captured(1)
    observed = facts.compatibility(statements[0][0])
    assert observed["sql"] == observed["old_sql"]
    assert observed["params"] == observed["old_params"]
    assert observed["translated_sql"] == observed["old_translated_sql"]
    assert "test_captured_permit.operation_execution_permits" in observed["translated_sql"]
    assert observed["cache_key"] is not None
    assert statements[0][1] == {"permit_schema": "test_permit"}
    assert observed["params"]["metadata"]["settlement_ticket"]["permit_id"] == result["permit_id"]


def test_same_shape_different_payload_keeps_bindings_independent():
    first, first_statements = facts.captured(1)
    second, second_statements = facts.captured(2)
    left, right = (facts.compatibility(items[0][0]) for items in (first_statements, second_statements))
    assert left["cache_key"] is not None
    assert left["cache_key"].key == right["cache_key"].key
    assert left["params"]["metadata"]["marker"] == 1
    assert right["params"]["metadata"]["marker"] == 2
    assert first["permit_id"] != second["permit_id"]
    assert left["params"]["owner"] == {"pid": 1}
    assert right["params"]["owner"] == {"pid": 2}


def test_scope_multivalues_preserves_original_sql_and_units():
    result, statements = facts.captured(3)
    observed = facts.compatibility(statements[1][0])
    assert observed["sql"] == observed["old_sql"]
    assert observed["params"] == observed["old_params"]
    assert observed["translated_sql"] == observed["old_translated_sql"]
    assert observed["cache_key"] is None
    assert observed["params"]["units_m0"] == observed["params"]["units_m1"] == 1
    assert observed["params"]["permit_id_m0"] == result["permit_id"]


def test_ticket_json_comparison_preserves_number_and_boolean_types():
    from core.storage.operations.managed_admission_grants import _same_json

    assert _same_json({"owner": {"pid": 1}, "version": 1}, {"version": 1, "owner": {"pid": 1}})
    assert not _same_json({"version": 1}, {"version": 1.0})
    assert not _same_json({"version": 1}, {"version": True})
    assert not _same_json({"owner": {"pid": 1}}, {"owner": {"pid": True}})
