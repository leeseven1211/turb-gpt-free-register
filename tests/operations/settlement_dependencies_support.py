"""测试共用替身与夹具；保留原隔离和断言语义。"""
from __future__ import annotations


def existing_child_obligation(parent, child):
    """Same typed shape emitted by the native completion adapter."""
    return {
        "action_kind": "completion_dependency",
        "resource_identity": f"completion:{parent['run']['id']}:{child['source_system']}:{child['id']}",
        "blocks_permit": False,
        "payload": {
            "parent_source_system": parent["source_system"],
            "parent_source_id": str(parent["id"]),
            "parent_run_id": parent["run"]["id"],
            "child_source_system": child["source_system"],
            "child_source_id": str(child["id"]),
            "dependency_type": "account_completion",
            "payload": {"parent_run_id": parent["run"]["id"], "remaining_steps": [],
                        "settings": {}, "result_summary": {"completed_steps": ["existing_child"]}},
        },
    }
