import sqlite3
from contextlib import closing

import pandas as pd
import pytest

import utils


def test_grouped_summary_and_missing_report() -> None:
    df = pd.DataFrame(
        {
            "genre": ["Rock", "Rock", "Jazz"],
            "sales": [2, None, 4],
            "composer": [None, None, "A. Artist"],
        }
    )

    summary = utils.grouped_summary(df, "genre", "sales").set_index("genre")
    assert summary.loc["Rock", "count"] == 1
    assert summary.loc["Rock", "sum"] == 2
    assert summary.loc["Rock", "median"] == 2
    assert summary.loc["Jazz", "mean"] == 4

    empty_summary = utils.grouped_summary(
        pd.DataFrame(columns=["genre", "sales"]),
        "genre",
        "sales",
    )
    assert empty_summary.empty
    assert empty_summary.columns.tolist() == ["genre", "count", "sum", "mean", "median"]

    report = utils.missing_report(df)
    assert report.index[0] == "composer"
    assert report.loc["composer", "missing_count"] == 2
    assert report.loc["composer", "missing_percent"] == pytest.approx(200 / 3)
    assert (
        utils.missing_report(pd.DataFrame(columns=["empty"])).loc[
            "empty", "missing_percent"
        ]
        == 0
    )

    with pytest.raises(KeyError):
        utils.grouped_summary(df, "unknown", "sales")


def test_enrich_tracks_uses_media_type_not_price() -> None:
    tracks = pd.DataFrame(
        {
            "Milliseconds": [120_000, 180_000, 60_000],
            "MediaTypeName": [
                "MPEG audio file",
                "Protected MPEG-4 video file",
                None,
            ],
            "UnitPrice": [0.99, 0.99, 1.99],
        }
    )

    enriched = utils.enrich_tracks(tracks)

    assert enriched["duration_min"].tolist() == [2.0, 3.0, 1.0]
    assert enriched["media_category"].iloc[:2].tolist() == ["Audio", "Vidéo"]
    assert pd.isna(enriched["media_category"].iloc[2])
    assert "duration_min" not in tracks

    with pytest.raises(KeyError):
        utils.enrich_tracks(pd.DataFrame({"Milliseconds": [60_000]}))


def test_get_playlist_summary_keeps_duplicate_names_and_empty_playlists(
    tmp_path,
) -> None:
    db_path = tmp_path / "playlists.sqlite"
    with closing(sqlite3.connect(db_path)) as conn:
        conn.executescript(
            """
            CREATE TABLE Playlist (PlaylistId INTEGER PRIMARY KEY, Name TEXT);
            CREATE TABLE PlaylistTrack (PlaylistId INTEGER, TrackId INTEGER);
            CREATE TABLE Track (TrackId INTEGER PRIMARY KEY, Milliseconds INTEGER);
            INSERT INTO Playlist VALUES (1, 'Music'), (2, 'Music'), (3, 'Empty');
            INSERT INTO Track VALUES (10, 120000), (11, 180000);
            INSERT INTO PlaylistTrack VALUES (1, 10), (2, 11);
            """
        )

    summary = utils.get_playlist_summary(utils.SQLiteExplorer(db_path))
    assert summary["PlaylistId"].tolist() == [1, 2, 3]
    assert summary["Name"].tolist() == ["Music", "Music", "Empty"]
    assert summary["track_count"].tolist() == [1, 1, 0]
    assert summary["duration_min"].tolist() == [2.0, 3.0, 0.0]


def test_export_tables_to_sqlite_protects_source_and_omits_index(
    tmp_path,
    monkeypatch,
) -> None:
    source_path = tmp_path / "Chinook_Sqlite.sqlite"
    source_path.write_bytes(b"protected")
    monkeypatch.setattr(utils, "DEFAULT_DB_PATH", source_path)

    with pytest.raises(ValueError, match="base source"):
        utils.export_tables_to_sqlite(
            {"summary": pd.DataFrame({"value": [1]})}, source_path
        )
    assert source_path.read_bytes() == b"protected"

    output_path = utils.export_tables_to_sqlite(
        {"summary": pd.DataFrame({"value": [1, 2]})},
        tmp_path / "report.sqlite",
    )
    explorer = utils.SQLiteExplorer(output_path)
    assert explorer.table_info("summary")["name"].tolist() == ["value"]
    assert explorer.query_df("SELECT * FROM summary")["value"].tolist() == [1, 2]
