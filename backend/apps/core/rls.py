"""Row Level Security: изоляция данных отелей на уровне PostgreSQL.

Каждая таблица с property_id получает политику: строка видна и записывается,
только если property_id совпадает с app.property_id текущего соединения,
либо включён app.rls_bypass (миграции, сиды, платформенная админка).
"""
from contextlib import contextmanager

from django.db import connection
from django.db.migrations.operations.base import Operation


def set_property(property_id: int | None) -> None:
    with connection.cursor() as cur:
        cur.execute(
            "SELECT set_config('app.property_id', %s, false)",
            ["" if property_id is None else str(property_id)],
        )


def set_bypass(enabled: bool) -> None:
    with connection.cursor() as cur:
        cur.execute("SELECT set_config('app.rls_bypass', %s, false)", ["on" if enabled else "off"])


def reset() -> None:
    set_property(None)
    set_bypass(False)


@contextmanager
def bypass():
    """Отключить RLS на время блока. Только для системного кода, не для запросов пользователей."""
    with connection.cursor() as cur:
        cur.execute("SELECT current_setting('app.rls_bypass', true)")
        prev = cur.fetchone()[0] == "on"
    set_bypass(True)
    try:
        yield
    finally:
        set_bypass(prev)


@contextmanager
def as_property(property_id: int):
    with connection.cursor() as cur:
        cur.execute("SELECT current_setting('app.property_id', true)")
        prev = cur.fetchone()[0] or None
    set_property(property_id)
    try:
        yield
    finally:
        set_property(int(prev) if prev else None)


POLICY_SQL = """
ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;
ALTER TABLE {table} FORCE ROW LEVEL SECURITY;
CREATE POLICY property_isolation ON {table}
    USING (
        current_setting('app.rls_bypass', true) = 'on'
        OR property_id = NULLIF(current_setting('app.property_id', true), '')::bigint
    )
    WITH CHECK (
        current_setting('app.rls_bypass', true) = 'on'
        OR property_id = NULLIF(current_setting('app.property_id', true), '')::bigint
    );
"""

DROP_SQL = """
DROP POLICY IF EXISTS property_isolation ON {table};
ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY;
ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;
"""


class EnableRls(Operation):
    """Миграционная операция: включить RLS-политику по property_id для модели."""

    reduces_to_sql = True
    reversible = True

    def __init__(self, model_name: str):
        self.model_name = model_name

    def state_forwards(self, app_label, state):
        pass

    def _table(self, app_label, from_state):
        return from_state.apps.get_model(app_label, self.model_name)._meta.db_table

    def database_forwards(self, app_label, schema_editor, from_state, to_state):
        schema_editor.execute(POLICY_SQL.format(table=schema_editor.quote_name(self._table(app_label, to_state))))

    def database_backwards(self, app_label, schema_editor, from_state, to_state):
        schema_editor.execute(DROP_SQL.format(table=schema_editor.quote_name(self._table(app_label, from_state))))

    def describe(self):
        return f"Enable RLS on {self.model_name}"

    def deconstruct(self):
        return (self.__class__.__name__, [self.model_name], {})
