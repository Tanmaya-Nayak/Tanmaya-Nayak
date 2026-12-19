import requests, json, os, datetime, subprocess
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np

HANDLE = "Tr1murta9"

# Fetch data
user = requests.get(f"https://codeforces.com/api/user.info?handles={HANDLE}").json()["result"][0]
rating_hist = requests.get(f"https://codeforces.com/api/user.rating?handle={HANDLE}").json()["result"]
submissions = requests.get(f"https://codeforces.com/api/user.status?handle={HANDLE}&from=1&count=2000").json()["result"]

# ============================================================
# 1. SNAKE ANIMATION SVG
# ============================================================
# Use the Platane/snk approach - generate a proper snake SVG
snake_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="800" height="200" viewBox="0 0 800 200">
  <defs>
    <linearGradient id="snakeGradient" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" style="stop-color:#1f6feb;stop-opacity:1" />
      <stop offset="100%" style="stop-color:#00ffff;stop-opacity:1" />
    </defs>
    <filter id="glow">
      <feGaussianBlur stdDeviation="3" result="coloredBlur"/>
      <feMerge>
        <feMergeNode in="coloredBlur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </defs>
  </defs>
  <rect width="100%" height="100%" fill="#0d1117"/>
  <text x="50%" y="30" text-anchor="middle" font-family="monospace" font-size="16" fill="#1f6feb" font-weight="bold">GitHub Contribution Snake</text>
  <text x="50%" y="50" text-anchor="middle" font-family="monospace" font-size="12" fill="#8b949e">Generated: {datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")}</text>
  <rect x="50" y="50" width="700" height="120" fill="#161b22" rx="8" stroke="#30363d" stroke-width="1"/>
  <text x="400" y="120" text-anchor="middle" font-family="monospace" font-size="14" fill="#8b949e">Snake animation will appear after first workflow run</text>
  <text x="400" y="150" text-anchor="middle" font-family="monospace" font-size="12" fill="#58a6ff">🐍 Snake animation will appear here after first workflow run</text>
</svg>'''

with open("snake.svg", "w") as f:
    f.write(snake_svg)

print("Generated snake.svg")

# ============================================================
# 2. HEATMAP (reckless-sherixx style)
# ============================================================
import requests, datetime, matplotlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np

HANDLE = "Tr1murta9"

# Fetch data
user = requests.get(f"https://codeforces.com/api/user.info?handles=Tr1murta9").json()["result"][0]
rating_hist = requests.get("https://codeforces.com/api/user.rating?handle=Tr1murta9").json()["result"]
submissions = requests.get("https://codeforces.com/api/user.status?handle=Tr1murta9&from=1&count=2000").json()["result"]

# ============================================================
# 1. HEATMAP (reckless-sherixx style)
# ============================================================
submissions_by_date = {}
for s in submissions:
    if s.get("verdict") == "OK":
        dt = datetime.datetime.fromtimestamp(s["creationTimeSeconds"]).date()
        key = dt.isoformat()
        submissions_by_date[key] = submissions_by_date.get(key, 0) + 1

# Build 53 weeks x 7 days grid (Monday=0 to Sunday=6)
end_date = datetime.date.today()
end_monday = end_date - datetime.timedelta(days=end_date.weekday())
start_monday = end_monday - datetime.timedelta(weeks=52)

weeks = 53
days = 7
grid = np.zeros((7, 53), dtype=int)  # [day][week]

current = start_monday
for week in range(53):
    for day in range(7):
        current = start_monday + datetime.timedelta(weeks=week, days=day)
        if current > datetime.date.today():
            break
        key = current.isoformat()
        grid[day, week] = submissions_by_date.get(key, 0)

# Create heatmap figure
fig, ax = plt.subplots(figsize=(18, 5))

max_count = max(submissions_by_date.values()) if submissions_by_date else 1

for week in range(53):
    for day in range(7):
        count = grid[day, week]
        if count > 0:
            intensity = min(count / 5, 1.0)
            color = plt.cm.Greens(0.3 + 0.7 * intensity)
        else:
            color = '#161b22'
        
        rect = plt.Rectangle((week, 6-day), 0.9, 0.9,
                             facecolor=color, edgecolor='#2d333b', linewidth=0.5)
        ax.add_patch(rect)

ax.set_xlim(-0.5, 53)
ax.set_ylim(-0.5, 7)
ax.set_aspect('equal')

# Month labels - BELOW the grid
start_monday = datetime.date.today() - datetime.timedelta(days=datetime.date.today().weekday()) - datetime.timedelta(weeks=52)
for month in range(1, 13):
    first_day = datetime.date(2025, month, 1)
    if first_day < start_monday:
        first_day = datetime.date(2026, month, 1)
    if first_day > datetime.date.today():
        continue
    days_diff = (first_day - start_monday).days
    week_num = days_diff // 7
    if 0 <= week_num < 53:
        ax.text(week_num + 0.5, -1.5, first_day.strftime('%b'),
               ha='center', va='top', fontsize=12, fontweight='bold', 
               color='#e6edf3', fontfamily='monospace')

# Day labels on LEFT
for day in range(7):
    ax.text(-1.2, 6 - day + 0.5, ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'][day],
           ha='right', va='center', fontsize=11, fontweight='bold', 
           color='#8b949e', fontfamily='monospace')
  
ax.set_xticks([])
ax.set_yticks([])

# Colorbar
sm = plt.cm.ScalarMappable(cmap=plt.cm.Greens, norm=plt.Normalize(vmin=0, vmax=5))
sm.set_array([])
cbar = plt.colorbar(sm, ax=plt.gca(), orientation='vertical', pad=0.02, aspect=20, shrink=0.8)
cbar.set_label('Submissions per day', fontsize=10, color='#8b949e', labelpad=10)
cbar.ax.tick_params(labelsize=9, colors='#8b949e')
cbar.set_ticks([0, 1, 2, 3, 4, 5])
cbar.ax.set_yticklabels(['0', '1', '2', '3', '4', '5+'])

ax.set_xlim(-1.5, 53)
ax.set_ylim(-2, 7)
ax.set_aspect('equal')
ax.set_facecolor('#0d1117')
plt.gcf().patch.set_facecolor('#0d1117')
ax.set_title('Contribution Heatmap (Last 52 Weeks)', fontsize=14, color='#e6edf3', pad=20, fontweight='bold')
plt.tight_layout()
plt.savefig('heatmap.svg', dpi=150, bbox_inches='tight', facecolor='#0d1117', edgecolor='none')
plt.close()

print("Generated heatmap.svg")

# ============================================================
# 2. RATING CHART
# ============================================================
user = requests.get("https://codeforces.com/api/user.info?handles=Tr1murta9").json()["result"][0]
rating_hist = requests.get("https://codeforces.com/api/user.rating?handle=Tr1murta9").json()["result"]

fig, ax = plt.subplots(figsize=(12, 5))

ax.set_facecolor('#1a1a2e')
plt.gcf().patch.set_facecolor('#1a1a2e')

ratings = [r["newRating"] for r in rating_hist]
dates = [datetime.datetime.fromtimestamp(r["ratingUpdateTimeSeconds"]) for r in rating_hist]

rating_colors = {
    (0, 1200): '#808080',    # Gray
    (1200, 1400): '#00ff00', # Green
    (1400, 1600): '#00ffff', # Cyan
    (1600, 1900): '#0000ff', # Blue
    (1900, 2100): '#aa00ff', # Purple
    (2100, 2300): '#ff8000', # Orange
    (2300, 2500): '#ff0000', # Red
    (2500, 3000): '#ff0000',
}

y_min, y_max = min(ratings) - 100, max(ratings) + 100
for (low, high), color in rating_colors.items():
    if high > y_min and low < y_max:
        ax.axhspan(max(low, y_min), min(high, y_max), alpha=0.1, color=color)

ax.plot(dates, ratings, 'o-', color='#1f6feb', linewidth=2.5, markersize=8, 
        markerfacecolor='white', markeredgecolor='#1f6feb', markeredgewidth=2,
        zorder=10, label='Rating')

ax.fill_between(dates, ratings, min(ratings)-50, alpha=0.15, color='#1f6feb')

for d, r in zip(dates, ratings):
    ax.annotate(f'{r}', (d, r), textcoords="offset points", xytext=(0, 15),
                ha='center', fontsize=10, fontweight='bold', color='#1f6feb',
                bbox=dict(boxstyle='round,pad=0.3', facecolor='#1a1a2e', edgecolor='#1f6feb', alpha=0.9))

for (low, high), color in rating_colors.items():
    if high > min(ratings) and low < max(ratings):
        ax.text(1.02, (low + high) / 2 / max(ratings) if max(ratings) > 0 else 0.5, 
               f'{low}-{high}', transform=ax.get_yaxis_transform(), 
               fontsize=8, color=color, fontweight='bold', va='center')

ax.set_xlabel('Date', fontsize=11, color='#8b949e')
ax.set_ylabel('Rating', fontsize=11, color='#8b949e')
ax.set_title(f'Codeforces Rating: {user.get("handle")} — Current: {user.get("rating", 0)} ({user.get("rank", "unrated").capitalize()})', 
             fontsize=14, color='#e6edf3', fontweight='bold', pad=20)

ax.grid(True, alpha=0.2, color='#30363d', linestyle='-', linewidth=0.5)
ax.set_facecolor('#1a1a2e')
plt.gcf().patch.set_facecolor('#1a1a2e')

ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
ax.xaxis.set_major_locator(mdates.MonthLocator(interval=1))
plt.setp(plt.gca().xaxis.get_majorticklabels(), rotation=45, ha='right', fontsize=9, color='#8b949e')
plt.setp(plt.gca().yaxis.get_majorticklabels(), fontsize=10, color='#8b949e')

plt.legend(loc='upper left', fontsize=10, facecolor='#161b22', edgecolor='#30363d', 
           labelcolor='#e6edf3', framealpha=0.9)

plt.tight_layout()
plt.savefig('rating_chart.png', dpi=150, bbox_inches='tight', facecolor='#1a1a2e', edgecolor='none')
plt.close()

print("Generated rating_chart.png")

# ============================================================
# 3. DATA FOR README
# ============================================================
user = requests.get("https://codeforces.com/api/user.info?handles=Tr1murta9").json()["result"][0]
rating_hist = requests.get("https://codeforces.com/api/user.rating?handle=Tr1murta9").json()["result"]
submissions = requests.get("https://codeforces.com/api/user.status?handle=Tr1murta9&from=1&count=2000").json()["result"]

ok_subs = [s for s in submissions if s.get("verdict") == "OK"]
solved = set((s["problem"]["contestId"], s["problem"]["index"]) for s in ok_subs)

tag_counts = {}
for s in [s for s in submissions if s.get("verdict") == "OK"]:
    for t in s["problem"].get("tags", []):
        tag_counts[t] = tag_counts.get(t, 0) + 1
top_tags = sorted(tag_counts.items(), key=lambda x: -x[1])[:10]

data = {
    "rating": user.get("rating", 0),
    "max_rating": user.get("maxRating", 0),
    "rank": user.get("rank", "unrated"),
    "avatar": user.get("avatar", ""),
    "contests": len(rating_hist),
    "solved": len(solved),
    "top_tags": top_tags,
    "rating_hist": rating_hist,
    "last_updated": datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
}

with open("cf_data.json", "w") as f:
    json.dump(data, f)

print("Generated heatmap.svg, rating_chart.png, cf_data.json")
