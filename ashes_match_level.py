import json
import pandas as pd
import os
from glob import glob

def load_test_matches(folder):
    records = []

    for file in glob(os.path.join(folder, "*.json")):
        with open(file, "r", encoding="utf-8") as f:
            data = json.load(f)

        info = data["info"]

        # Match date (first day)
        date = info["dates"][0]

        # Teams
        teams = info["teams"]

        # Venue
        venue = info.get("venue", None)

        # Outcome
        outcome = info.get("outcome", {})
        winner = outcome.get("winner", None)
        if "result" in outcome:
            result = outcome["result"]
        elif winner:
            result = "win"
        else:
            result = None

        # Innings data
        innings = data.get("innings", [])

        # Compute runs and wickets per team
        team_stats = {team: {"runs": 0, "wickets": 0} for team in teams}
        for inn in innings:
            team = inn["team"]
            runs = wickets = 0
            for over in inn.get("overs", []):
                for ball in over.get("deliveries", []):
                    runs += ball.get("runs", {}).get("total", 0)
                    if "wicket" in ball:
                        wickets += 1
            team_stats[team]["runs"] += runs
            team_stats[team]["wickets"] += wickets

        # Build row for each team
        for team in teams:
            opponent = teams[1] if team == teams[0] else teams[0]

            # Determine result for this team
            if winner:
                team_result = "Win" if team == winner else "Loss"
            elif result in ["draw", "tie", "no result"]:
                team_result = result
            else:
                team_result = None

            records.append({
                "match_id": os.path.basename(file),
                "date": date,
                "team": team,
                "opponent": opponent,
                "venue": venue,
                "runs_scored": team_stats[team]["runs"],
                "wickets_lost": team_stats[team]["wickets"],
                "result": team_result
            })

    return pd.DataFrame(records)


big_df = load_test_matches(r"C:/Users/SCS/Desktop/python101/Ashes/Test_Matches")
big_df["date"] = pd.to_datetime(big_df["date"])
big_df = big_df.sort_values("date").reset_index(drop=True)


def compute_form(df):
    # Compute opponent stats
    df['runs_conceded'] = None
    df['wickets_taken'] = None

    for idx, row in df.iterrows():
        opponent_row = df[(df['match_id'] == row['match_id']) & (df['team'] == row['opponent'])]
        if not opponent_row.empty:
            df.at[idx, 'runs_conceded'] = opponent_row['runs_scored'].values[0]
            df.at[idx, 'wickets_taken'] = opponent_row['wickets_lost'].values[0]

    form_rows = []

    for team in df['team'].unique():
        team_matches = df[df['team'] == team].sort_values("date").reset_index(drop=True)

        # Take last 10 matches from the tail
        last10 = team_matches.tail(10)

        # Compute features for the last 10 matches
        win_rate_last10 = last10['result'].apply(lambda x: 1 if x == "Win" else 0).mean()
        avg_runs_scored_last10 = last10['runs_scored'].mean()
        avg_runs_conceded_last10 = last10['runs_conceded'].mean()
        avg_wickets_taken_last10 = last10['wickets_taken'].mean()

        # Assign same value for all matches (or just the most recent match)
        for _, current in team_matches.iterrows():
            form_rows.append({
                "match_id": current['match_id'],
                "team": team,
                "win_rate_last10": win_rate_last10,
                "avg_runs_scored_last10": avg_runs_scored_last10,
                "avg_runs_conceded_last10": avg_runs_conceded_last10,
                "avg_wickets_taken_last10": avg_wickets_taken_last10
            })

    form_df = pd.DataFrame(form_rows)
    return form_df


form_features = compute_form(big_df)
print(form_features.tail())
