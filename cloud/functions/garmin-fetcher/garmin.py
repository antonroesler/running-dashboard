import garminconnect
import boto3
import os
import json
from datetime import datetime, timedelta
from collections import defaultdict
from tenpercentrule import ten_percent_rule

GARMIN_EMAIL = os.getenv("GARMIN_EMAIL")
GARMIN_PASSWORD = os.getenv("GARMIN_PASSWORD")


def get_week_dates():
    """Get the date ranges for the last 5 full weeks + current week (Monday start)."""
    now = datetime.now()

    # Find the start of current week (Monday)
    days_since_monday = now.weekday()  # 0 = Monday, 6 = Sunday
    current_week_start = now - timedelta(days=days_since_monday)
    current_week_start = current_week_start.replace(
        hour=0, minute=0, second=0, microsecond=0
    )

    weeks = []

    # Add current week
    current_week_end = current_week_start + timedelta(
        days=6, hours=23, minutes=59, seconds=59
    )
    # Use ISO week format for current week too
    year, week_num, _ = current_week_start.isocalendar()
    current_week_iso = f"{year}-W{week_num:02d}"

    weeks.append(
        {
            "week_iso": current_week_iso,
            "start": current_week_start,
            "end": min(current_week_end, now),  # Don't go beyond current time
        }
    )

    # Add previous 5 full weeks
    for i in range(1, 6):
        week_start = current_week_start - timedelta(weeks=i)
        week_end = week_start + timedelta(days=6, hours=23, minutes=59, seconds=59)

        # Use ISO week format
        year, week_num, _ = week_start.isocalendar()
        week_iso = f"{year}-W{week_num:02d}"

        weeks.append({"week_iso": week_iso, "start": week_start, "end": week_end})

    # Reverse to get chronological order (oldest first)
    return list(reversed(weeks))


def filter_running_activities(activities):
    """Filter activities to only include running-related activities."""
    running_types = [
        "running",
        "trail_running",
        "treadmill_running",
        "track_running",
        "virtual_running",
    ]

    running_activities = []
    for activity in activities:
        activity_type = activity.get("activityType", {}).get("typeKey", "").lower()
        activity_name = activity.get("activityName", "").lower()

        # Check if it's a running activity by type or name
        is_running = any(
            run_type in activity_type for run_type in running_types
        ) or any(keyword in activity_name for keyword in ["lauf", "run", "jog"])

        if is_running:
            running_activities.append(activity)

    return running_activities


