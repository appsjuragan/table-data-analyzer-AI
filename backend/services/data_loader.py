import pandas as pd
from sqlalchemy import create_engine
import json

def load_file(file_path: str, filename: str) -> pd.DataFrame:
    ext = filename.split(".")[-1].lower()
    if ext == "csv":
        return pd.read_csv(file_path)
    elif ext == "tsv":
        return pd.read_csv(file_path, sep="\t")
    elif ext in ["xls", "xlsx"]:
        return pd.read_excel(file_path)
    elif ext in ["txt", "flat"]:
        return pd.read_csv(file_path, sep=" ", header=None) # type: ignore
    else:
        raise ValueError(f"Unsupported file extension: {ext}")

def load_db_table(connection_uri: str, table_name: str) -> pd.DataFrame:
    engine = create_engine(connection_uri)
    query = f"SELECT * FROM {table_name}"
    return pd.read_sql(query, engine)
