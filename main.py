import pandas as pd
from plans import Plan , UsageProfile , MaxHeap
import io



HEADER_KEYWORDS = ("תאריך", "מועד", "צריכה")



def get_plans(url):
    plans_csv = (pd.read_csv(url , dtype=str)
                 .fillna("").map(str.strip))
    plans_csv["plan_type"] = plans_csv["plan_type"].str.lower()
    plans_list = []
    for _, row in plans_csv.iterrows():
        plans_list.append(Plan(row["provider"] , row["name"] , float(row["discount"]) , row["days"] , row["hours"]
                               ,row["plan_type"] , row["params"] , row["membership_req"] , row["notes"]))
    return plans_list



def get_settings(url):
    df = pd.read_csv(url, header=None, dtype=str).fillna("")
    settings = {}
    for _, row in df.iterrows():
        key = str(row.iloc[0]).strip()
        val = str(row.iloc[1]).strip()
        if key:
            settings[key] = val
    return {"price_for_kwh": float(settings["price_for_kwh"]) , "last_update": settings.get("last_update", "")}

def check_kw(row_text):
    for kw in HEADER_KEYWORDS:
        if kw not in row_text:
            return False
    return True

def _find_header_row(file_bytes, is_excel):
    if is_excel:
        preview = pd.read_excel(io.BytesIO(file_bytes), nrows=25, header=None)
        for idx, row in preview.iterrows():
            cells = []
            for val in row.values:
                cells.append(str(val))
            row_text = " ".join(cells)
            found_all = check_kw(row_text)
            if found_all:
                return idx
        raise ValueError("לא נמצאה שורת כותרות תקינה בקובץ האקסל")
    for enc in ("utf-8-sig", "cp1255"):
        try:
            lines = file_bytes.decode(enc).splitlines()[:25]
            for idx, line in enumerate(lines):
                found_all = check_kw(line)
                if found_all:
                    return idx
        except UnicodeDecodeError:
            continue
    raise ValueError("לא נמצאה שורת כותרות תקינה בקובץ ה-CSV")

def find_col(df , name):
    for c in df.columns:
        if name in str(c):
            return c

def make_data(uploaded_file, tariff):
    file_bytes = uploaded_file.getvalue()
    is_excel = uploaded_file.name.lower().endswith((".xlsx", ".xls"))
    header_row = _find_header_row(file_bytes, is_excel)
    if is_excel:
        df = pd.read_excel(io.BytesIO(file_bytes), skiprows=header_row)
    else:
        try:
            df = pd.read_csv(io.BytesIO(file_bytes), skiprows=header_row, encoding="utf-8-sig")
        except UnicodeDecodeError:
            df = pd.read_csv(io.BytesIO(file_bytes), skiprows=header_row, encoding="cp1255")
    date_col = find_col(df , "תאריך")
    time_col = find_col(df , "מועד")
    kwh_col = find_col(df , "צריכה")
    clean = df[[date_col, time_col, kwh_col]].copy()
    clean.columns = ["date_raw", "time_raw", "kwh"]
    clean["date"] = pd.to_datetime(clean["date_raw"], dayfirst=True, errors="coerce")
    clean["hour"] = pd.to_datetime(clean["time_raw"].astype(str), format="mixed", errors="coerce").dt.hour
    clean["kwh"] = pd.to_numeric(clean["kwh"], errors="coerce")
    clean = clean.dropna(subset=["date", "hour", "kwh"])
    if clean.empty:
        raise ValueError("הקובץ לא מכיל נתוני צריכה תקינים")
    clean["day"] = ((clean["date"].dt.dayofweek + 1) % 7) + 1
    clean["hour"] = clean["hour"].astype(int)
    clean["year"] = clean["date"].dt.year
    clean["month"] = clean["date"].dt.month
    days_covered = max((clean["date"].max() - clean["date"].min()).days + 1, 1)
    clean = clean[["day", "hour", "month", "year", "kwh"]]
    by_day_hour = clean.groupby(["day", "hour"])["kwh"].sum()
    by_month = clean.groupby(["year", "month"])["kwh"].sum()
    return UsageProfile(clean , by_day_hour , by_month , tariff , days_covered)



def _parse_int_set(expr, sep):
    result = set()
    for part in expr.split(sep):
        part = part.strip()
        if "-" in part:
            start, end = map(int, part.split("-"))
            result.update(range(start, end + 1))
        elif part.isdigit():
            result.add(int(part))
    return result

def make_set_days_hours(day_part, hour_part, slots):
    days = _parse_int_set(day_part, sep=",")
    hours = _parse_int_set(hour_part, sep="&")
    for d in days:
        for h in hours:
            slots.add((d, h))

def _parse_valid_slots(days_str , hours_str):
    slots = set()
    if ":" in hours_str:
        rule_per_day = hours_str.split(";")
        for rule in rule_per_day:
            rule = rule.strip()
            if rule:
                day_part, hour_part = rule.split(":", 1)
                make_set_days_hours(day_part, hour_part, slots)
    else:
        make_set_days_hours(days_str, hours_str, slots)
    return slots

def _calc_regular(profile , plan):
    valid_slots = _parse_valid_slots(plan.days, plan.hours)
    eligible_kwh = 0.0
    for ind, kwh in profile.by_day_hour.items():
        if ind in valid_slots:
            eligible_kwh += kwh
    return eligible_kwh * profile.cost_for_kwh * plan.discount * (365 / profile.days_covered)



def _calc_capped(profile , plan):
    monthly_cap = float(plan.params) if plan.params else float("inf")
    monthly_savings = (profile.by_month_year * profile.cost_for_kwh * plan.discount).clip(upper=monthly_cap)
    return monthly_savings.sum() * (365 / profile.days_covered)



def _parse_tiers(params_str):
    tiers = []
    if not params_str:
        return tiers
    for item in params_str.split(";"):
        item = item.strip()
        if item:
            range_part, rate_part = item.split(":", 1)
            low_str, high_str = range_part.split("-", 1)
            low = float(low_str.strip())
            high = float(high_str.strip())
            rate = float(rate_part.strip())
            tiers.append((low, high, rate))
    tiers.sort(key=lambda t: t[0])
    return tiers

def _calc_tiered(profile , plan):
    tiers = _parse_tiers(plan.params)
    total_savings = 0.0
    for monthly_kwh in profile.by_month_year:
        monthly_amount = profile.cost_for_kwh * monthly_kwh
        applied_rate = 0.0
        for low, high, rate in tiers:
            if monthly_amount >= low:
                applied_rate = rate
            else:
                break
        total_savings += monthly_amount * applied_rate
    return total_savings * (365 / profile.days_covered)



def calculate_savings(profile , plan):
    calc_fn = CALCULATORS.get(plan.plan_type)
    if calc_fn is None:
        raise ValueError(f"סוג מסלול לא מוכר: {plan.plan_type}")
    return calc_fn(profile, plan)



CALCULATORS = {"standard": _calc_regular , "capped": _calc_capped , "tiered": _calc_tiered}



def get_top_plans(profile , plans , top_k=3):
    heap = MaxHeap()
    for plan in plans:
        savings = calculate_savings(profile, plan)
        heap.push(savings, plan)
    return heap.pop_top(top_k)



