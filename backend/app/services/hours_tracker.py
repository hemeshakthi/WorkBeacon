"""
Ark Abroad Career Intelligence - Student Hours Tracker Service (Phase 5)
Calculates 14-day fortnight windows starting Monday (including overlapping windows)
for Condition 8105 compliance planning. Multi-employer aggregation and calendar-aware.

CRITICAL PRINCIPLES:
1. Fortnights start on Monday (per Migration Regulations 1994 definition).
2. Calculates overlapping 14-day windows (Week N-1 to N, Week N to N+1).
3. Aggregates all employers.
4. Separates in-session terms from official scheduled breaks (unlimited hours).
5. Thresholds (75%, 90%, 100%) are planning alerts, NEVER legal compliance verdicts.
"""

from datetime import date, datetime, timedelta
from typing import List, Dict, Any, Optional

def get_monday_of_week(d: date) -> date:
    """Returns the Monday of the week containing date d."""
    return d - timedelta(days=d.weekday())

def get_fortnight_window_for_date(d: date) -> tuple:
    """Returns (start_monday, end_sunday) for the 14-day fortnight window containing date d."""
    monday = get_monday_of_week(d)
    return monday, monday + timedelta(days=13)

def is_date_in_scheduled_break(d: date, scheduled_breaks: List[Dict[str, Any]]) -> bool:
    """Checks if date d falls within an official course scheduled break."""
    for b in scheduled_breaks:
        start_str = b.get("start_date") or b.get("start")
        end_str = b.get("end_date") or b.get("end")
        if start_str and end_str:
            try:
                start_d = datetime.strptime(start_str, "%Y-%m-%d").date() if isinstance(start_str, str) else start_str
                end_d = datetime.strptime(end_str, "%Y-%m-%d").date() if isinstance(end_str, str) else end_str
                if start_d <= d <= end_d:
                    return True
            except Exception:
                continue
    return False

def calculate_fortnight_windows(
    shifts: List[Dict[str, Any]],
    target_date: Optional[date] = None,
    scheduled_breaks: Optional[List[Dict[str, Any]]] = None,
    hour_limit: int = 48,
    is_research_degree: bool = False
) -> Dict[str, Any]:
    """
    Evaluates recorded and projected shift hours across all 14-day windows starting on a Monday.
    Multi-employer aggregation.
    """
    if not target_date:
        target_date = date.today()
    if scheduled_breaks is None:
        scheduled_breaks = []

    # If research degree (Master by research / PhD), unlimited work rights apply after course commencement
    if is_research_degree:
        return {
            "unlimited_hours_exception": True,
            "exception_reason": "Condition 8105(2) exception applies for Masters by Research and PhD students once course commences.",
            "disclaimer": "Informational workflow planning only. Verify official VEVO record."
        }

    # Normalize shifts
    normalized_shifts = []
    for s in shifts:
        s_date = s.get("shift_date")
        if isinstance(s_date, str):
            s_date = datetime.strptime(s_date, "%Y-%m-%d").date()

        # If hours explicitly provided, use directly; otherwise calculate from times
        hours_val = s.get("hours")
        if hours_val is not None and float(hours_val) > 0:
            net_hours = float(hours_val)
        else:
            start_t = s.get("start_time")
            end_t = s.get("end_time")
            break_mins = int(s.get("unpaid_break_minutes", 0) or 0)
            if start_t and end_t:
                sh, sm = map(int, start_t.split(":"))
                eh, em = map(int, end_t.split(":"))
                dur_mins = (eh * 60 + em) - (sh * 60 + sm) - break_mins
                net_hours = max(0.0, dur_mins / 60.0)
            else:
                net_hours = 0.0

        normalized_shifts.append({
            "employer": s.get("employer_label", "Employer"),
            "date": s_date,
            "hours": net_hours,
            "is_break": is_date_in_scheduled_break(s_date, scheduled_breaks)
        })

    # Sort shifts by date
    normalized_shifts.sort(key=lambda x: x["date"])

    # Target Monday
    current_monday = get_monday_of_week(target_date)
    prev_monday = current_monday - timedelta(days=7)
    next_monday = current_monday + timedelta(days=7)

    # Window 1: Previous Monday to Current Sunday + 7 days (Window A: Week -1 & Week 0)
    w1_start = prev_monday
    w1_end = prev_monday + timedelta(days=13)

    # Window 2: Current Monday to Next Sunday (Window B: Week 0 & Week +1)
    w2_start = current_monday
    w2_end = current_monday + timedelta(days=13)

    def evaluate_window(w_start: date, w_end: date) -> Dict[str, Any]:
        in_session_hours = 0.0
        break_hours = 0.0
        by_employer: Dict[str, float] = {}

        for s in normalized_shifts:
            if w_start <= s["date"] <= w_end:
                emp = s["employer"]
                by_employer[emp] = by_employer.get(emp, 0.0) + s["hours"]
                if s["is_break"]:
                    break_hours += s["hours"]
                else:
                    in_session_hours += s["hours"]

        usage_pct = round((in_session_hours / hour_limit * 100.0), 1) if hour_limit > 0 else 0.0

        if in_session_hours >= hour_limit:
            alert = "limit_reached_100"
            alert_desc = f"100% threshold reached ({in_session_hours}h / {hour_limit}h). No further in-session hours available in this 14-day window."
        elif usage_pct >= 90.0:
            alert = "planning_alert_90"
            alert_desc = f"90% planning threshold ({in_session_hours}h / {hour_limit}h). {round(hour_limit - in_session_hours, 1)}h remaining before fortnight limit."
        elif usage_pct >= 75.0:
            alert = "planning_alert_75"
            alert_desc = f"75% Planning Caution ({in_session_hours}h / {hour_limit}h). {round(hour_limit - in_session_hours, 1)}h remaining in fortnight."
        else:
            alert = "normal"
            alert_desc = f"Within standard limits ({in_session_hours}h / {hour_limit}h)."

        return {
            "window_start": w_start.isoformat(),
            "window_end": w_end.isoformat(),
            "in_session_hours": round(in_session_hours, 2),
            "break_hours_unlimited": round(break_hours, 2),
            "total_recorded_hours": round(in_session_hours + break_hours, 2),
            "hour_limit": hour_limit,
            "hours_remaining": round(max(0.0, hour_limit - in_session_hours), 2),
            "usage_percentage": usage_pct,
            "planning_alert": alert,
            "alert_description": alert_desc,
            "by_employer": {k: round(v, 2) for k, v in by_employer.items()}
        }

    eval_w1 = evaluate_window(w1_start, w1_end)
    eval_w2 = evaluate_window(w2_start, w2_end)

    # Most restrictive active window
    active_window = eval_w2 if eval_w2["in_session_hours"] >= eval_w1["in_session_hours"] else eval_w1

    return {
        "status": "success",
        "condition_code": "8105",
        "hour_limit": hour_limit,
        "active_window": active_window,
        "overlapping_windows": {
            "window_a_prev_fortnight": eval_w1,
            "window_b_current_fortnight": eval_w2
        },
        "planning_disclaimer": "Thresholds are planning and scheduling alerts, not migration advice or legal compliance verdicts. Official condition compliance is governed by the Migration Regulations 1994."
    }
