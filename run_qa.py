"""Runs the 8 calculators over fake_month.json and writes QA_table.md.

Every "Expected" value below was worked out by hand from the data in
fake_month.json (the working is written up in QA_table.md). "Actual" is what
the calculators return. The calculators themselves live in ../module1 (override
with the CALC_DIR environment variable).

Run:  python run_qa.py
"""
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(os.environ.get("CALC_DIR", HERE.parent / "module1"))))

from after_hours import after_hours                  # noqa: E402
from before_after import before_after                # noqa: E402
from delivery_summary import delivery_summary        # noqa: E402
from journey_table import journey_table              # noqa: E402
from month_messages import month_messages            # noqa: E402
from patient_state import patient_state              # noqa: E402
from pick_condition import pick_condition            # noqa: E402
from retest_due import retest_due                    # noqa: E402

DATA = json.loads((HERE / "fake_month.json").read_text(encoding="utf-8"))
TODAY, NOW, MONTH = DATA["today"], DATA["now"], DATA["month"]

# --------------------------------------------------------------------------
# Data preparation: the calculators work on clean input, so this layer is
# where test numbers, shared numbers and repeated reports are handled.
# --------------------------------------------------------------------------
TEST_PREFIX = "919999"


def is_test_number(phone):
    return re.sub(r"\D", "", phone or "").startswith(TEST_PREFIX)


PATIENTS = {p["patient"]: p for p in DATA["patients"]}      # one record per person (id), not per phone
REAL = {pid for pid, p in PATIENTS.items() if not is_test_number(p["phone"])}
REPORT_OWNER = {r["report_id"]: r["patient"] for r in DATA["reports"]}


def real_messages():
    return [m for m in DATA["messages"] if m["patient"] in REAL]


def msgs_of(pid):
    return [m["at"] for m in DATA["messages"] if m["patient"] == pid]


def at(pid, day):
    return next(m["at"] for m in DATA["messages"] if m["patient"] == pid and day in m["at"])


def messages_of(*pids):
    return [m for m in DATA["messages"] if m["patient"] in pids]


def reports_of(*pids):
    return [{k: r[k] for k in ("patient", "report_at", "tests")}
            for r in DATA["reports"] if r["patient"] in pids]


def real_reports():
    return reports_of(*REAL)


def journey_patients(*pids):
    return [{"patient": pid, "first_report": PATIENTS[pid]["first_report"], "messages": msgs_of(pid)}
            for pid in pids]


def number(value):
    match = re.search(r"\d+(?:\.\d+)?", str(value))
    return float(match.group()) if match else None


def pairs_for(group, only=None):
    """[first value, latest value] per patient with 2+ different reports of a test.

    A report id seen twice is one report (a re-send is not a retest), and each
    person is keyed by patient id, never by phone number.
    """
    values, seen = {}, set()
    for r in sorted(DATA["reports"], key=lambda r: r["report_at"]):
        if r["patient"] not in REAL or r["report_id"] in seen:
            continue
        seen.add(r["report_id"])
        n = number(r["values"].get(group))
        if n is not None:
            values.setdefault(r["patient"], []).append(n)
    return [[v[0], v[-1]] for pid, v in values.items()
            if len(v) >= 2 and (only is None or pid in only)]


def latest_values(pid):
    mine = sorted((r for r in DATA["reports"] if r["patient"] == pid), key=lambda r: r["report_at"])
    return mine[-1]["values"]


def condition(pid):
    return pick_condition(latest_values(pid), PATIENTS[pid]["sex"])


def state(pid):
    return patient_state(PATIENTS[pid]["first_report"], msgs_of(pid), TODAY)


def real_report_ids():
    return [rid for rid in DATA["report_ids"] if REPORT_OWNER[rid] in REAL]


def delivery_for(ids):
    wanted = set(ids)
    rows = []
    for row in DATA["delivery_rows"]:
        m = re.match(r"^(?:blood|lab)_report_(.+)\.pdf$", row["file_name"])
        if m and m.group(1) in wanted:
            rows.append(row)
    return delivery_summary(ids, rows)


