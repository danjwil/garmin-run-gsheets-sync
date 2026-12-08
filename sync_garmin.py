import json
import os
from datetime import datetime
import gspread
from garminconnect import Garmin

def main():
    email = os.environ["GARMIN_EMAIL"]
    password = os.environ["GARMIN_PASSWORD"]
    sheets_id = os.environ["SHEETS_ID"]
    creds_dict = json.loads(os.environ["GOOGLE_CREDENTIALS"])

    # Log in to Garmin Connect
    garmin = Garmin(email, password)
    garmin.login()

    # Connect to Google Sheets
    gc = gspread.service_account_from_dict(creds_dict)
    sheet = gc.open_by_key(sheets_id).worksheet("Garmin Data")

    # Fetch existing rows to avoid duplicates (checks Date + Activity Name)
    existing_rows = sheet.get_all_values()
    existing_keys = {(row[0], row[1]) for row in existing_rows[1:] if len(row) >= 2}

    # Fetch the 20 most recent activities of ALL types
    activities = garmin.get_activities(0, 200)
    new_rows = []

    for act in reversed(activities):
        raw_date = act.get("startTimeLocal", "")
        date_str = raw_date.split(" ")[0] if raw_date else ""
        name = act.get("activityName", "Workout")

        if (date_str, name) in existing_keys:
            continue

        distance_m = act.get("distance") or 0
        distance_km = round(distance_m / 1000, 2)

        duration_s = act.get("duration") or 0
        duration_min = round(duration_s / 60, 1)

        # Calculate pace only if distance > 0 (e.g., running, walking, cycling)
        if distance_km > 0 and duration_min > 0:
            pace_dec = duration_min / distance_km
            pace_mins = int(pace_dec)
            pace_secs = int(round((pace_dec - pace_mins) * 60))
            if pace_secs == 60:
                pace_mins += 1
                pace_secs = 0
            avg_pace = f"{pace_mins}:{pace_secs:02d}"
        else:
            avg_pace = "N/A"

        avg_hr = act.get("averageHR") or ""
        max_hr = act.get("maxHR") or ""
        calories = act.get("calories") or 0
        cadence = round(act.get("averageRunningCadenceInStepsPerMinute") or act.get("averageBikingCadenceInRevPerMinute") or 0)
        elevation = round(act.get("elevationGain") or 0)
        activity_type = act.get("activityType", {}).get("typeKey", "other")

        new_rows.append([
            date_str,
            name,
            distance_km,
            duration_min,
            avg_pace,
            avg_hr,
            max_hr,
            calories,
            cadence,
            elevation,
            activity_type,
        ])

    if new_rows:
        sheet.append_rows(new_rows, value_input_option="USER_ENTERED")
        print(f"Added {len(new_rows)} new workouts.")
    else:
        print("No new workouts to add.")

if __name__ == "__main__":
    main()
