# services/contest_api.py
# services/contest_api.py
import requests
from datetime import datetime

# ⏱ Common config
ONE_MONTH = 30 * 24 * 3600

# Leetcode
def get_leetcode_contests():
    try:
        url = "https://leetcode.com/graphql"

        query = {
            "query": """
            query {
              allContests {
                title
                startTime
              }
            }
            """
        }

        response = requests.post(url, json=query, timeout=5)
        data = response.json()

        contests = data["data"]["allContests"]

        now = datetime.now().timestamp()
        one_month = 30 * 24 * 3600

        upcoming = []

        for c in contests:
            start = c["startTime"]

            if 0 < (start - now) <= one_month:
                upcoming.append({
                    "name": c["title"],
                    "site": "LC",
                    "start": start
                })

        return upcoming

    except Exception as e:
        print("LC ERROR:", e)
        return []

# 🟦 Codeforces (REAL API)
def get_codeforces_contests():
    try:
        url = "https://codeforces.com/api/contest.list"
        response = requests.get(url, timeout=5)
        data = response.json()

        contests = data["result"]

        now = datetime.now().timestamp()
        upcoming = []

        for c in contests:
            if c["phase"] == "BEFORE":
                if 0 < (c["startTimeSeconds"] - now) <= ONE_MONTH:
                    upcoming.append({
                        "name": c["name"],
                        "site": "CF",
                        "start": c["startTimeSeconds"]
                    })

        return upcoming

    except Exception as e:
        print("CF ERROR:", e)
        return []


# 🟨 CodeChef (TEMP – simulated)
def get_codechef_contests():
    now = int(datetime.now().timestamp())

    return [
        {
            "name": "CodeChef Starters",
            "site": "CC",
            "start": now + 7200  # 2 hours later
        }
    ]


# 🟥 AtCoder (TEMP – simulated)
def get_atcoder_contests():
    try:
        url = "https://atcoder.jp/contests/"
        response = requests.get(url, timeout=5)
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(response.text, "html.parser")

        table = soup.find("table", {"class": "table-default"})
        rows = table.find_all("tr")[1:]  # skip header

        now = datetime.now()
        one_month = 30 * 24 * 3600

        contests = []

        for row in rows:
            cols = row.find_all("td")

            if len(cols) < 2:
                continue

            # time is in JST → convert later if needed
            time_str = cols[0].text.strip()
            name = cols[1].text.strip()

            try:
                start_time = datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")
                timestamp = start_time.timestamp()

                if 0 < (timestamp - datetime.now().timestamp()) <= one_month:
                    contests.append({
                        "name": name,
                        "site": "AC",
                        "start": timestamp
                    })
            except:
                continue

        return contests[:5]

    except Exception as e:
        print("AC ERROR:", e)
        return []

# 🧠 Master function (THIS is what main.py uses)
def get_all_contests():
    contests = []

    contests += get_codeforces_contests()
    contests += get_codechef_contests()
    contests += get_atcoder_contests()
    contests += get_leetcode_contests()

    # sort by start time
    contests.sort(key=lambda x: x["start"])

    return contests