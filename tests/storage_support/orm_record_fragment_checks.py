"""历史过滤保持限定片段，简单输入和新条件直接使用映射表达式。"""
from sqlalchemy import and_, bindparam, select, text
from sqlalchemy.dialects import postgresql
from sqlalchemy.sql import visitors
from sqlalchemy.sql.elements import TextClause

from core.storage.orm.record_entities import AccountIdentity as Account
from core.storage.orm.record_statements import mapped_clause, mapped_order, trusted_clause


def assert_mapped(test, clause):
    test.assertFalse(any(isinstance(node, TextClause) for node in visitors.iterate(clause)))

def check_common_single_field_conditions_and_default_order_are_mapped(test):
    for source, parameters in (
        ('id = %s', (1,)), ('"id" <> %s', (None,)),
        ('id = ANY(%s)', ([1, 2],)), ('TRUE', ()),
    ):
        with test.subTest(source=source):
            assert_mapped(test, mapped_clause(Account, source, parameters))
    for clause in mapped_order(Account, 'id DESC, "email" ASC'):
        assert_mapped(test, clause)
    comparison = mapped_clause(Account, 'id = %s', (None,))
    test.assertNotIn('IS NULL', str(comparison.compile(dialect=postgresql.dialect())))

def check_mapped_callbacks_keep_operators_and_do_not_accept_position_parameters(test):
    clause = mapped_clause(Account, lambda model: model.id == bindparam('wanted', 2))
    assert_mapped(test, clause)
    test.assertEqual(len(mapped_order(Account, lambda model: (model.email, model.id.desc()))), 2)
    with test.assertRaises(ValueError):
        mapped_clause(Account, Account.id == 2, (2,))
    with test.assertRaises(TypeError):
        mapped_clause(Account, lambda model: True)
    with test.assertRaises(ValueError):
        mapped_clause(Account, and_(Account.id == 2, text("1=1")))

def check_historical_readonly_subqueries_and_json_fragments_keep_bindings(test):
    source = ("data->>'url' = 'scheme:literal' AND email LIKE 'literal%%'::text "
              "AND NOT EXISTS (SELECT 1 FROM old_rows p WHERE p.id = %s) "
              "AND id IN (WITH candidate AS (SELECT 1 AS id) SELECT id FROM candidate)")
    fragment = trusted_clause(source, (7,))
    compiled = select(Account.id).where(fragment).compile(dialect=postgresql.dialect())
    test.assertEqual(compiled.params, {'record_arg_0': 7})
    test.assertIn('scheme:literal', str(compiled))
    test.assertIn('NOT EXISTS', str(compiled))
    test.assertIn('WITH candidate', str(compiled))

def check_complete_statements_and_write_subqueries_are_rejected(test):
    for source in (
        'SELECT id FROM registered_accounts', 'WITH t AS (SELECT 1) SELECT * FROM t',
        'id = 1; SELECT 1', 'id = 1 -- comment', 'id = 1 /* comment */',
        'TRUE UNION (SELECT 1)', 'TRUE LIMIT 1', 'TRUE FROM registered_accounts',
        'id IS DISTINCT FROM NULL FROM registered_accounts',
        "id IS 'DISTINCT' FROM NULL", 'id IS NOT + DISTINCT FROM NULL',
        'EXISTS (DELETE FROM registered_accounts RETURNING id)',
        'id IN (WITH gone AS (UPDATE registered_accounts SET id=1 RETURNING id) SELECT id FROM gone)',
        '(id = 1', 'id = 1)',
    ):
        with test.subTest(source=source), test.assertRaises(ValueError):
            trusted_clause(source)
    trusted_clause("data->>'note' = 'SELECT; -- UPDATE' AND \"set\" IS NULL")

def check_null_safe_comparison_operators_keep_bindings(test):
    for operator in ('IS DISTINCT FROM', 'IS NOT DISTINCT FROM', 'is\nnot distinct\nfrom'):
        with test.subTest(operator=operator):
            clause = trusted_clause(f"email {operator} %s", (None,))
            compiled = select(Account.id).where(clause).compile(dialect=postgresql.dialect())
            test.assertEqual(compiled.params, {'record_arg_0': None})
            test.assertIn(operator, str(compiled))
    trusted_clause("purpose IS DISTINCT FROM 'pool-reserve' AND id IS NOT DISTINCT FROM NULL")


def check_parameter_arity_is_still_checked_before_execution(test):
    for source, parameters in (('id=%s', ()), ('id=%s', (1, 2))):
        with test.subTest(source=source), test.assertRaises(ValueError):
            trusted_clause(source, parameters)
