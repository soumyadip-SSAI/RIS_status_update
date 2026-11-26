# Part of wfm_new_pc_pipeline/gold/src/ris_kpi/ris_view/loaders.py (commit f071490): SURVEY and num only.
"""Survey columns and number parsing shared by the RIS view calculations."""
import pandas as pd

# One survey; every table is joined / grouped within it (date column 'detected_on' in memory)
SURVEY = ["upc", "zone", "phase", "cycle", "source_system", "detected_on"]


def num(series):
    """Numbers as float64 (NaN for empty / invalid), whatever the source dtype (text / string / object)."""
    return pd.to_numeric(series, errors="coerce").astype("float64")
