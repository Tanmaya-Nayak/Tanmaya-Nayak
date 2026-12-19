#!/usr/bin/env python3
"""
Generate Codeforces activity heatmap SVG (GitHub contribution graph style).
Fetches submission data from Codeforces API and creates a proper contribution heatmap.
"""

import os
import sys
import requests
from datetime import datetime, timedelta, timezone
from collections import defaultdict


CF_HANDLE = os.environ.get("CF_HANDLE", "Tr1murta9")
OUTPUT_PATH = os.environ.get("OUTPUT_PATH", "heatmap.svg")
DAYS_BACK = int(os.environ.get("DAYS_BACK", "365"))


def fetch_codeforces_submissions(handle: str) -> list:
    """Fetch all submissions for a user from Codeforces API."""
    url = f"https://codeforces.com/api/user.status?handle={handle}"
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    data = response.json()
    
    if data["status"] != "OK":
        raise Exception(f"Codeforces API error: {data.get('comment', 'Unknown error')}")
    
    return data["result"]


def process_submissions(submissions: list, days_back: int) -> dict:
    """Process submissions and count per day (UTC)."""
    cutoff_date = datetime.now(timezone.utc).date() - timedelta(days=days_back)
    daily_counts = defaultdict(int)
    
    for sub in submissions:
        sub_date = datetime.fromtimestamp(sub["creationTimeSeconds"], tz=timezone.utc).date()
        if sub_date >= cutoff_date:
            daily_counts[sub_date.isoformat()] += 1
    
    return dict(daily_counts)


def generate_heatmap_svg(daily_counts: dict, handle: str, days_back: int) -> str:
    """Generate GitHub-style contribution heatmap SVG."""
    end_date = datetime.now(timezone.utc).date()
    start_date = end_date - timedelta(days=days_back - 1)
    
    # GitHub-like green color scale
    colors = ["#0d1117", "#0e4429", "#006d32", "#26a641", "#39d353"]
    
    max_count = max(daily_counts.values()) if daily_counts else 1
    
    def get_color(count: int) -> str:
        if count == 0:
            return colors[0]
        # Logarithmic scaling for better visual distribution
        import math
        level = min(4, max(1, int(math.log(count + 1) / math.log(max_count + 1) * 4) + 1))
        return colors[level]
    
    # GitHub contribution graph: 53 weeks (columns) x 7 days (rows)
    # Each column = 1 week, each row = day of week (Sun=0 to Sat=6)
    # We need to find the Sunday before start_date
    current = start_date
    while current.weekday() != 6:  # Sunday = 6 in Python (Mon=0)
        current -= timedelta(days=1)
    first_sunday = current
    
    cell_size = 11
    cell_gap = 3
    col_width = cell_size + cell_gap
    row_height = cell_size + cell_gap
    
    # Calculate number of weeks
    days_diff = (end_date - first_sunday).days
    num_weeks = (days_diff // 7) + 1
    num_weeks = min(num_weeks, 53)  # Cap at 53 weeks
    
    svg_width = 40 + num_weeks * col_width + 20
    svg_height = 130
    
    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_width}" height="{svg_height}" viewBox="0 0 {svg_width} {svg_height}">',
        f'  <title>Codeforces Activity Heatmap - {handle}</title>',
        f'  <rect width="100%" height="100%" fill="#0d1117"/>',
    ]
    
    # Draw cells
    for week in range(num_weeks):
        week_start = first_sunday + timedelta(weeks=week)
        for day_of_week in range(7):
            day_date = week_start + timedelta(days=day_of_week)
            
            if day_date < start_date or day_date > end_date:
                continue
            
            date_str = day_date.isoformat()
            count = daily_counts.get(date_str, 0)
            color = get_color(count)
            
            # GitHub style: columns = weeks, rows = days (0=Sun at top)
            x = 40 + week * col_width
            y = 20 + day_of_week * row_height
            
            tooltip = f"{date_str}: {count} submission{'s' if count != 1 else ''}"
            
            svg_parts.append(
                f'  <rect x="{x}" y="{y}" width="{cell_size}" height="{cell_size}" '
                f'fill="{color}" rx="2" ry="2"><title>{tooltip}</title></rect>'
            )
    
    # Month labels (top)
    month_positions = {}
    for week in range(num_weeks):
        week_start = first_sunday + timedelta(weeks=week)
        month_key = week_start.strftime("%Y-%m")
        if month_key not in month_positions:
            month_positions[month_key] = week
    
    for month_key, week in month_positions.items():
        month_name = datetime.strptime(month_key + "-01", "%Y-%m-%d").strftime("%b")
        x = 40 + week * col_width + cell_size // 2
        svg_parts.append(
            f'  <text x="{x}" y="14" font-family="monospace" font-size="9" fill="#8b949e" text-anchor="middle">{month_name}</text>'
        )
    
    # Day labels (left) - only Mon, Wed, Fri for compactness
    day_labels = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    for day_idx, label in enumerate(day_labels):
        if day_idx % 2 == 0:  # Show every other day to avoid crowding
            y = 20 + day_idx * row_height + cell_size // 2 + 3
            svg_parts.append(
                f'  <text x="35" y="{y}" font-family="monospace" font-size="9" fill="#8b949e" text-anchor="end" dominant-baseline="middle">{label}</text>'
            )
    
    # Legend (bottom right)
    legend_y = svg_height - 20
    legend_x = max(40, svg_width - 180)
    svg_parts.append(f'  <text x="{legend_x}" y="{legend_y - 5}" font-family="monospace" font-size="9" fill="#8b949e">Less</text>')
    for i, color in enumerate(colors):
        x = legend_x + 40 + i * 16
        svg_parts.append(
            f'  <rect x="{x}" y="{legend_y - 8}" width="12" height="12" fill="{color}" rx="2" ry="2"/>'
        )
    svg_parts.append(f'  <text x="{legend_x + 120}" y="{legend_y}" font-family="monospace" font-size="9" fill="#8b949e">More</text>')
    
    # Stats
    total = sum(daily_counts.values())
    active_days = len([c for c in daily_counts.values() if c > 0])
    updated_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    svg_parts.append(
        f'  <text x="40" y="{svg_height - 5}" font-family="monospace" font-size="10" fill="#c9d1d9">'
        f'Total: {total} submissions · Active days: {active_days} · Updated: {updated_str} UTC</text>'
    )
    
    svg_parts.append('</svg>')
    
    return "\n".join(svg_parts)


def main():
    print(f"Fetching submissions for {CF_HANDLE}...")
    submissions = fetch_codeforces_submissions(CF_HANDLE)
    print(f"Fetched {len(submissions)} submissions")
    
    print(f"Processing last {DAYS_BACK} days...")
    daily_counts = process_submissions(submissions, DAYS_BACK)
    active_days = len([c for c in daily_counts.values() if c > 0])
    total = sum(daily_counts.values())
    print(f"Active days: {active_days}")
    print(f"Total submissions in period: {total}")
    
    if daily_counts:
        dates = sorted(daily_counts.keys())
        print(f"Date range: {dates[0]} to {dates[-1]}")
    
    print("Generating SVG...")
    svg = generate_heatmap_svg(daily_counts, CF_HANDLE, DAYS_BACK)
    
    with open(OUTPUT_PATH, "w") as f:
        f.write(svg)
    
    print(f"Heatmap saved to {OUTPUT_PATH}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)