from contextlib import closing
from pathlib import Path
import sqlite3
DB_PATH = Path("chemin/vers/Chinook_Sqlite.sqlite").resolve()
MS_PER_MINUTE = 60_000.0
AUDIO_UNIT_PRICE = 0.99
READ_ONLY_URI = f"{DB_PATH.as_uri()}?mode=ro"
with closing(sqlite3.connect(READ_ONLY_URI, uri=True)) as conn:
    class SQLiteExplorer:
        def __init__(self, path):
            self.path = path

