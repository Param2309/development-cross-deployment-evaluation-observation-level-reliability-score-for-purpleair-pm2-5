"""Lightweight checks (no model training, no bootstrap). Run: pytest -q tests
Data-dependent tests need PURPLEAIR_DATA_ROOT (layout in data/README.md) and are skipped when it is absent.
The raw-data test additionally needs PURPLEAIR_BARKJOHN_RAW (path to Finaldataset_correcteddatasetwholding_10_26_22.csv)."""
import importlib.util
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from purpleair_reliability import config as cfg
from purpleair_reliability import data as D
from purpleair_reliability.metrics import err_cut

REPO = cfg.REPO
HAVE_DATA = (cfg.DATA_ROOT / cfg.DEV_FILE).exists()
needs_data = pytest.mark.skipif(not HAVE_DATA, reason="PURPLEAIR_DATA_ROOT does not contain the analysis inputs")


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, REPO / path)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m)
    return m


# ---- inputs -------------------------------------------------------------------------------------------------------------------------
REQUIRED = {
    cfg.DEV_FILE: {"date2", "AQSID", "conc", "sensor_index", "pm2.5_cf_1_a", "pm2.5_cf_1_b", "A_B_Avg", "humidity_a", "temp_Celsius"},
    cfg.BARKJOHN_COLLOCATED: {"hr", "city", "id", "RH", "PA", "ref", "monitortype"},
    cfg.BARKJOHN_NEARBY: {"hr", "city", "id", "RH", "PA", "ref", "monitortype"},
    cfg.INDIA_FILE: {"Timestamp", "BAM", "PA_CF1", "PA_RH", "City"},
    cfg.PHOENIX_DIR + "/PA01_durango_pm25pm10.csv": {"datetime", "RH", "PM25a_ATM"},
    cfg.PHOENIX_DIR + "/ref-met_durango_may.csv": {"Date", "PM25"},
    cfg.COORDINATE_PAIR_DIR + "/paired_la2025.csv": {"sensor_id", "monitor_id", "time_utc", "pa_a", "pa_b", "PA", "RH", "ab_ok", "ref"},
    cfg.COORDINATE_PAIR_DIR + "/paired_w2020.csv": {"sensor_id", "monitor_id", "time_utc", "pa_a", "pa_b", "PA", "RH", "ab_ok", "ref"},
    cfg.COORDINATE_PAIR_DIR + "/candidates_la2025.csv": {"monitor_id", "sensor_index", "name", "dist_m"},
    cfg.COORDINATE_PAIR_DIR + "/candidates_w2020.csv": {"monitor_id", "sensor_index", "name", "dist_m"},
}


@needs_data
@pytest.mark.parametrize("rel", sorted(REQUIRED))
def test_required_columns(rel):
    cols = set(pd.read_csv(cfg.DATA_ROOT / rel, nrows=2).columns)
    assert REQUIRED[rel] <= cols, f"{rel}: missing {REQUIRED[rel] - cols}"


@needs_data
def test_development_count_and_keys():
    d = D.load_development()
    assert len(d) == 157_085 and d.site.nunique() == 12 and d.sensor.nunique() == 18
    assert not d.duplicated(["sensor", "t"]).any()
    assert d.Ref.min() >= 1.0 and d.t.notna().all()


@needs_data
@pytest.mark.parametrize("loader,n", [(D.load_barkjohn_collocated, 105_315), (D.load_barkjohn_nearby, None)])
def test_barkjohn_keys_dates_filter(loader, n):
    d = loader()
    assert not d.duplicated(["site", "sensor", "t"]).any()
    assert d.t.notna().all() and d.Ref.min() >= 1.0
    if n:                                                         # 103,257 ambient + 2,058 smoke-labelled collocated (Table 1)
        assert len(d) == n and int((~d.smoke).sum()) == 103_257 and int(d.smoke.sum()) == 2_058


@needs_data
def test_phoenix_india_filters():
    ph, ind = D.load_phoenix(), D.load_india()
    assert len(ph) == 2_085 and ph.Ref.min() >= 1.0 and ph.t.notna().all()
    assert ind.groupby("site").size().to_dict() == {"Bengaluru": 7441, "Delhi": 7504, "Hamirpur": 3639} and ind.Ref.min() >= 1.0


