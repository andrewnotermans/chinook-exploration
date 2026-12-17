

from utils import SQLiteExplorer, missing_report


def main() -> None:
    """Affiche le schéma et les valeurs manquantes des tables demandées."""
    explorer = SQLiteExplorer()

    tables = explorer.list_tables()
    print(f"Tables de la base ({len(tables)}) :")
    for table_name in tables:
        print(f"- {table_name}") 

    for table_name in ("Track", "Invoice"):
        print(f"\nColonnes de {table_name} :")
        print(explorer.table_info(table_name).to_string(index=False))

    for table_name, query in (
        ("Track", "SELECT * FROM Track"),
        ("Customer", "SELECT * FROM Customer"),
    ):
        report = missing_report(explorer.query_df(query))
        report = report.loc[report["missing_count"] > 0]
        print(f"\nColonnes avec des valeurs NULL dans {table_name} :")
        if report.empty:
            print("Aucune valeur NULL.")
        else:
            print(report.to_string())



    

if __name__ == "__main__":
    main()
