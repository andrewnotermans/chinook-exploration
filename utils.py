"""Outils de connexion en lecture seule à la base Chinook."""

import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "Chinook_Sqlite.sqlite"
MS_PER_MINUTE = 60_000.0
AUDIO_UNIT_PRICE = 0.99


class SQLiteExplorer:
    """Explore une base SQLite sans pouvoir modifier ses données."""

    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH) -> None:
        """Vérifie le fichier et prépare son URI d'accès en lecture seule."""
        self.db_path = Path(db_path).expanduser().resolve()
        if not self.db_path.is_file():
            raise FileNotFoundError(f"Base SQLite introuvable : {self.db_path}")
        self.read_only_uri = f"{self.db_path.as_uri()}?mode=ro"

    def list_tables(self) -> list[str]:
        """Renvoie les tables utilisateur, sans les tables internes SQLite."""
        with closing(sqlite3.connect(self.read_only_uri, uri=True)) as conn:
            rows = conn.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table' AND name NOT GLOB 'sqlite_*'
                ORDER BY name
                """
            ).fetchall()
        return [str(row[0]) for row in rows]

    def table_info(self, table_name: str) -> pd.DataFrame:
        """Renvoie le schéma d'une table autorisée de la base."""
        if table_name not in self.list_tables():
            raise ValueError(f"Table inconnue : {table_name}")

        escaped_name = table_name.replace('"', '""')
        with closing(sqlite3.connect(self.read_only_uri, uri=True)) as conn:
            return pd.read_sql_query(
                f'PRAGMA table_info("{escaped_name}")',
                conn,
            )

    def query_df(
        self,
        query: str,
        params: tuple[object, ...] | dict[str, object] | None = None,
    ) -> pd.DataFrame:
        """Exécute une requête SQL paramétrée et renvoie ses résultats."""
        with closing(sqlite3.connect(self.read_only_uri, uri=True)) as conn:
            return pd.read_sql_query(query, conn, params=params)


def grouped_summary(
    df: pd.DataFrame,
    group_col: str,
    target_col: str,
) -> pd.DataFrame:
    """Calcule count, sum, mean et median pour chaque groupe."""
    return (
        df.groupby(group_col)[target_col]
        .agg(count="count", sum="sum", mean="mean", median="median",min="min", max="max")
        .reset_index()
    )


def missing_report(df: pd.DataFrame) -> pd.DataFrame:
    """Compte les valeurs manquantes et leur pourcentage par colonne."""
    missing_count = df.isna().sum()
    missing_percent = (
        missing_count.div(len(df)).mul(100) if len(df) else missing_count.astype(float)
    )
    return pd.DataFrame(
        {
            "missing_count": missing_count,
            "missing_percent": missing_percent,
        }
    ).sort_values("missing_count", ascending=False, kind="stable")

@staticmethod
def enrich_tracks(df_tracks: pd.DataFrame) -> pd.DataFrame:
    """Ajoute la durée en minutes et la catégorie audio/vidéo aux pistes."""
    media_type_col = next(
        (column for column in ("MediaType", "MediaTypeName") if column in df_tracks),
        None,
    )
    if media_type_col is None:
        raise KeyError("MediaType")

    enriched = df_tracks.copy()
    enriched["duration_min"] = enriched["Milliseconds"] / MS_PER_MINUTE

    media_type = enriched[media_type_col].astype("string")
    is_video = media_type.str.contains("video", case=False, na=False)
    media_category = pd.Series(pd.NA, index=enriched.index, dtype="string")
    media_category.loc[media_type.notna()] = "Audio"
    media_category.loc[is_video] = "Vidéo"
    enriched["media_category"] = media_category
    return enriched

@staticmethod
def get_playlist_summary(explorer: "SQLiteExplorer") -> pd.DataFrame:
    """Compte les pistes et calcule leur durée par playlist, y compris les vides."""
    return explorer.query_df(
        """
        SELECT
            p.PlaylistId,
            p.Name,
            COUNT(pt.TrackId) AS track_count,
            COALESCE(SUM(t.Milliseconds) / 60000.0, 0.0) AS duration_min
        FROM Playlist AS p
        LEFT JOIN PlaylistTrack AS pt ON pt.PlaylistId = p.PlaylistId
        LEFT JOIN Track AS t ON t.TrackId = pt.TrackId
        GROUP BY p.PlaylistId, p.Name
        ORDER BY p.PlaylistId
        """
    )

@staticmethod
def export_tables_to_sqlite(
    tables: dict[str, pd.DataFrame],
    output_path: Path | str,
) -> Path:
    """Écrit des DataFrame dans une base SQLite sans écraser la base source."""
    path = Path(output_path).expanduser().resolve()
    protected_path = DEFAULT_DB_PATH.resolve()
    if path == protected_path or (
        path.exists() and protected_path.exists() and path.samefile(protected_path)
    ):
        raise ValueError(f"Refus d'écraser la base source : {protected_path}")

    with closing(sqlite3.connect(path)) as conn:
        for table_name, df in tables.items():
            df.to_sql(table_name, conn, if_exists="replace", index=False)
    return path
