import zipfile
from pathlib import Path

from lab import fars


def _write_fars_zip(path: Path, year: int, tables: dict[str, str]) -> Path:
    with zipfile.ZipFile(path, "w") as z:
        for name, csv_text in tables.items():
            z.writestr(f"FARS{year}NationalCSV/{name}", csv_text)
    return path


def test_causes_by_state_handles_pre_and_post_2020_schemas(tmp_path, monkeypatch):
    z2016 = _write_fars_zip(
        tmp_path / "2016.zip",
        2016,
        {
            "accident.csv": "STATE,ST_CASE,FATALS\n48,1,2\n48,2,1\n",
            "vehicle.csv": "ST_CASE,SPEEDREL\n1,3\n2,0\n",
            "distract.csv": "ST_CASE,MDRDSTRD\n1,6\n2,96\n",
            "MIDRVACC.CSV": (
                "ST_CASE,A1,A2,A3,A4,A5,A6,A7,A8,A9,A10\n"
                "1,10,10,10,10,10,0,0,0,0,0\n"
                "2,0,0,0,0,0,0,0,0,0,0\n"
            ),
            "person.csv": (
                "STATE,INJ_SEV,PER_TYP,BODY_TYP,REST_USE\n"
                "48,4,1,4,7\n"
                "48,4,2,4,0\n"  # pre-2017 Not Applicable, merged into code 20 from 2017
                "48,4,2,4,3\n"
                "48,4,1,80,7\n"  # motorcycle, excluded from passenger vehicles
                "48,4,1,4,99\n"  # unknown belt use, excluded from pv_known
            ),
        },
    )
    z2023 = _write_fars_zip(
        tmp_path / "2023.zip",
        2023,
        {
            "accident.csv": "STATE,ST_CASE,FATALS\n48,10,1\n6,20,3\n",
            "vehicle.csv": "ST_CASE,SPEEDREL\n10,0\n20,4\n",
            "distract.csv": "ST_CASE,DRDISTRACT\n10,16\n20,92\n",
            "MIDRVACC.CSV": (
                "ST_CASE,A1,A2,A3,A4,A5,A6,A7,A8,A9,A10\n"
                "10,12,12,12,12,12,12,12,12,12,12\n"
                "20,0,0,0,0,0,0,0,0,0,0\n"
            ),
            "person.csv": ("STATE,INJ_SEV,PER_TYP,BODY_TYP,REST_USE\n48,4,1,14,20\n6,4,1,4,3\n"),
        },
    )
    zips = {2016: z2016, 2023: z2023}
    monkeypatch.setattr(fars, "fetch", lambda url, rel: zips[int(rel.split("FARS")[1][:4])])

    df = fars.causes_by_state([2016, 2023]).set_index(["year", "state_fips"])

    tx16 = df.loc[(2016, 48)]
    assert tx16["deaths"] == 3
    assert tx16["alcohol"] == 1.0  # 2 fatals * 5/10 imputations >= 8
    assert tx16["speeding"] == 2
    assert tx16["distraction"] == 2
    assert tx16["phone"] == 2
    assert tx16["unbuckled"] == 2
    assert tx16["pv_known"] == 3

    tx23 = df.loc[(2023, 48)]
    assert tx23["alcohol"] == 1.0
    assert tx23["distraction"] == 0  # code 16 (no driver present) excluded
    assert tx23["phone"] == 0
    assert tx23["unbuckled"] == 1
    assert tx23["pv_known"] == 1

    ca23 = df.loc[(2023, 6)]
    assert ca23["speeding"] == 3
    assert ca23["distraction"] == 3  # code 92 (distracted, details unknown) included
    assert ca23["phone"] == 0
    assert ca23["unbuckled"] == 0
    assert ca23["pv_known"] == 1