@needs_data
def test_coordinate_pairs_field_mapping():
    rub, nc = D.load_coordinate_pairs()
    assert len(rub) == 1124 and rub.sensor.nunique() == 4 and len(nc) == 453
    assert set(rub.sensor) == {"180081", "1854", "2612", "4748"} and set(nc.sensor) == {"17107"}
    for d in (rub, nc):
        assert (d.dist_m <= 10).all() and not d.duplicated(["sensor", "t"]).any() and d.Ref.min() >= 1.0
        assert np.allclose(d.PA, (d.pa_a + d.pa_b) / 2, atol=1e-9)          # PA is the A/B arithmetic mean of the CF=1 channels
        assert (d.t.dt.minute == 0).all()


@needs_data
def test_paired_files_internal_consistency():
    for f in ["paired_la2025.csv", "paired_w2020.csv"]:
        d = pd.read_csv(cfg.DATA_ROOT / cfg.COORDINATE_PAIR_DIR / f)
        diff = (d.pa_a - d.pa_b).abs(); pct = diff / ((d.pa_a + d.pa_b) / 2).replace(0, np.nan) * 100
        assert (~((diff >= 5) & (pct >= 61)) == d.ab_ok).all()               # recorded A/B flag follows the documented rule
        assert not d.duplicated(["sensor_id", "time_utc"]).any()


# ---- preprocessing --------------------------------------------------------------------------------------------------------------------
def test_barkjohn_build_synthetic(tmp_path):
    m = _load("scripts/preprocessing/build_barkjohn_hourly.py", "bk")
    rows = []
    for variant in range(3):                                                  # three correction variants repeat every key
        rows += [("2019-01-01 00:00:00", "Denver", "PA1", 50, 10, 12, "x"), ("2019-01-01 01:00:00", "Denver", "PA1", 51, 11, 13, "x"),
                 ("2019-10-24 13:00:00", "Atascadero", "A", 50, 20, 22, "x"), ("2020-08-01 00:00:00", "Atascadero", "A", 50, 30, 25, "not_specified"),
                 ("2020-08-02 00:00:00", "Bend_S", "B", 40, 31, 26, "not_specified"), ("2020-08-02 00:00:00", "Happy Camp_S", "H", 40, 32, 27, "not_specified")]
    pd.DataFrame(rows, columns=["hr", "city", "id", "RH", "PA", "ref", "monitortype"]).assign(adj=1.0).to_csv(tmp_path / "raw.csv", index=False)
    raw, u, coll, near = m.build(tmp_path / "raw.csv")
    assert len(raw) == 18 and len(u) == 6 and not u.duplicated(m.KEY).any()
    assert set(coll.city) == {"Denver", "Atascadero", "Happy Camp_S"} and (coll[coll.city == "Atascadero"].hr < "2020").all()
    assert set(near.city) == {"Denver", "Atascadero", "Atascadero_S", "Bend_S"} and "Happy Camp_S" not in set(near.city)


@pytest.mark.skipif(not os.environ.get("PURPLEAIR_BARKJOHN_RAW") or not HAVE_DATA, reason="raw EPA file or archived tables not supplied")
def test_barkjohn_rebuild_matches_archived():
    m = _load("scripts/preprocessing/build_barkjohn_hourly.py", "bk2")
    raw, u, coll, near = m.build(os.environ["PURPLEAIR_BARKJOHN_RAW"])
    assert len(raw) == 1_513_776 and len(u) == 126_148
    for new, rel in [(coll, cfg.BARKJOHN_COLLOCATED), (near, cfg.BARKJOHN_NEARBY)]:
        c = m.compare(new, cfg.DATA_ROOT / rel)
        assert c["same_row_order_and_keys"] and c["monitortype_equal"] and max(c["max_abs_diff"].values()) == 0.0


