import streamlit as st
import pandas as pd
import glob
import os
from collections import defaultdict
from google.colab import drive

# Set page to wide for a better leaderboard view
st.set_page_config(page_title="College Baseball RPI Live", layout="wide")

def calculate_rpi():
    # --- YOUR EXACT LOGIC ---
    folder_path = '/content/drive/MyDrive/College Baseball Games/'
    file_pattern = os.path.join(folder_path, 'cbase_games_*.csv')
    game_files = glob.glob(file_pattern)

    if not game_files:
        return None

    records = defaultdict(lambda: {'wins': 0, 'losses': 0, 'opponents': []})

    for file in game_files:
        df = pd.read_csv(file)
        for _, row in df.iterrows():
            away = str(row['Away Team']).strip()
            home = str(row['Home Team']).strip()
            score_str = str(row['Final Score']).strip()
            winner = away if score_str.startswith(away) else (home if score_str.startswith(home) else None)
            if not winner: continue

            records[away]['opponents'].append(home)
            records[home]['opponents'].append(away)
            if winner == away:
                records[away]['wins'] += 1
                records[home]['losses'] += 1
            else:
                records[home]['wins'] += 1
                records[away]['losses'] += 1

    wp = {t: d['wins']/(d['wins']+d['losses']) for t, d in records.items() if (d['wins']+d['losses']) > 0}
    owp = {t: sum(wp[o] for o in d['opponents'] if o in wp)/len(d['opponents']) for t, d in records.items() if d['opponents']}
    oowp = {t: sum(owp[o] for o in d['opponents'] if o in owp)/len(d['opponents']) for t, d in records.items() if d['opponents']}

    final_results = []
    for team in records:
        score = (wp.get(team, 0) * 0.4) + (owp.get(team, 0) * 0.4) + (oowp.get(team, 0) * 0.2)
        final_results.append({
            'Team': team,
            'Record': f"{records[team]['wins']}-{records[team]['losses']}",
            'RPI': round(score, 5),
            'WP': round(wp.get(team, 0), 4),
            'OWP': round(owp.get(team, 0), 4),
            'OOWP': round(oowp.get(team, 0), 4)
        })
    
    return pd.DataFrame(final_results).sort_values(by='RPI', ascending=False).reset_index(drop=True)

# --- WEB INTERFACE ---
st.title("⚾ Real-Time College Baseball RPI Leaderboard")
st.markdown("Rankings are calculated live from game-by-game data.")

# Run the calculation
with st.spinner('Updating rankings from Google Drive...'):
    rpi_df = calculate_rpi()

if rpi_df is not None:
    # Search Filter
    search_query = st.text_input("Search for a team:")
    if search_query:
        rpi_df = rpi_df[rpi_df['Team'].str.contains(search_query, case=False)]

    # Display the table
    st.dataframe(
        rpi_df, 
        use_container_width=True, 
        hide_index=True,
        column_config={
            "RPI": st.column_config.NumberColumn("RPI", format="%.5f"),
            "WP": st.column_config.NumberColumn("WP", format="%.3f"),
            "OWP": st.column_config.NumberColumn("OWP", format="%.4f"),
            "OOWP": st.column_config.NumberColumn("OOWP", format="%.4f"),
        }
    )
else:
    st.error("Could not find any game files in Google Drive. Check your folder path.")
