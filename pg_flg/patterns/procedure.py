from pg_flg.pattern import Pattern


def run(context) -> None:
    with context.connect() as conn:
        conn.execute(
            "CREATE OR REPLACE FUNCTION flg_increment(integer) RETURNS integer "
            "LANGUAGE plpgsql AS $$ BEGIN RETURN $1 + 1; END $$"
        )
        conn.execute("SELECT flg_increment(41)")
        conn.commit()


PATTERN = Pattern("stored-procedure", 2, run)

