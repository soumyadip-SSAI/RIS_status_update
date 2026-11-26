# Parts of wfm_new_pc_pipeline/gold/src/ris_kpi/ris_trends/pipeline.py (FINAL_COLUMNS, combine) and
# ris_trends/loaders.py (keep_pavement_types = load_parent without the file reading, filter_project_upcs), commit f071490.
"""ris_trends_data rows: pavement filter, UPC filter, KPIs + categories joined, output columns."""
import logging

from status_update.gold.keys import upc_slash
from status_update.gold.kpi_metrics import GRAIN

log = logging.getLogger(__name__)

KEEP_PAVEMENT_TYPES = ["Asphalt", "Cement Concrete", "Hybrid"]

FINAL_COLUMNS = [
    "id", "upc", "upc_id", "phase", "cycle", "pavement_type", "survey_id", "survey_source_id", "defect_detected_on",
    "pci_value", "roughness_average_mm_km", "average_rutting_depth_mm",
    "roughness_ca_category", "roughness_ca_threshold", "lane_length_roughness_ca",
    "roughness_irc_category", "roughness_irc_threshold", "lane_length_roughness_irc",
    "rutting_ca_category", "rutting_ca_threshold", "lane_length_rutting_ca",
    "rutting_irc_category", "rutting_irc_threshold", "lane_length_rutting_irc",
]


def keep_pavement_types(df, name, keep_pavement_types=KEEP_PAVEMENT_TYPES):
    keep = df["pavement_type"].isin(keep_pavement_types).fillna(False).astype(bool)
    if (~keep).any():
        dropped = df[~keep].assign(pavement_type=df.loc[~keep, "pavement_type"].fillna("(empty)"))
        log.warning("%s: %s rows dropped, pavement_type not in %s — these surveys get no ris_trends rows:\n%s",
                    name, f"{int((~keep).sum()):,}", keep_pavement_types,
                    dropped.groupby(["upc", "phase", "cycle", "pavement_type"], dropna=False).size()
                    .rename("rows").reset_index().to_string(index=False))
    kept = df[keep].reset_index(drop=True)
    log.info("%s: %s of %s rows kept (pavement_type in %s) | threshold_name %s", name, f"{len(kept):,}",
             f"{len(df):,}", keep_pavement_types, kept["threshold_name"].value_counts(dropna=False).to_dict())
    return kept


def filter_project_upcs(tables, master_upc_project):
    """Rows of UPCs in master_upc_project only (every table)."""
    valid = set(upc_slash(master_upc_project["upc"].dropna().astype(str).str.strip()))
    out = {}
    for name, df in tables.items():
        keep = df["upc"].isin(valid).fillna(False).astype(bool)
        if (~keep).any():
            log.info("%s: dropped %s rows of UPC(s) not in master_upc_project: %s", name, int((~keep).sum()),
                     sorted(df.loc[~keep, "upc"].dropna().unique()))
        out[name] = df[keep].reset_index(drop=True)
    return out


def combine(kpis, categories):
    """KPIs repeated on the 3 category rows of their grain (outer join: nothing is lost). row_rank only sorts."""
    df = kpis.merge(categories, on=GRAIN, how="outer")
    df = df.sort_values(GRAIN + ["row_rank"]).rename(columns={"detected_on": "defect_detected_on"})
    return df.drop(columns="row_rank").reset_index(drop=True)
