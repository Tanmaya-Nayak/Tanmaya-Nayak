#!/usr/bin/env python3
"""
Generate Codeforces activity heatmap SVG.
Fetches submission data from Codeforces API and creates a GitHub-style contribution heatmap.
"""

import os
import sys
import json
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
        # Codeforces returns creationTimeSeconds as Unix timestamp
        sub_date = datetime.fromtimestamp(sub["creationTimeSeconds"], tz=timezone.utc).date()
        if sub_date >= cutoff_date:
            daily_counts[sub_date.isoformat()] += 1
    
    return dict(daily_counts)


def generate_heatmap_svg(daily_counts: dict, handle: str, days_back: int) -> str:
    """Generate GitHub-style contribution heatmap SVG."""
    end_date = datetime.now(timezone.utc).date()
    start_date = end_date - timedelta(days=days_back - 1)
    
    # Color scheme (GitHub-like green)
    colors = ["#0d1117", "#0e4429", "#006d32", "#26a641", "#39d353"]
    
    # Calculate max count for color scaling
    max_count = max(daily_counts.values()) if daily_counts else 1
    
    def get_color(count: int) -> str:
        if count == 0:
            return colors[0]
        # Logarithmic scaling for better visual distribution
        import math
        level = min(4, max(1, int(math.log(count + 1) / math.log(max_count + 1) * 4) + 1))
        return colors[level]
    
    # Build SVG
    cell_size = 12
    cell_gap = 2
    week_height = cell_size * 7 + cell_gap * 6
    month_labels = []
    
    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="720" height="130" viewBox="0 0 720 130">',
        f'  <title>Codeforces Activity Heatmap - {handle}</title>',
        f'  <rect width="100%" height="100%" fill="#0d1117"/>',
        f'  <text x="10" y="20" font-family="monospace" font-size="12" fill="#8b949e">{handle} Codeforces Activity (last {days_back} days)</text>',
    ]
    
    # Calculate weeks
    # Find the Sunday before start_date
    current = start_date
    while current.weekday() != 6:  # Sunday = 6
        current -= timedelta(days=1)
    first_sunday = current
    
    week_num = 0
    current_sunday = first_sunday
    
    while current_sunday <= end_date:
        week_start = current_sunday
        week_end = current_sunday + timedelta(days=6)
        
        # Month label
        if week_start.day <= 7 and (not month_labels or month_labels[-1] != week_start.strftime("%b")):
            month_labels.append((week_num, week_start.strftime("%b")))
        
        for day_offset in range(7):
            day_date = week_start + timedelta(days=day_offset)
            
            if day_date < start_date or day_date > end_date:
                continue
            
            date_str = day_date.isoformat()
            count = daily_counts.get(date_str, 0)
            color = get_color(count)
            
            x = 40 + week_num * (cell_size + cell_gap)
            y = 30 + day_offset * (cell_size + cell_gap)
            
            tooltip = f"{date_str}: {count} submission{'s' if count != 1 else ''}"
            
            svg_parts.append(
                f'  <rect x="{x}" y="{y}" width="{cell_size}" height="{cell_size}" '
                f'fill="{color}" rx="2" ry="2">'
                f'<title>{tooltip}</title></rect>'
            )
        
        week_num += 1
        current_sunday += timedelta(days=7)
    
    # Month labels
    for week_idx, month in month_labels:
        x = 40 + week_idx * (cell_size + cell_gap)
        svg_parts.append(
            f'  <text x="{x}" y="20" font-family="monospace" font-size="9" fill="#8b949e" text-anchor="middle">{month}</text>'
        )
    
    # Day labels (Sun, Mon, ..., Sat)
    days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    for i, day in enumerate(days):
        y = 30 + i * (cell_size + cell_gap) + cell_size // 2 + 3
        svg_parts.append(
            f'  <text x="35" y="{y}" font-family="monospace" font-size="9" fill="#8b949e" text-anchor="end" dominant-baseline="middle">{day}</text>'
        )
    
    # Legend
    legend_y = 115
    svg_parts.append(f'  <text x="40" y="{legend_y - 5}" font-family="monospace" font-size="9" fill="#8b949e">Less</text>')
    for i, color in enumerate(colors):
        x = 80 + i * 20
        svg_parts.append(
            f'  <rect x="{x}" y="{legend_y - 8}" width="12" height="12" fill="{color}" rx="2" ry="2"/>'
        )
    svg_parts.append(f'  <text x="190" y="{legend_y}" font-family="monospace" font-size="9" fill="#8b949e">More</text>')
    
    # Total submissions
    total = sum(daily_counts.values())
    active_days = len([c for c in daily_counts.values() if c > 0])
    updated_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    svg_parts.append(
        f'  <text x="40" y="125" font-family="monospace" font-size="10" fill="#c9d1d9">'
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
    print(f"Active days: {len([c for c in daily_counts.values() if c > 0])}")
    print(f"Total submissions in period: {sum(daily_counts.values())}")
    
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