def due(reports):
    return retest_due(reports, DATA["intervals"], TODAY)


def due_summary(reports):
    result = due(reports)
    return {k: result[k] for k in ("patients_due_by_month", "next_4_weeks")}


N = None
NOT_ON_WA = {"count": 1, "meaning": "number not on WhatsApp"}

# --------------------------------------------------------------------------
# QA cases: (test case, input description, expected by hand, function giving actual)
# --------------------------------------------------------------------------
CASES = [
    # ---- after_hours ----
    ("after_hours: Sunday evening",
     "message Sun 29 Nov, 18:10 (P24); Sunday hours 07:00-17:00",
     {"after_hours": True}, lambda: after_hours(at("P24", "11-29"), DATA["hours"])),
    ("after_hours: exactly at closing time",
     "message Mon 23 Nov, 22:00 (P23); Monday closes 22:00",
     {"after_hours": True}, lambda: after_hours(at("P23", "11-23"), DATA["hours"])),
    ("after_hours: one minute before opening",
     "message Sat 14 Nov, 06:59 (P22); Saturday opens 07:00",
     {"after_hours": True}, lambda: after_hours(at("P22", "11-14"), DATA["hours"])),
    ("after_hours: late weekday evening",
     "message Fri 20 Nov, 22:40 (P21)",
     {"after_hours": True}, lambda: after_hours(at("P21", "11-20"), DATA["hours"])),
    ("after_hours: UTC timestamp",
     "message 2026-11-16T16:45:00Z (P20) = Mon 22:15 India time",
     {"after_hours": True}, lambda: after_hours(at("P20", "11-16"), DATA["hours"])),
    ("after_hours: count over all messages",
     "all 99 non-test messages (Oct + Nov); the test number's 23:40 message is left out",
     {"after_hours_messages": 5},
     lambda: {"after_hours_messages": sum(after_hours(m["at"], DATA["hours"])["after_hours"]
                                          for m in real_messages())}),

    # ---- month_messages ----
    ("month_messages: whole November",
     "all non-test messages, month 2026-11, today 2026-11-30",
     {"messages": 58, "kept_talking": 22, "hours": 1.0, "brought_back": 2,
      "same_days_last_month": 40, "change_pct": 45},
     lambda: month_messages(real_messages(), MONTH, TODAY)),
    ("month_messages: 31 Oct is not a 'same day'",
     "P05 messages: 7 Oct, 19 Oct, 31 Oct, 12 Nov, 23 Nov; today 30 Nov",
     {"messages": 2, "kept_talking": 1, "hours": 0.0, "brought_back": 0,
      "same_days_last_month": 2, "change_pct": 0},
     lambda: month_messages(messages_of("P05"), MONTH, TODAY)),
    ("month_messages: back after 20 quiet days",
     "P16 messages: 5 Oct, 13 Oct, 2 Nov, 3 Nov",
     {"messages": 2, "kept_talking": 1, "hours": 0.0, "brought_back": 1,
      "same_days_last_month": 2, "change_pct": 0},
     lambda: month_messages(messages_of("P16"), MONTH, TODAY)),
    ("month_messages: back after exactly 14 days",
     "P29 messages: 27 Oct, 10 Nov, 12 Nov",
     {"messages": 2, "kept_talking": 1, "hours": 0.0, "brought_back": 1,
      "same_days_last_month": 1, "change_pct": 100},
     lambda: month_messages(messages_of("P29"), MONTH, TODAY)),
    ("month_messages: patient who never replies",
     "P17 has no messages",
     {"messages": 0, "kept_talking": 0, "hours": 0.0, "brought_back": 0,
      "same_days_last_month": 0, "change_pct": N},
     lambda: month_messages(messages_of("P17"), MONTH, TODAY)),

    # ---- patient_state ----
    ("patient_state: back after 20 quiet days",
     "P16: first report 5 Oct; messages 5 Oct, 13 Oct, 2 Nov, 3 Nov",
     "Brought back", lambda: state("P16")),
    ("patient_state: back after exactly 14 days",
     "P29: first report 27 Oct; messages 27 Oct, 10 Nov, 12 Nov",
     "Brought back", lambda: state("P29")),
    ("patient_state: 13-day gap is not a comeback",
     "P26: first report 14 Oct; messages 15 Oct, 27 Oct, 8 Nov, 21 Nov (last one 9 days ago)",
     "Going quiet", lambda: state("P26")),
    ("patient_state: never replies",
     "P17: first report 8 Oct; no messages",
     "Silent", lambda: state("P17")),
    ("patient_state: report too old",
     "P19: first report 20 Aug (102 days ago); no messages",
     "Not in a journey", lambda: state("P19")),
    ("patient_state: every non-test patient",
     "29 non-test patients, today 30 Nov",
     {"Still talking": 7, "Going quiet": 7, "Silent": 4, "Brought back": 2, "New": 7,
      "Not in a journey": 2},
     lambda: dict(Counter(state(pid) for pid in sorted(REAL)))),

    # ---- journey_table ----
    ("journey_table: November cohort",
     "7 patients first reported in Nov (P13, P14, P20-P24); now 30 Nov 12:00",
     {"rows": [{"month": "2026-11", "started": 7,
                "weeks": [100, 33, 0, 0, N, N, N, N, N, N, N, N], "running": [1, 2, 3, 4]}]},
     lambda: journey_table(journey_patients("P13", "P14", "P20", "P21", "P22", "P23", "P24"), NOW)),
    ("journey_table: comeback + never replies",
     "P16 (messages 5 Oct, 13 Oct, 2 Nov, 3 Nov) and P17 (none); now 30 Nov 12:00",
     {"rows": [{"month": "2026-10", "started": 2,
                "weeks": [50, 50, 0, 0, 50, 0, 0, 0, 0, N, N, N], "running": [8, 9]}]},
     lambda: journey_table(journey_patients("P16", "P17"), NOW)),
    ("journey_table: family number",
     "P13 Sunita Sharma and P14 Anjali Sharma, same phone, both first reported 3 Nov",
     {"rows": [{"month": "2026-11", "started": 2,
                "weeks": [100, 0, 0, 0, N, N, N, N, N, N, N, N], "running": [4]}]},
     lambda: journey_table(journey_patients("P13", "P14"), NOW)),

    # ---- retest_due ----
    ("retest_due: all non-test reports",
     "42 non-test report rows (R3010 appears twice, so 41 reports) from 29 patients, today 30 Nov",
     {"patients_due_by_month": {"2026-10": 2, "2026-11": 2, "2026-12": 11, "2027-01": 8, "2027-02": 12},
      "next_4_weeks": [1, 1, 4, 4]},
     lambda: due_summary(real_reports())),
    ("retest_due: report sent twice",
     "P10: R3010 (13 Oct, HbA1c + Vitamin D) listed twice, plus R3110 (27 Nov, HbA1c)",
     {"due_dates": {"P10": {"hba1c": "2027-02-10", "vitamin_d": "2026-12-27"}},
      "patients_due_by_month": {"2026-12": 1, "2027-02": 1}, "next_4_weeks": [0, 0, 0, 1]},
     lambda: due(reports_of("P10"))),
    ("retest_due: test names with odd spelling",
     "P18 'Glycosylated Haemoglobin (HbA1c)' 10 Aug; P29 'HbA1c' + 'Serum Creatinine' 27 Oct",
     {"due_dates": {"P18": {"hba1c": "2026-10-24"}, "P29": {"hba1c": "2027-01-10"}},
      "patients_due_by_month": {"2026-10": 1, "2027-01": 1}, "next_4_weeks": [0, 0, 0, 0]},
     lambda: due(reports_of("P18", "P29"))),
    ("retest_due: family number",
     "P13 (TSH, Vitamin D, Haemoglobin) and P14 (Vitamin D, Haemoglobin), reports 3 Nov",
     {"due_dates": {"P13": {"tsh": "2027-01-17", "vitamin_d": "2027-01-17", "cbc": "2026-12-18"},
                    "P14": {"vitamin_d": "2027-01-17", "cbc": "2026-12-18"}},
      "patients_due_by_month": {"2026-12": 2, "2027-01": 2}, "next_4_weeks": [0, 0, 2, 0]},
     lambda: due(reports_of("P13", "P14"))),

    # ---- pick_condition ----
    ("pick_condition: three conditions at once",
     "P13 (F): TSH 5.2, Vitamin D 18, Hb 11.4",
     {"condition": "thyroid", "all": ["thyroid", "vitamins", "anaemia"]}, lambda: condition("P13")),
    ("pick_condition: Hb 12.5 for a man",
     "P20 (M): Hb 12.5",
     {"condition": "anaemia", "all": ["anaemia"]}, lambda: condition("P20")),
    ("pick_condition: Hb 12.5, sex unknown",
     "P21 (sex not given): Hb 12.5",
     {"condition": N, "all": []}, lambda: condition("P21")),
    ("pick_condition: 'N/A' is skipped",
     "P23 (F): TSH 'N/A', Hb 12.4",
     {"condition": N, "all": []}, lambda: condition("P23")),
    ("pick_condition: '<150' reads as 150",
     "P24 (M): B12 '<150 pg/mL'",
     {"condition": "vitamins", "all": ["vitamins"]}, lambda: condition("P24")),

    # ---- before_after ----
    ("before_after: HbA1c, 12 pairs",
     "P01-P12 first vs retest HbA1c, going down by 0.3 (P04 6.9 to 6.6 and P07 7.0 to 6.7 sit exactly on the line)",
     {"patients": 12, "show": True, "median_before": 7.6, "median_after": 7.45, "improved": 7},
     lambda: before_after(pairs_for("hba1c"), "down", 0.3)),
    ("before_after: only 9 retests",
     "vitamin D, 9 pairs (P01-P09), going up by 5",
     {"patients": 9, "show": False}, lambda: before_after(pairs_for("vitamin_d"), "up", 5)),

    # ---- delivery_summary ----
    ("delivery_summary: November reports",
     "19 non-test reports, 30 delivery rows (one is smart_report_A99.pdf, ignored)",
     {"reports": 19, "delivered": 14, "failed": 3, "no_tick": 2, "delivered_pct": 73.7,
      "failed_by_code": {"131026": {"count": 2, "meaning": "number not on WhatsApp"},
                         "131047": {"count": 1, "meaning": "more than 24 hours since the patient last replied"}}},
     lambda: delivery_summary(real_report_ids(), DATA["delivery_rows"])),
    ("delivery_summary: failed delivery",
     "R3104: one row, failed, code 131026",
     {"reports": 1, "delivered": 0, "failed": 1, "no_tick": 0, "delivered_pct": 0.0,
      "failed_by_code": {"131026": NOT_ON_WA}},
     lambda: delivery_for(["R3104"])),
    ("delivery_summary: failed, then delivered on retry",
     "R3110: failed 131026, sent, delivered",
     {"reports": 1, "delivered": 1, "failed": 0, "no_tick": 0, "delivered_pct": 100.0, "failed_by_code": {}},
     lambda: delivery_for(["R3110"])),
    ("delivery_summary: report sent twice",
     "R3013: sent, delivered, sent, delivered",
     {"reports": 1, "delivered": 1, "failed": 0, "no_tick": 0, "delivered_pct": 100.0, "failed_by_code": {}},
     lambda: delivery_for(["R3013"])),
    ("delivery_summary: no tick",
     "R3106 only 'sent'; R3021 has no rows at all",
     {"reports": 2, "delivered": 0, "failed": 0, "no_tick": 2, "delivered_pct": 0.0, "failed_by_code": {}},
     lambda: delivery_for(["R3106", "R3021"])),

    # ---- cross-cutting ----
    ("Family number: two names, one number",
     "P13 and P14 both on 919876543214, one Vitamin D report each",
     {"patients_on_number": 2, "journey_started": 2, "retest_due_patients": 2, "vitamin_d_pairs": 0},
     lambda: {"patients_on_number": sum(p["phone"] == "919876543214" for p in DATA["patients"]),
              "journey_started": journey_table(journey_patients("P13", "P14"), NOW)["rows"][0]["started"],
              "retest_due_patients": len(due(reports_of("P13", "P14"))["due_dates"]),
              "vitamin_d_pairs": len(pairs_for("vitamin_d", {"P13", "P14"}))}),
    ("Test number 919999... is not counted",
     "P15 (919999000001): 3 messages, 2 Vitamin D reports, 2 delivery rows, 1 handover",
     {"messages_counted": 58, "patients_in_state_table": 29, "vitamin_d_pairs": 9,
      "reports_in_delivery": 19, "handovers_counted": 8},
     lambda: {"messages_counted": month_messages(real_messages(), MONTH, TODAY)["messages"],
              "patients_in_state_table": len(REAL),
              "vitamin_d_pairs": len(pairs_for("vitamin_d")),
              "reports_in_delivery": delivery_summary(real_report_ids(), DATA["delivery_rows"])["reports"],
              "handovers_counted": sum(not is_test_number(h["phone"]) for h in DATA["handovers"])}),
]