def aggregate_running_data(activities, weeks):
    """Aggregate running activities by week."""
    weekly_stats = defaultdict(lambda: {"km": 0.0, "runs": 0})

    for activity in activities:
        # Parse the activity date
        start_time_str = activity.get("startTimeLocal", "")
        if not start_time_str:
            continue

        try:
            # Parse the datetime string (format: "2025-08-05 17:56:25")
            activity_date = datetime.strptime(start_time_str, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            # Try alternative format if the above fails
            try:
                activity_date = datetime.fromisoformat(
                    start_time_str.replace("Z", "+00:00")
                )
            except ValueError:
                print(f"Could not parse date: {start_time_str}")
                continue

        # Find which week this activity belongs to
        for week in weeks:
            if week["start"] <= activity_date <= week["end"]:
                distance_km = (
                    activity.get("distance", 0) / 1000.0
                )  # Convert meters to km
                weekly_stats[week["week_iso"]]["km"] += distance_km
                weekly_stats[week["week_iso"]]["runs"] += 1
                break

    return weekly_stats


def save_running_data(weekly_stats, output_file):
    """Save the aggregated running data to JSON file in the required format."""

    data = generate_running_data(weekly_stats)

    # Save to file
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    with open(output_file, "w") as f:
        json.dump(data, f, indent=2)

    print(f"Running data saved to {output_file}")
    print(
        f"Total distance: {data['stats']['total_km']:.1f}km over {len(data['weekly_distance'])} weeks"
    )


def generate_running_data(weekly_stats):
    """Generate the aggregated running data JSON structure (without saving)."""

    # Convert weekly stats to list format
    weekly_distance = []
    total_km = 0.0
    weekly_kms = []

    # Get current week info
    current_week_iso = datetime.now().isocalendar()
    current_week_str = f"{current_week_iso[0]}-W{current_week_iso[1]:02d}"
    current_week_data = None

    for week_iso in sorted(weekly_stats.keys()):
        week_data = weekly_stats[week_iso]
        km = round(week_data["km"], 1)
        runs = week_data["runs"]

        weekly_distance.append({"week": week_iso, "km": km, "runs": runs})

        total_km += km
        weekly_kms.append(km)

        # Check if this is the current week
        if week_iso == current_week_str:
            target, is_reduced = ten_percent_rule(weekly_kms[:-1])
            current_week_data = {
                "week": week_iso,
                "km": km,
                "target": target,
                "progress": round(km / target, 2) if km > 0 else 0.0,
                "long_run": round(target * (1 / 3)),
                "is_reduced": is_reduced,
            }

    # If current week has no data, still add it to weekly_distance with 0 values
    if not current_week_data:
        current_week_data = {
            "week": current_week_str,
            "km": 0.0,
            "target": ten_percent_rule([])[0],
            "progress": 0.0,
        }
        # Add current week to weekly_distance even if it has no activities
        weekly_distance.append({"week": current_week_str, "km": 0.0, "runs": 0})

    # Calculate statistics
    avg_weekly = round(total_km / len(weekly_kms), 1) if weekly_kms else 0.0
    best_week = max(weekly_kms) if weekly_kms else 0.0

    # Create the final data structure
    data = {
        "last_updated": datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "weekly_distance": weekly_distance,
        "current_week": current_week_data,
        "stats": {
            "total_km": round(total_km, 1),
            "avg_weekly": avg_weekly,
            "best_week": round(best_week, 1),
        },
    }

    return data


def main():
    print("Hello from garmin-fetcher!")

    # Initialize Garmin Connect client with credentials
    garmin = garminconnect.Garmin(GARMIN_EMAIL, GARMIN_PASSWORD)

    # Login to Garmin Connect
    garmin.login()

    # Get week date ranges
    weeks = get_week_dates()
    print(f"Fetching running data for {len(weeks)} weeks...")
    for week in weeks:
        print(week)
    print("--------------------------------")
    # Calculate the date range for fetching activities
    start_date = weeks[0]["start"].date()
    end_date = weeks[-1]["end"].date()

    print(f"Date range: {start_date} to {end_date}")

    # Fetch activities for the date range
    # We'll fetch more activities to ensure we get all running activities in the period
    activities = garmin.get_activities_by_date(
        start_date.isoformat(), end_date.isoformat(), "running"
    )
    for activity in activities:
        print(activity.get("activityName"))
        print(activity.get("activityType").get("typeKey"))
        print(activity.get("startTimeLocal"))
        print(f"{round(int(activity.get('distance')) / 1000, 0)} km")
        print("--------------------------------")

    print(f"Found {len(activities)} running activities in date range")

    # Aggregate activities by week
    weekly_data = aggregate_running_data(activities, weeks)

    # Save to JSON file
    output_file = "/Users/anton/badger/cloud/data/garmin_data.json"
    save_running_data(weekly_data, output_file)

    print("Garmin running data fetch completed successfully!")


if __name__ == "__main__":
    main()


def lambda_handler(event, context):
    """AWS Lambda handler to fetch data from Garmin and write JSON to S3."""
    # Initialize Garmin Connect client with credentials
    garmin = garminconnect.Garmin(GARMIN_EMAIL, GARMIN_PASSWORD)

    # Login to Garmin Connect
    garmin.login()

    # Get week date ranges
    weeks = get_week_dates()

    # Calculate the date range for fetching activities
    start_date = weeks[0]["start"].date()
    end_date = weeks[-1]["end"].date()

    # Fetch running activities for the date range
    activities = garmin.get_activities_by_date(
        start_date.isoformat(), end_date.isoformat(), "running"
    )

    # Aggregate activities by week and generate JSON structure
    weekly_data = aggregate_running_data(activities, weeks)
    data = generate_running_data(weekly_data)

    # Write to S3
    bucket = os.getenv("BUCKET_NAME")
    key = os.getenv("OUTPUT_KEY", "garmin/latest/data.json")
    if not bucket:
        raise RuntimeError("BUCKET_NAME environment variable is required")

    s3 = boto3.client("s3")
    s3.put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps(data).encode("utf-8"),
        ContentType="application/json",
    )

    return {
        "statusCode": 200,
        "body": json.dumps(
            {
                "ok": True,
                "bucket": bucket,
                "key": key,
                "last_updated": data["last_updated"],
            }
        ),
    }
