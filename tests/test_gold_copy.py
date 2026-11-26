"""The copied gold modules (status_update/gold/) must stay the same as ris_kpi, apart from the imports.

Compared with RIS_KPI_SRC (a ris_kpi package folder); default: gold/src/ris_kpi of the wfm_new_pc_pipeline folder next
to this one (the code that writes the RIS tables this job starts from). Skipped when not found.
A failure means ris_kpi changed: copy the file again (see status_update/gold/__init__.py).
"""
import os
import re
from pathlib import Path

import pytest

GOLD = Path(__file__).resolve().parents[1] / "status_update" / "gold"
SOURCE = Path(os.getenv("RIS_KPI_SRC") or Path(__file__).resolve().parents[2]
              / "wfm_new_pc_pipeline" / "gold" / "src" / "ris_kpi")
COPIES = {
    "keys.py": "common/keys.py", "db_ids.py": "common/db_ids.py", "status.py": "ris_view/status.py",
    "intermediate_10m.py": "ris_view/intermediate_10m.py", "view_table.py": "ris_view/view_table.py",
    "view_db_ids.py": "ris_view/db_ids.py", "project_master.py": "ris_view/project_master.py",
    "trends_db_ids.py": "ris_trends/db_ids.py", "kpi_metrics.py": "ris_trends/kpi_metrics.py",
    "categories.py": "ris_trends/categories.py", "spark.py": "ris_trends/spark.py",
}


def _body(text):
    """Without the '# Copy of' header line and with the module paths of the imports dropped."""
    lines = [line for line in text.splitlines() if not line.startswith("# Copy of ")]
    return [re.sub(r"^from (ris_kpi|status_update\.gold)\.[\w.]+ import", "from <module> import", line)
            for line in lines]


@pytest.mark.skipif(not SOURCE.is_dir(), reason=f"ris_kpi source not found ({SOURCE}); set RIS_KPI_SRC")
@pytest.mark.parametrize("copy, source", COPIES.items())
def test_copy_matches_ris_kpi(copy, source):
    assert _body((GOLD / copy).read_text(encoding="utf-8")) == _body((SOURCE / source).read_text(encoding="utf-8")), \
        f"status_update/gold/{copy} differs from {SOURCE / source}"
