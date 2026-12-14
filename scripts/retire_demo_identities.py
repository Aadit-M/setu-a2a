import asyncio
import os
import re

import asyncpg
from sqlalchemy.engine import make_url


DEMO_HANDLE = re.compile(r"^(olga|rita|carl|ada|triage|risk|compliance)-[0-9a-f]{4}$")


async def main() -> None:
    url = make_url(os.environ["DATABASE_URL"])
    connection = await asyncpg.connect(
        user=url.username,
        password=url.password,
        host=url.host,
        port=url.port,
        database=url.database,
    )
    try:
        result = await connection.execute(
            """
            UPDATE participants
            SET status = 'inactive'
            WHERE handle ~ $1
               OR id IN (
                   SELECT participant_id
                   FROM humans
                   WHERE email LIKE '%@demo.test'
               )
            """,
            DEMO_HANDLE.pattern,
        )
        print(f"Retired previous demo identities: {result.split()[-1]}")
    finally:
        await connection.close()


if __name__ == "__main__":
    asyncio.run(main())
