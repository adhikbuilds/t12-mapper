"""Map operator reports onto one chart of accounts, with every number traced to its source.

Order of trust: the operator's own mapping (set once at onboarding) -> shared rules -> review queue.
Nothing unmapped is guessed into the numbers. The run fails unless the mapped NOI ties to the
NOI the operator reported, so a wrong mapping can't pass quietly.
"""
import csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).parent
COA = json.loads((ROOT / "coa.json").read_text())
RULES = [(re.compile(p, re.I), acct) for p, acct in json.loads((ROOT / "rules.json").read_text())]
SECTION = {a: s for s, accts in COA.items() for a in accts}


def read_gl_csv(path):
    with open(path) as f:
        for i, row in enumerate(csv.DictReader(f), start=2):
            yield {"code": row["account"], "label": row["description"], "amount": float(row["aug_2026"]),
                   "source": f"{path.name}:row {i}"}


NUM = re.compile(r"^(?P<label>[A-Za-z][^.]*?)\s*\.{2,}\s*(?P<amt>\(?[\d,]+\)?)\s*$")


def read_owner_report(path):
    page = 1
    for i, line in enumerate(path.read_text().splitlines(), start=1):
        if m := re.match(r"page (\d+)", line.strip()):
            page = int(m[1]); continue
        if m := NUM.match(line.strip()):
            raw = m["amt"]
            amt = float(raw.strip("()").replace(",", "")) * (-1 if raw.startswith("(") else 1)
            yield {"code": "", "label": m["label"].strip(), "amount": amt, "source": f"{path.name}:page {page}, line {i}"}


def is_noi(label):
    return re.search(r"net operating income", label, re.I) is not None


def map_line(line, operator):
    if (acct := operator["by_code"].get(line["code"])):
        return acct, "operator mapping"
    for rx, acct in RULES:
        if rx.search(line["label"]):
            return acct, f"rule /{rx.pattern}/"
    return None, None


def run(path, operator_file):
    operator = json.loads((ROOT / "operators" / operator_file).read_text())
    lines = list(read_gl_csv(path) if path.suffix == ".csv" else read_owner_report(path))
    mapped, review, reported_noi = [], [], None
    for ln in lines:
        if is_noi(ln["label"]):
            reported_noi = ln; continue
        acct, why = map_line(ln, operator)
        (mapped if acct else review).append({**ln, "account": acct, "why": why})
    noi = sum(m["amount"] for m in mapped if SECTION[m["account"]] in ("revenue", "opex"))
    noi += sum(r["amount"] for r in review)  # unmapped lines still count, so the tie-out can't hide them
    return mapped, review, noi, reported_noi


def report(path, operator_file):
    mapped, review, noi, rep = run(path, operator_file)
    print(f"\n== {path.name}")
    for m in mapped:
        print(f"  {m['account']:<26} {m['amount']:>12,.2f}   <- {m['label']!r} ({m['source']}; {m['why']})")
    for r in review:
        print(f"  REVIEW {'':<19} {r['amount']:>12,.2f}   <- {r['label']!r} ({r['source']}): no mapping, needs a person")
    diff = noi - rep["amount"]
    status = "TIES" if abs(diff) < 0.01 and not review else "DOES NOT TIE" if abs(diff) >= 0.01 else "TIES, but has lines to review"
    print(f"  NOI mapped {noi:,.2f} vs reported {rep['amount']:,.2f} ({rep['source']}): {status}" + (f", off by {diff:,.2f}" if abs(diff) >= 0.01 else ""))
    return abs(diff) < 0.01 and not review


if __name__ == "__main__":
    ok = report(ROOT / "inputs/Harbor_Aug26_GL.csv", "harbor.json")
    ok &= report(ROOT / "inputs/Larkspur_Owner_Report_Aug.txt", "larkspur.json")
    sys.exit(0 if ok else 1)
