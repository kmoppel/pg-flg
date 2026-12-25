import random

from pg_flg.pattern import Pattern


def run(context) -> None:
    value = random.randint(1, context.scale * 100)
    with context.connect() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS flg_parent (id integer PRIMARY KEY)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS flg_child "
            "(id integer PRIMARY KEY, parent_id integer REFERENCES flg_parent(id))"
        )
        conn.execute(
            "INSERT INTO flg_parent (id) VALUES (%s) ON CONFLICT DO NOTHING", (value,)
        )
        conn.execute(
            "INSERT INTO flg_child (id, parent_id) VALUES (%s, %s) "
            "ON CONFLICT DO NOTHING",
            (value, value),
        )
        conn.execute(
            "SELECT c.* FROM flg_child c JOIN flg_parent p ON p.id = c.parent_id "
            "WHERE c.parent_id = %s",
            (value,),
        )
        conn.commit()


PATTERN = Pattern("unindexed-foreign-key", 2, run)

