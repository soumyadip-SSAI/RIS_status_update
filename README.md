# KPI status update (kpi_status_updation)

A daily job that runs after the main KPI run (`wfm_new_pc_pipeline`). Cases get closed or reopened in the DB after the
gold tables were built, so this job finds the surveys whose defect status changed since the previous DB pull and
rebuilds their gold tables. The results go to one output folder, overwritten on every run.

## Flow

1. **DB pulls** (`DIC_ROOT`, `status_update/dic.py`)
   - The job takes the newest day under `DIC_Staging/year=YYYY/month=MM/day=DD/` that has both
     `udm_defect_reference` and `dlm_defect_case`, and the newest day before it that has both. That is the
     immediately previous pull available, however many days apart.
   - Each table can be one `<table>.parquet` or `.csv` file in the day folder, or part files in a
     `<table>/` sub-folder. Parquet is used first.
2. **Changed UPCs** (`status_update/changes.py`)
   - `udm_defect_reference`, matched on `id`: a new id, a removed id, or a changed `defect_status`.
     The UPC is the row's own `upc`.
   - `dlm_defect_case`, matched on `id`: a new case, a removed case, or a changed `current_status` or
     `defect_reference_id`. The UPC is the case's own `upc`, or the `upc` of its `defect_reference_id` when that is
     empty.
   - Both tables are compared because the silver status comes from `dlm_defect_case.current_status`.
     A case can close while `udm_defect_reference.defect_status` stays the same.
3. **Surveys** (`status_update/surveys.py`)
   - The job collects every upc + phase + cycle in `RIS_INPUT_DIR/ris_view_data.csv` and `ris_trends_data.csv`,
     and keeps the ones whose UPC changed.
   - The zone isn't known, so for each survey it tries every `Silver/Zone=*/`:
     `Zone=<z>/Phase=<p>/Cycle=<c>/UPC=<N_xxxxx_xxxxx_xx>/dlm_kpi_new/`.
4. **Gold, rebuilt fresh for those surveys** (`status_update/calculate.py`), the same way the gold run builds a new
   survey:
   - **Silver tables with status:** `master_roughness_parent`, `master_rutting_parent`, `master_ravelling`,
     `master_pothole` and `master_cracking_as_per_ca` get `defect_reference_id`, `current_status` and `final_status`.
     Their `display_defect_id` is matched to `udm_defect_reference.defect_id`, then to `dlm_defect_case`. Both
     tables come from the latest pull.
   - **`intermediate_10m_data`.**
   - **`ris_view_data`:** counts and affected lengths per status, plus the DB ids. Every row gets a new `id`, and
     `created_at` = `updated_at` = the run time.
   - **`ris_trends_data`:** the same, with new ids and timestamps. It has no status column, so its values match the
     gold run unless the silver data itself changed.
5. **Output** (`OUTPUT_DIR`, `status_update/output.py`): one CSV per table, overwritten on every run.

| File | Contents |
|---|---|
| `master_roughness_parent.csv`, `master_rutting_parent.csv`, `master_ravelling.csv`, `master_pothole.csv`, `master_cracking_as_per_ca.csv` | silver rows of the rebuilt surveys + the 3 status columns |
| `intermediate_10m_data.csv`, `ris_view_data.csv`, `ris_trends_data.csv` | the rebuilt surveys only |
| `changed_upcs.csv` | every UPC with a DB change: counts per kind of change, `in_ris_data`, `recalculated`, the two pull dates |
| `updated_surveys.csv` | each upc + phase + cycle, with its zone and silver folder, or `no silver folder` |

The two reports are written on every run. When nothing was rebuilt (no change, or no matching survey or silver
folder), the previous run's table files are deleted. Only the file names above are deleted, so the folder never holds
an older run's tables next to this run's reports.

The dated folders are used only for `udm_defect_reference` and `dlm_defect_case`: the comparison, and the status of
the latest day. Every other DB table (`master_upc_project`, `master_survey_system`, `survey_data_map`,
`master_defect_type` and `wfm_survey_schedule`) is read from `DIC_Staging/Latest/` only.

## Gold logic

`status_update/gold/` holds a copy of the calculation modules of `wfm_new_pc_pipeline/gold/src/ris_kpi`, the code
that writes the RIS tables this job starts from. Only the imports are changed. That is the
`ris_kpi_golden_new_logic_modular` logic plus its later fixes: the `defect_type_id` names, the empty-table guards and
the optional `master_ravelling`.

When that code changes, copy the file again. `status_update/gold/__init__.py` lists each file's source, and
`tests/test_gold_copy.py` fails while a copy differs from its source. By default it compares with
`../wfm_new_pc_pipeline/gold/src/ris_kpi`; set `RIS_KPI_SRC` to compare with another folder.

## Setup (EC2)

```bash
cd ~                                   # next to wfm_new_pc_pipeline
# copy / clone the kpi_status_updation folder here, then:
cd ~/kpi_status_updation
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
nano .env                              # S3 locations (defaults are the ones below)
```

## Run

```bash
python run.py                                              # compare the two newest pulls, rebuild the changed surveys
python run.py --dry-run                                    # everything calculated and logged, nothing written
python run.py --latest-date 2026-11-26 --previous-date 2026-11-24   # compare these two pulls (e.g. a missed day)
python -m pytest -q tests                                  # tests (in-memory S3, no AWS access needed)
```

Exit code `0` means done, including when nothing changed. Exit code `1` means it failed, and nothing was written:
everything is calculated before the first file is written.

## Settings (`.env`)

The `.env` file holds no credentials: S3 access comes from the EC2 instance role. An environment variable of the same
name wins over the `.env` value. A location can be an S3 URI, or a local folder for testing.

| Setting | Default | Meaning |
|---|---|---|
| `RIS_INPUT_DIR` | `s3://dhms-new-stgae/DHMS/NSV/Gold/Latest_v2` | `ris_view_data.csv` and `ris_trends_data.csv` of the main run |
| `DIC_ROOT` | `s3://dhms-new-stgae/NSV/DHMS/DIC_Staging` | DB export: `year=/month=/day=` folders + `Latest/` |
| `SILVER_ROOT` | `s3://dhms-new-stgae/DHMS/NSV/Silver` | `Zone=*/Phase=*/Cycle=*/UPC=*/` |
| `SILVER_SUBFOLDER` | `dlm_kpi_new` | folder inside the UPC folder (empty means the UPC folder itself) |
| `OUTPUT_DIR` | `s3://dhms-new-stgae/DHMS/NSV/Gold/Latest_v2/status_update` | outputs, overwritten every run |
| `DROP_ROWS_WITHOUT_IDS` | `True` | as in the gold run: drop rows with an empty `upc_id`, `survey_id` or `survey_source_id` |
| `SURVEY_ID_FALLBACK` | `True` | as in the gold run: several `survey_schedule_id`s → picked by `wfm_survey_schedule` |

S3 permissions needed:
- `s3:ListBucket` on the DIC_Staging, Silver and Latest_v2 prefixes
- `s3:GetObject` on the inputs
- `s3:PutObject` and `s3:DeleteObject` on `OUTPUT_DIR`

## Notes

- **Missed days.** The job compares the two newest pulls only. If a run fails or is skipped, the changes of that day
  aren't picked up by the next run. Re-run that day with `--latest-date` / `--previous-date`.
- **Changes that aren't in the RIS tables.** A UPC that changed but isn't in the RIS tables is logged and listed in
  `changed_upcs.csv` with `in_ris_data = False`. Its silver isn't read.
