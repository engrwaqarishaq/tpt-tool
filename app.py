from flask import Flask, request, render_template_string, send_file
import requests
from bs4 import BeautifulSoup
from pytrends.request import TrendReq
import pandas as pd
import time
import io

app = Flask(__name__)
stored_results = []

HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8" />
    <title>TPT Keyword Research Tool</title>
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <style>
        body { font-family: Arial, Helvetica, sans-serif; padding: 20px; max-width: 980px; margin: auto; }
        input[type=text] { width: 60%; padding: 8px; margin-right: 8px; }
        button { padding: 8px 12px; }
        table { width: 100%; border-collapse: collapse; margin-top: 16px; }
        table, th, td { border: 1px solid #ddd; }
        th, td { padding: 10px; text-align: left; }
        th { cursor: pointer; background: #f7f7f7; }
        a.button { display: inline-block; padding: 8px 10px; background:#2d89ef; color: white; text-decoration: none; border-radius:4px; margin-top:8px; }
        .note { color:#555; font-size:0.9em; margin-top:8px; }
        .small { font-size:0.85em; color:#666; }
    </style>
    <script>
    function sortTable(n) {
      var table, rows, switching, i, x, y, shouldSwitch, dir, switchcount = 0;
      table = document.getElementById("dataTable");
      switching = true;
      dir = "asc";
      while (switching) {
        switching = false;
        rows = table.rows;
        for (i = 1; i < (rows.length - 1); i++) {
          shouldSwitch = false;
          x = rows[i].getElementsByTagName("TD")[n];
          y = rows[i + 1].getElementsByTagName("TD")[n];
          var xv = isNaN(x.innerHTML) ? x.innerHTML.toLowerCase() : Number(x.innerHTML);
          var yv = isNaN(y.innerHTML) ? y.innerHTML.toLowerCase() : Number(y.innerHTML);
          if (dir == "asc") {
            if (xv > yv) { shouldSwitch = true; break; }
          } else if (dir == "desc") {
            if (xv < yv) { shouldSwitch = true; break; }
          }
        }
        if (shouldSwitch) {
          rows[i].parentNode.insertBefore(rows[i + 1], rows[i]);
          switching = true;
          switchcount ++;
        } else {
          if (switchcount == 0 && dir == "asc") {
            dir = "desc";
            switching = true;
          }
        }
      }
    }
    </script>
</head>
<body>
    <h1>TPT Keyword Research (Demand vs Competition)</h1>
    <p class="small">Type a seed keyword to get TPT autocomplete suggestions, competition (listings), Google Trends demand, and an Opportunity Score.</p>
    <form method="get">
        <input type="text" name="q" placeholder="Enter keyword (e.g., math games)" required value="{{ keyword | default('') }}">
        <button type="submit">Search</button>
        {% if results %}
            <a class="button" href="/export">Export CSV</a>
        {% endif %}
    </form>
    {% if results %}
        <h2>Results for '{{ keyword }}'</h2>
        <table id="dataTable">
            <tr>
                <th onclick="sortTable(0)">Keyword</th>
                <th onclick="sortTable(1)">Competition</th>
                <th onclick="sortTable(2)">Demand</th>
                <th onclick="sortTable(3)">Opportunity Score</th>
            </tr>
            {% for r in results %}
            <tr>
                <td>{{ r[0] }}</td>
                <td>{{ r[1] }}</td>
                <td>{{ r[2] }}</td>
                <td>{{ r[3] }}</td>
            </tr>
            {% endfor %}
        </table>
        <p class="note">Opportunity Score = (Demand ÷ (Competition + 1)) × 1000 — higher is better.</p>
    {% endif %}
    <hr>
    <p class="small">Notes: This demo uses public TPT autocomplete and scrapes TPT search result pages. Google Trends queries use <code>pytrends</code> and may be rate-limited. For production, consider caching results and adding API keys or quotas.</p>
</body>
</html>
"""

def get_tpt_suggestions(keyword):
    url = f"https://www.teacherspayteachers.com/searchSuggestions/suggest?term={keyword}"
    try:
        r = requests.get(url, timeout=10)
        if r.ok:
            return [s.get("term") for s in r.json() if s.get("term")]
    except Exception:
        pass
    return []

def get_tpt_results_count(keyword):
    # TPT uses a search results page that shows a result count; we attempt to scrape it.
    search_url = f"https://www.teacherspayteachers.com/Browse/Search:{keyword.replace(' ', '%20')}"
    try:
        r = requests.get(search_url, timeout=10)
        if r.ok:
            soup = BeautifulSoup(r.text, "html.parser")
            result_text = soup.find("span", {"class": "tpt-search-result-count"})
            if result_text:
                num = ''.join(filter(str.isdigit, result_text.text))
                return int(num) if num else 0
    except Exception:
        pass
    return 0

def get_google_trends_score(keyword):
    try:
        pytrends = TrendReq(hl='en-US', tz=360)
        pytrends.build_payload([keyword], timeframe='today 12-m')
        data = pytrends.interest_over_time()
        if not data.empty:
            # Use mean of last 12 months as demand score (0-100 scaled)
            return int(data[keyword].mean())
    except Exception:
        pass
    return 0

@app.route("/", methods=["GET"])
def home():
    global stored_results
    keyword = request.args.get("q", "").strip()
    results = []
    if keyword:
        suggestions = get_tpt_suggestions(keyword)
        # Deduplicate while preserving order
        seen = set()
        suggestions = [s for s in suggestions if not (s in seen or seen.add(s))]
        for s in suggestions:
            comp = get_tpt_results_count(s)
            demand = get_google_trends_score(s)
            # Opportunity formula — add 1 to competition to avoid div-by-zero
            opp_score = round((demand / (comp + 1)) * 1000, 2) if (comp is not None) else demand * 10
            results.append((s, comp, demand, opp_score))
            # polite pause to reduce chance of rate limits
            time.sleep(1)
        stored_results = results
    return render_template_string(HTML, keyword=keyword, results=stored_results)

@app.route("/export")
def export_csv():
    if not stored_results:
        return "No data to export"
    df = pd.DataFrame(stored_results, columns=["Keyword", "Competition", "Demand", "Opportunity Score"])
    output = io.StringIO()
    df.to_csv(output, index=False)
    output.seek(0)
    return send_file(io.BytesIO(output.getvalue().encode()), mimetype="text/csv", as_attachment=True, download_name="tpt_research.csv")

if __name__ == "__main__":
    # Use port 5000 by default; in production platforms the PORT env var is often used.
    app.run(host="0.0.0.0", port=5000, debug=False)
