"""
DatabaseManager.

Source: PDF Listing 15 imports it alongside DatasetExporter
("from .storage import DatasetExporter, DatabaseManager  # The packagers").
The only concrete usage shown in the PDF is bot.py's cleanup (Listing 24):
    await self.db_manager.close()

Assumption (from missing detail): no schema, table names, or persistence
backend is specified anywhere in the PDF. A minimal in-memory stand-in is
provided (no actual database dependency) purely to satisfy the `close()`
contract Listing 24 relies on. Wiring a real database is out of scope of
what the PDF specifies.
"""


class DatabaseManager:
    def __init__(self):
        self._closed = False

    async def close(self):
        self._closed = True
