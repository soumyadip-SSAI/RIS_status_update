"""Settings of the daily KPI status update, read from the .env file in the kpi_status_updation folder.

An environment variable of the same name wins over the .env value; a key that is missing or empty in both gets the
default below. Every location is an S3 URI (EC2 runs) or a local folder (testing without AWS access).

    RIS_INPUT_DIR          ris_view_data.csv / ris_trends_data.csv written by the gold run (wfm_new_pc_pipeline):
                           their upc + phase + cycle combinations are the surveys that can be updated
    DIC_ROOT               DB export: <DIC_ROOT>/year=YYYY/month=MM/day=DD/<table>.csv|.parquet (one folder per daily
                           pull) and <DIC_ROOT>/Latest/
    SILVER_ROOT            silver tables: <SILVER_ROOT>/Zone=*/Phase=<p>/Cycle=<c>/UPC=<upc>/<SILVER_SUBFOLDER>/
    SILVER_SUBFOLDER       folder inside the UPC folder that holds the silver tables (empty = the UPC folder itself)
    OUTPUT_DIR             every output table, <OUTPUT_DIR>/<table>.csv, overwritten by every run
    DROP_ROWS_WITHOUT_IDS  True: ris_view_data / ris_trends_data rows with an empty upc_id / survey_id /
                           survey_source_id are dropped (logged); False: kept with the empty ids
    SURVEY_ID_FALLBACK     True: several survey_schedule_ids for one upc + phase + cycle -> the one picked by
                           wfm_survey_schedule (same upc; 'Survey Final Approved', else 'Validation in Progress');
                           False: survey_id left empty

AWS credentials are not set here: boto3 finds them itself (the EC2 instance role, or `aws configure` locally).
"""
import os
from dataclasses import dataclass
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT_DIR / ".env"

DEFAULTS = {
    "RIS_INPUT_DIR": "s3://dhms-new-stgae/DHMS/NSV/Gold/Latest_v2",
    "DIC_ROOT": "s3://dhms-new-stgae/NSV/DHMS/DIC_Staging",
    "SILVER_ROOT": "s3://dhms-new-stgae/DHMS/NSV/Silver",
    "SILVER_SUBFOLDER": "dlm_kpi_new",
    "OUTPUT_DIR": "s3://dhms-new-stgae/DHMS/NSV/Gold/Latest_v2/status_update",
    "DROP_ROWS_WITHOUT_IDS": "True",
    "SURVEY_ID_FALLBACK": "True",
}

# --- Tables -------------------------------------------------------------------------------------------------------
# DB tables compared between the two newest daily pulls (changed UPCs) and used for the status
UDM_DEFECT_REFERENCE, DLM_DEFECT_CASE = "udm_defect_reference", "dlm_defect_case"
# DB export folder holding the newest copy of every table (used for a table missing in the dated folder)
DIC_LATEST_FOLDER = "Latest"
# RIS tables read from RIS_INPUT_DIR (only their upc / phase / cycle columns)
RIS_INPUT_TABLES = ["ris_view_data", "ris_trends_data"]

# Silver tables (file names without extension), as in ris_kpi/config.py (gold of wfm_new_pc_pipeline)
ROUGHNESS_TABLES = {"parent": "master_roughness_parent", "ca": "master_roughness_as_per_ca",
                    "child_10m": "master_roughness_child_10m"}
RUTTING_TABLES = {"parent": "master_rutting_parent", "ca": "master_rutting_as_per_ca",
                  "child_10m": "master_rutting_child_10m"}
CRACKING_TABLES = {"ca": "master_cracking_as_per_ca", "child_10m": "master_cracking_10m"}
POTHOLE_TABLE = "master_pothole"
RAVELLING_TABLE = "master_ravelling"
# Silver tables that get defect_reference_id / current_status / final_status, and their
# udm_defect_reference.defect_collection (ris_kpi RisView.STATUS_TABLES)
STATUS_TABLES = {
    ROUGHNESS_TABLES["parent"]: "roughness_parent",
    RUTTING_TABLES["parent"]: "rutting_parent",
    RAVELLING_TABLE: "ravelling_parent",
    POTHOLE_TABLE: "pothole_child_ca",
    CRACKING_TABLES["ca"]: "cracking_child_ca",
}
# Silver column matched to udm_defect_reference.defect_id (ris_kpi RisView.STATUS_KEY)
STATUS_KEY = "display_defect_id"
# Silver tables read only for intermediate_10m_data
INTERMEDIATE_SILVER_TABLES = [ROUGHNESS_TABLES["ca"], ROUGHNESS_TABLES["child_10m"], RUTTING_TABLES["ca"],
                              RUTTING_TABLES["child_10m"], CRACKING_TABLES["child_10m"]]
