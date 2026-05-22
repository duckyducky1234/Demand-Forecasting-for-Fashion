import pandas as pd
from pathlib import Path


def inspect_csv_files(raw_dir: Path) -> dict:
    result = {}

    csv_files = list(raw_dir.glob("*.csv"))

    for file_path in csv_files:
        df = pd.read_csv(file_path)

        result[file_path.name] = {
            "rows": int(df.shape[0]),
            "columns_count": int(df.shape[1]),
            "columns": [
                {
                    "name": col,
                    "dtype": str(df[col].dtype),
                    "missing_values": int(df[col].isna().sum()),
                    "missing_percent": round(float(df[col].isna().mean() * 100), 2),
                    "unique_values": int(df[col].nunique(dropna=True)),
                }
                for col in df.columns
            ],
            "duplicated_rows": int(df.duplicated().sum()),
        }

    return result