# ---- retention rule ---------------------------------------------------------------------------------------------------------------------
def test_stable_sort_and_round_rule():
    reading = np.array([1., 2., 3., 4., 5.]); ref = np.array([1., 1., 1., 1., 1.])           # relative errors 0, 1, 2, 3, 4
    tied = np.array([0.5, 0.5, 0.5, 0.5, 0.5])
    # n = 5, keep 0.5: k = round(2.5) = 2 (round half to even); stable sort keeps input order for ties -> first two hours (errors 0 and 1)
    assert err_cut(reading, ref, tied, keep=0.5) == pytest.approx(100 * (1 - 0.5 / 2.0))
    assert err_cut(reading, ref, -reading, keep=0.5) == pytest.approx(100 * (1 - 0.5 / 2.0))  # 5 readings, k=2: best two by score are errors 0 and 1
    assert err_cut(reading, ref, tied, keep=1.0) == pytest.approx(0.0)
    assert float(np.round(np.arange(0.10, 1.0001, 0.05), 2)[8]) == 0.5                      # the Figure 2 grid hits 0.5 exactly


# ---- repository ----------------------------------------------------------------------------------------------------------------------
EXPECTED = ["tables/table1.csv", "tables/table2_summary.csv", "tables/table3.csv", "tables/table4.csv", "tables/table5.csv", "tables/key_claims.csv",
            "tables/figure2_data_panel_c.csv", "figures/figure1.pdf", "figures/figure2.pdf", "figures/figure3.pdf", "figures/figure4.pdf", "verification_matrix.csv"]


@pytest.mark.parametrize("rel", EXPECTED)
def test_result_files_present(rel):
    assert (REPO / "results" / rel).exists()


def test_no_absolute_paths():
    pat = re.compile(r"(/home/|/tmp/|/mnt/|/root/|[A-Za-z]:\\\\|/Users/)")
    bad = []
    for p in REPO.rglob("*"):
        if p.is_file() and p.suffix in {".py", ".md", ".txt", ".yml", ".yaml", ".cff", ".toml", ".sh", ".tex", ".bib", ".csv"} \
                and not any(x in p.parts for x in {"results", ".git", "__pycache__", "tests"}) and p.stat().st_size < 3_000_000:
            t = p.read_text(errors="ignore")
            if pat.search(t):
                bad.append(str(p.relative_to(REPO)))
    assert not bad, f"absolute paths in: {bad}"


# ---- output handling ------------------------------------------------------------------------------------------------------------------
def test_table1_creates_missing_output_directory(tmp_path, monkeypatch):
    """Table 1 must write into a tables directory that does not exist yet (fresh PURPLEAIR_RESULTS)."""
    m = _load("scripts/tables/table1.py", "table1_mod")
    unit = dict(name="X", level="deployment",
                df=pd.DataFrame({"y": [1, 0, 1], "sensor": ["a", "a", "b"], "t": pd.to_datetime(["2020-01-01", "2020-01-02", "2020-01-03"])}))
    target = tmp_path / "absent" / "tables"
    assert not target.exists()
    monkeypatch.setattr(m, "load_external_units", lambda: [unit])
    monkeypatch.setattr(cfg, "TABLES", target)
    m.main()
    out = pd.read_csv(target / "table1.csv")
    assert list(out.unit) == ["X"] and out.n.iloc[0] == 3 and out.start.iloc[0] == "2020-01-01" and out.end.iloc[0] == "2020-01-03"


def test_gzip_outputs_are_byte_deterministic(tmp_path):
    """Two writes with the repository's gzip settings give identical bytes, identical content and a zero header time."""
    import gzip
    import time
    df = pd.DataFrame({"a": np.arange(50) / 7.0, "b": list("xy") * 25})
    (tmp_path / "r1").mkdir(); (tmp_path / "r2").mkdir()                     # same file name in two output folders (gzip stores the name)
    p1, p2 = tmp_path / "r1" / "out.csv.gz", tmp_path / "r2" / "out.csv.gz"
    df.to_csv(p1, index=False, compression=cfg.GZIP)
    time.sleep(1.1)                                                           # a default gzip header time would now differ
    df.to_csv(p2, index=False, compression=cfg.GZIP)
    assert p1.read_bytes() == p2.read_bytes()
    assert int.from_bytes(p1.read_bytes()[4:8], "little") == 0
    assert gzip.open(p1).read() == gzip.open(p2).read()
    pd.testing.assert_frame_equal(pd.read_csv(p1), df)
