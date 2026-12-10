import json
import t12map
from pathlib import Path

ROOT = Path(t12map.__file__).parent


def test_harbor_ties():
    mapped, review, noi, rep = t12map.run(ROOT / "inputs/Harbor_Aug26_GL.csv", "harbor.json")
    assert not review and abs(noi - rep["amount"]) < 0.01


def test_wrong_mapping_breaks_the_tie_out(tmp_path, monkeypatch):
    # Map the roof replacement as repairs (an easy mistake) and the run must fail by exactly its amount.
    op = json.loads((ROOT / "operators/harbor.json").read_text())
    op["by_code"]["8100"] = "Repairs & Maintenance"
    (tmp_path / "operators").mkdir()
    (tmp_path / "operators/bad.json").write_text(json.dumps(op))
    monkeypatch.setattr(t12map, "ROOT", tmp_path)
    _, _, noi, rep = t12map.run(ROOT / "inputs/Harbor_Aug26_GL.csv", "bad.json")
    assert round(rep["amount"] - noi, 2) == 64000.00


def test_unknown_line_goes_to_review_not_into_numbers():
    mapped, review, _, _ = t12map.run(ROOT / "inputs/Larkspur_Owner_Report_Aug.txt", "larkspur.json")
    assert [r["label"] for r in review] == ["Marketing"]
    assert all(m["label"] != "Marketing" for m in mapped)


def test_every_number_keeps_its_source():
    for path, op in [("inputs/Harbor_Aug26_GL.csv", "harbor.json"), ("inputs/Larkspur_Owner_Report_Aug.txt", "larkspur.json")]:
        mapped, review, _, _ = t12map.run(ROOT / path, op)
        assert all(":" in m["source"] for m in mapped + review)
