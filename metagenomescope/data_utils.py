import pandas as pd
from .errors import DataParsingError


def load(fp, dtsv=False, node=True):
    if dtsv:
        sep = "\t"
        ft = "TSV"
    else:
        sep = ","
        ft = "CSV"
    if node:
        index_col = 0
    else:
        index_col = [0, 1]

    df = pd.read_csv(fp, sep=sep, index_col=index_col, dtype=str)
    if len(df.columns) == 0:
        raise DataParsingError(
            f"No columns found in {fp}. Is this really a {ft} file?"
        )
    return df
