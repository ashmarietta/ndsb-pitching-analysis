import streamlit as st
import pandas as pd
from io import BytesIO

# 🔗 Import your engine
from report_functions import (
    prepare_game_data,
    pitcher_summary,
    inning_breakdown,
    outcomes_in_pitchers_counts,
    bts_ratio
)

# -----------------------------
# App setup
# -----------------------------
st.set_page_config(
    page_title="Softball Pitching Game Report",
    layout="wide"
)

st.title("Softball Pitching Game Report")
st.write(
    "Upload the Excel file with a GAME_DATA sheet. "
    "The app will generate a coach-ready pitching report."
)

# -----------------------------
# Upload file
# -----------------------------
uploaded = st.file_uploader(
    "Upload GAME_DATA Excel file (.xlsx)",
    type=["xlsx"]
)

if not uploaded:
    st.info("Please upload a GAME_DATA Excel file to begin.")
    st.stop()

# -----------------------------
# Read Excel
# -----------------------------
try:
    xls = pd.ExcelFile(uploaded)
except Exception as e:
    st.error("Could not read the Excel file.")
    st.stop()

if "GAME_DATA" not in xls.sheet_names:
    st.error("Sheet named 'GAME_DATA' not found.")
    st.stop()

raw_df = pd.read_excel(xls, sheet_name="GAME_DATA")

st.subheader("Preview: GAME_DATA")
st.dataframe(raw_df.head(25), use_container_width=True)

# -----------------------------
# Run pipeline
# -----------------------------
if st.button("Generate Pitching Report"):
    try:
        df = prepare_game_data(raw_df)

        st.success("Game data processed successfully!")

        # -------------------------
        # Pitcher summary preview
        # -------------------------
        summary_df = pitcher_summary(df)

        st.subheader("Pitcher Summary")
        st.dataframe(summary_df, use_container_width=True)

        # -------------------------
        # Build Excel output
        # -------------------------
        output = BytesIO()

        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            # README
            readme = pd.DataFrame({
                "Pitching Report": [
                    "Upload GAME_DATA.xlsx → Download this report.",
                    "Counts, leadoff batters, and QABs are calculated automatically.",
                    "Sheets: PITCHER_SUMMARY, INNING_BREAKDOWN, COUNTS_OUTCOMES, BALL_STRIKE_PROFILE."
                ]
            })
            readme.to_excel(writer, sheet_name="README", index=False)

            summary_df.to_excel(writer, sheet_name="PITCHER_SUMMARY", index=False)
            inning_breakdown(df).to_excel(writer, sheet_name="INNING_BREAKDOWN", index=False)
            outcomes_in_pitchers_counts(df).to_excel(writer, sheet_name="COUNTS_OUTCOMES", index=False)
            bts_ratio(df).to_excel(writer, sheet_name="BALL_STRIKE_PROFILE", index=False)
            df.to_excel(writer, sheet_name="RAW_GAME_DATA", index=False)

        st.download_button(
            label="Download Excel Report",
            data=output.getvalue(),
            file_name="Pitching_Game_Report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    except Exception as e:
        st.error("Something went wrong while generating the report.")
        st.exception(e)