WORKING = """\
**after_hours count (5):** only five non-test messages fall outside hours: Sun 29 Nov 18:10 (P24), Mon 23 Nov 22:00 (P23), Sat 14 Nov 06:59 (P22), Fri 20 Nov 22:40 (P21) and 16 Nov 16:45Z = 22:15 India (P20). Every other message is at 11:00. The test number's 23:40 message is excluded.

**month_messages, whole November:**
- November messages by patient: P01 4, P02 2, P03 2, P04 3, P05 2, P06 3, P07 3, P08 1, P09 3, P10 2, P11 3, P12 1, P13 2, P14 1, P16 2, P18 1, P20 3, P21 2, P22 2, P23 2, P24 2, P25 3, P26 2, P28 3, P29 2, P30 2 = **58**.
- Patients with 2+ November messages: 26 patients wrote in November, 4 of them only once (P08, P12, P14, P18), so **22**.
- Hours: 58 / 60 = 0.97, which rounds to **1.0**.
- Brought back: P16 (13 Oct to 2 Nov = 20 days) and P29 (27 Oct to 10 Nov = 14 days). P18's gap (22 Oct to 4 Nov) is 13 days, so no. Nobody else has a gap of 14+ days. **2**.
- Same days last month = 1-30 Oct: P01-P04 3 each (12), P05-P12 2 each (16), P16, P18, P25, P26 2 each (8), P27-P30 1 each (4) = **40**. P05's 31 Oct message is left out.
- Change: (58 - 40) / 40 = **45%**.

**patient_state tally (today 30 Nov):** Still talking (last message 0-6 days ago): P01, P04, P06, P09, P11, P25, P28 = 7. Going quiet (7-13 days): P02, P03, P05, P07, P10, P26, P30 = 7. Silent: P08, P12, P17, P27 = 4. Brought back: P16, P29 = 2. New (first report in Nov): P13, P14, P20-P24 = 7. Not in a journey (first report over 84 days ago): P18, P19 = 2. Total 29.

**journey_table, November cohort (now = 30 Nov 12:00):** a patient has reached week W when first report + 7 x (W-1) days is not after now. Week 1: all 7 reached, all 7 messaged = 100. Week 2: P24 has not reached it, so 6 reached; only P20 (16 Nov) and P21 (20 Nov) messaged, 2/6 = 33. Week 3: 5 reached, nobody messaged = 0. Week 4: 4 reached (P21's week 4 starts 30 Nov 10:00), 0 messaged = 0. Week 5: nobody has reached it = null. Running weeks: 1 (P24 until 3 Dec), 2 (P23), 3 (P22), 4 (P13, P14, P21).

**retest_due, all non-test reports:** due = report date + interval - 15 days, so +75 days for HbA1c, vitamin D, TSH, lipid and B12, and +45 days for CBC. Due dates by patient: P01 30 Jan, P02 31 Jan, P03-P09 1-9 Feb, P10 27 Dec (vitamin D) and 10 Feb (HbA1c), P11 11 Feb, P12 12 Feb, P13 18 Dec and 17 Jan, P14 18 Dec and 17 Jan, P16 19 Dec, P17 22 Dec, P18 24 Oct, P19 4 Oct and 3 Nov, P20 19 Dec, P21 24 Dec, P22 26 Jan, P23 2 Jan and 1 Feb, P24 9 Feb, P25 26 Nov and 26 Dec, P26 28 Dec, P27 4 Dec, P28 5 Jan, P29 10 Jan, P30 12 Dec. Months: Oct 2 (P18, P19), Nov 2 (P19, P25), Dec 11, Jan 8, Feb 12. Next 4 weeks: week 1 (30 Nov-6 Dec) P27; week 2 (7-13 Dec) P30; week 3 (14-20 Dec) P13, P14, P16, P20; week 4 (21-27 Dec) P10, P17, P21, P25. P26's 28 Dec is just outside.

**before_after, HbA1c:** 12 pairs. Before values sorted: 6.8, 6.9, 7.0, 7.2, 7.4, 7.5, 7.7, 8.2, 8.5, 8.8, 9.1, 9.4, so the median is (7.5 + 7.7) / 2 = 7.6. After values sorted: 6.6, 6.7, 6.8, 6.9, 7.0, 7.3, 7.6, 7.8, 7.9, 8.2, 8.5, 8.6, so the median is (7.3 + 7.6) / 2 = 7.45. Improved by 0.3 or more: P01, P03, P04, P06, P07, P09, P11 = 7.

**before_after, vitamin D:** only P01-P09 have two different vitamin D reports. P10's single report is listed twice, P13 and P14 have one each, and P15 is the test number, so a careless count would reach 10 or more and show the block by mistake.

**delivery_summary, November:** 19 non-test reports. Delivered: R3101, R3102, R3103, R3105, R3107, R3109, R3110 (retry worked), R3111, R3112, R3013, R3014, R3020, R3023, R3024 = 14. Failed: R3104 and R3022 (131026), R3108 (131047) = 3. No tick: R3106 (only sent) and R3021 (no rows) = 2. 14 / 19 = 73.7%.
"""


