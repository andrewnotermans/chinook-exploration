# Base de données d'exemple Chinook (`Chinook_Sqlite.sqlite`)

> **Source :** [lerocha/chinook-database](https://github.com/lerocha/chinook-database) (version `v1.4.5`)  
> **Fichier :** [`Chinook_Sqlite.sqlite`](./Chinook_Sqlite.sqlite)

## Présentation

`Chinook` est une base de données relationnelle SQLite représentant un magasin de musique numérique (catalogue d'artistes, d'albums, de pistes, de playlists, ainsi que la gestion des clients, des employés et des factures). Elle est conçue pour l'apprentissage et la pratique du SQL, de `sqlite3`, de `pandas` et de `SQLModel` / `SQLAlchemy` (relations un-à-plusieurs, plusieurs-à-plusieurs et auto-référencées).

### Volumétrie des tables

| Table | Nombre de lignes | Description |
| --- | ---: | --- |
| `Artist` | 275 | Artistes ou groupes de musique |
| `Album` | 347 | Albums rattachés à un artiste (`ArtistId`) |
| `Track` | 3 503 | Pistes audio/vidéo (liées à `Album`, `MediaType` et `Genre`) |
| `MediaType` | 5 | Formats de média (MPEG, AAC, etc.) |
| `Genre` | 25 | Genres musicaux (Rock, Jazz, Metal, etc.) |
| `Playlist` | 18 | Listes de lecture |
| `PlaylistTrack` | 8 715 | Table d'association plusieurs-à-plusieurs entre `Playlist` et `Track` |
| `Customer` | 59 | Clients du magasin, suivis par un employé (`SupportRepId`) |
| `Employee` | 8 | Employés, avec hiérarchie interne (`ReportsTo`) |
| `Invoice` | 412 | Factures émises pour un client (`CustomerId`) |
| `InvoiceLine` | 2 240 | Lignes de détail d'une facture (`InvoiceId`, `TrackId`) |

---

## Modèle relationnel

```mermaid
erDiagram
    Artist ||--o{ Album : "publie (ArtistId)"
    Album ||--o{ Track : "contient (AlbumId)"
    MediaType ||--o{ Track : "type (MediaTypeId)"
    Genre ||--o{ Track : "classe (GenreId)"
    Playlist ||--o{ PlaylistTrack : "inclut (PlaylistId)"
    Track ||--o{ PlaylistTrack : "dans (TrackId)"
    Employee ||--o{ Employee : "supervise (ReportsTo)"
    Employee ||--o{ Customer : "assiste (SupportRepId)"
    Customer ||--o{ Invoice : "passe (CustomerId)"
    Invoice ||--o{ InvoiceLine : "détaille (InvoiceId)"
    Track ||--o{ InvoiceLine : "facturé dans (TrackId)"

    Artist {
        INTEGER ArtistId PK
        NVARCHAR Name
    }

    Album {
        INTEGER AlbumId PK
        NVARCHAR Title
        INTEGER ArtistId FK
    }

    Track {
        INTEGER TrackId PK
        NVARCHAR Name
        INTEGER AlbumId FK
        INTEGER MediaTypeId FK
        INTEGER GenreId FK
        NVARCHAR Composer
        INTEGER Milliseconds
        INTEGER Bytes
        NUMERIC UnitPrice
    }

    MediaType {
        INTEGER MediaTypeId PK
        NVARCHAR Name
    }

    Genre {
        INTEGER GenreId PK
        NVARCHAR Name
    }

    Playlist {
        INTEGER PlaylistId PK
        NVARCHAR Name
    }

    PlaylistTrack {
        INTEGER PlaylistId PK,FK
        INTEGER TrackId PK,FK
    }

    Employee {
        INTEGER EmployeeId PK
        NVARCHAR LastName
        NVARCHAR FirstName
        NVARCHAR Title
        INTEGER ReportsTo FK
        DATETIME BirthDate
        DATETIME HireDate
        NVARCHAR Email
    }

    Customer {
        INTEGER CustomerId PK
        NVARCHAR FirstName
        NVARCHAR LastName
        NVARCHAR Company
        NVARCHAR Country
        NVARCHAR Email
        INTEGER SupportRepId FK
    }

    Invoice {
        INTEGER InvoiceId PK
        INTEGER CustomerId FK
        DATETIME InvoiceDate
        NVARCHAR BillingCountry
        NUMERIC Total
    }

    InvoiceLine {
        INTEGER InvoiceLineId PK
        INTEGER InvoiceId FK
        INTEGER TrackId FK
        NUMERIC UnitPrice
        INTEGER Quantity
    }
```

### Détails des relations clés

- **Catalogue musical :** `Artist` → `Album` (`ArtistId`) → `Track` (`AlbumId`), complété par `Genre` (`GenreId`) et `MediaType` (`MediaTypeId`).
- **Relation plusieurs-à-plusieurs (`N:M`) :** `Playlist` et `Track` sont reliées via la table d'association `PlaylistTrack` (clé primaire composite `(PlaylistId, TrackId)`).
- **Relation auto-référencée :** `Employee.ReportsTo` référence `Employee.EmployeeId` pour modéliser la hiérarchie managériale.
- **Ventes & facturation :** `Employee` → `Customer` (`SupportRepId`) → `Invoice` (`CustomerId`) → `InvoiceLine` (`InvoiceId`, `TrackId`).

---

## Exemple d'utilisation en Python

```python
import sqlite3
import pandas as pd

with sqlite3.connect("Chinook_Sqlite.sqlite") as conn:
    query = """
    SELECT
        ar.Name AS artist,
        COUNT(il.InvoiceLineId) AS tracks_sold,
        ROUND(SUM(il.UnitPrice * il.Quantity), 2) AS revenue
    FROM InvoiceLine il
    INNER JOIN Track t ON t.TrackId = il.TrackId
    INNER JOIN Album al ON al.AlbumId = t.AlbumId
    INNER JOIN Artist ar ON ar.ArtistId = al.ArtistId
    GROUP BY ar.ArtistId, ar.Name
    ORDER BY revenue DESC
    LIMIT 10;
    """
    df = pd.read_sql_query(query, conn)

print(df)
```
