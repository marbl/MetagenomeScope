import pandas as pd
from .errors import DataParsingError


def load(fp, dtsv=False, node=True):
    if dtsv:
        sep = "\t"
    else:
        sep = ","
    if node:
        index_col = 0
    else:
        index_col = [0, 1]

    df = pd.read_csv(fp, sep=sep, index_col=index_col, dtype=str)
    return df