SILVER_TABLES = list(STATUS_TABLES) + INTERMEDIATE_SILVER_TABLES
# Silver tables a run may lack completely (ris_kpi config.OPTIONAL_SILVER_TABLES): new-format surveys (deliverables
# D1-D4) have no ravelling, so with only such surveys there is no master_ravelling file at all -> an empty table
OPTIONAL_SILVER_TABLES = [RAVELLING_TABLE]
# Rows used for the CA values ('As per CA'); 10m rows with this threshold_name only are dropped ('As per IRC')
CA_THRESHOLD_NAME = "As per CA"
IRC_ONLY_THRESHOLD = "As per IRC"
# Pavement type spellings unified when the silver tables are read
PAVEMENT_TYPE_ALIASES = {"Cement concrete": "Cement Concrete"}

# Output table names (<OUTPUT_DIR>/<name>.csv)
INTERMEDIATE_NAME = "intermediate_10m_data"
RIS_VIEW_NAME = "ris_view_data"
RIS_TRENDS_NAME = "ris_trends_data"
CHANGED_UPCS_NAME = "changed_upcs"            # every UPC with a DB change, and whether it was updated
UPDATED_SURVEYS_NAME = "updated_surveys"      # upc + phase + cycle recalculated, with their silver folder
OUTPUT_TABLES = list(STATUS_TABLES) + [INTERMEDIATE_NAME, RIS_VIEW_NAME, RIS_TRENDS_NAME]


def load_env(path=ENV_FILE):
    """KEY=VALUE lines of the .env file into os.environ (variables already set win; # comments, quotes allowed).
    Returns True when the file exists."""
    path = Path(path)
    if not path.is_file():
        return False
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.split(" #", 1)[0].strip().strip('"').strip("'")
        os.environ.setdefault(key.strip(), value)
    return True


def to_bool(name, value):
    text = str(value).strip().lower()
    if text in ("1", "true", "yes", "y"):
        return True
    if text in ("0", "false", "no", "n"):
        return False
    raise ValueError(f"{name} must be True or False, not {value!r}")


def _location(value):
    """S3 URIs stay text (no trailing '/'); anything else is a local folder, relative to the kpi_status_updation
    folder."""
    value = value.strip()
    if value.startswith("s3://"):
        return value.rstrip("/")
    path = Path(value)
    return path if path.is_absolute() else ROOT_DIR / path


@dataclass(frozen=True)
class Settings:
    ris_input_dir: object
    dic_root: object
    silver_root: object
    silver_subfolder: str
    output_dir: object
    drop_rows_without_ids: bool
    survey_id_fallback: bool

    @classmethod
    def from_env(cls, env_file=ENV_FILE, **overrides):
        """Settings from the environment / .env (overrides: field name -> value, e.g. for tests)."""
        load_env(env_file)
        raw = {key: (os.getenv(key) or "").strip() or default for key, default in DEFAULTS.items()}
        raw["SILVER_SUBFOLDER"] = os.getenv("SILVER_SUBFOLDER", DEFAULTS["SILVER_SUBFOLDER"])  # empty is allowed
        settings = dict(
            ris_input_dir=_location(raw["RIS_INPUT_DIR"]),
            dic_root=_location(raw["DIC_ROOT"]),
            silver_root=_location(raw["SILVER_ROOT"]),
            silver_subfolder=raw["SILVER_SUBFOLDER"].strip("/"),
            output_dir=_location(raw["OUTPUT_DIR"]),
            drop_rows_without_ids=to_bool("DROP_ROWS_WITHOUT_IDS", raw["DROP_ROWS_WITHOUT_IDS"]),
            survey_id_fallback=to_bool("SURVEY_ID_FALLBACK", raw["SURVEY_ID_FALLBACK"]),
        )
        settings.update(overrides)
        return cls(**settings)

    def describe(self):
        return " | ".join(f"{k.upper()}={v}" for k, v in self.__dict__.items())