def show(value):
    return "`" + json.dumps(value, ensure_ascii=False) + "`"


def main():
    lines = ["| Test case | Input | Expected output | Actual output |", "|---|---|---|---|"]
    failures = []
    for name, description, expected, run in CASES:
        actual = run()
        ok = actual == expected
        if not ok:
            failures.append(name)
        mark = "" if ok else " **<- MISMATCH**"
        lines.append(f"| {name} | {description} | {show(expected)} | {show(actual)}{mark} |")

    passed = len(CASES) - len(failures)
    summary = f"**{passed} of {len(CASES)} rows match.**" + (
        "" if not failures else " Mismatches: " + "; ".join(failures))
    text = (
        "# QA table: fake_month.json\n\n"
        "Data: one made-up lab, 30 patients, October and November 2026, today = 30 Nov 2026 "
        "(`fake_month.json`). Expected values were worked out by hand from that data; "
        "Actual values come from running the 8 calculators (`python run_qa.py`).\n\n"
        + "\n".join(lines) + "\n\n" + summary + "\n\n## How Expected was worked out\n\n" + WORKING
    )
    (HERE / "QA_table.md").write_text(text, encoding="utf-8")
    print(summary)
    for name, _, expected, run in CASES:
        actual = run()
        if actual != expected:
            print("\nMISMATCH:", name, "\n  expected:", expected, "\n  actual:  ", actual)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
