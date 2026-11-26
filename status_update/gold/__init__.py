"""Calculation modules copied from the gold code of wfm_new_pc_pipeline (gold/src/ris_kpi, commit f071490): the code
that writes the RIS tables this job starts from. Same logic as ris_kpi_golden_new_logic_modular plus its later fixes
(defect_type_id names, empty-table guards, optional master_ravelling).

Keep them in step with that repository (tests/test_gold_copy.py compares them): when its logic changes, copy the file again and change only the imports
(ris_kpi.common.keys / .db_ids -> status_update.gold.keys / .db_ids, ris_kpi.ris_view.loaders -> status_update.gold.frames,
ris_kpi.ris_trends.spark / .kpi_metrics -> status_update.gold.spark / .kpi_metrics).

    keys.py              common/keys.py           view_table.py      ris_view/view_table.py
    db_ids.py            common/db_ids.py         view_db_ids.py     ris_view/db_ids.py
    status.py            ris_view/status.py       project_master.py  ris_view/project_master.py
    intermediate_10m.py  ris_view/intermediate_10m.py
    kpi_metrics.py       ris_trends/kpi_metrics.py   trends_db_ids.py  ris_trends/db_ids.py
    categories.py        ris_trends/categories.py    spark.py          ris_trends/spark.py
    frames.py            SURVEY / num of ris_view/loaders.py
    trends_table.py      FINAL_COLUMNS / combine of ris_trends/pipeline.py, load_parent / filter_project_upcs of
                         ris_trends/loaders.py
"""
