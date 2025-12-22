import pandas as pd
def _require_leadoff(df):
    if "leadoff" not in df.columns:
        raise KeyError(
            "Column 'leadoff' not found. "
            "Did you forget to run prepare_game_data(df)?"
        )

def pitchers_with_innings(df):
    return (
        df[["pitcher", "inning"]]
        .dropna()
        .drop_duplicates()
        .groupby("pitcher")
        .size()
        .reset_index(name="innings_pitched")
    )

def pitch_count_func(df):
    df = df.copy()
    df["pitch_count"] = (
        df
        .groupby(["inning", "pitcher", "batter_id"])
        .cumcount() + 1
    )
    return df

balls = ["b"]
strikes = ["s", "fb"]

def counts_func(countdf):
    ball = 0
    strike = 0
    counts = []

    for _, row in countdf.sort_values("pitch_count").iterrows():
        counts.append(f"{ball}-{strike}")

        if row["pitch_result"] in balls and ball < 3:
            ball += 1

        elif row["pitch_result"] in strikes and strike < 2:
            strike += 1

    countdf = countdf.copy()
    countdf["count"] = counts
    return countdf

def bts_ratio(df):
    filtered = df[df["pitch_result"].isin(["b", "s", "fb"])].copy()
    filtered["bts_result"] = filtered["pitch_result"].replace({
        "fb": "s"
    })
    bs_ratio = (
        filtered
        .groupby("pitcher")["bts_result"]
        .value_counts()
        .unstack(fill_value=0)
        .reset_index()
    )

    bs_ratio["bts_ratio"] = (
        bs_ratio["b"] / bs_ratio["s"]
    )
    return bs_ratio

def add_leadoff(df):
    df = df.copy()
    df["leadoff"] = False
    df = df.sort_values(["inning", "pitcher", "pitch_count"])

    first_batter = (
        df.groupby(["inning", "pitcher"])["batter_id"]
        .first()
        .reset_index()
    )

    df.loc[
        df.set_index(["inning", "pitcher", "batter_id"]).index.isin(
            first_batter.set_index(["inning", "pitcher", "batter_id"]).index
        ),
        "leadoff"
    ] = True
    return df

def quality_ab(df):
    df = df.copy()
    df["qab"] = (
        df["ab_result"].isin(["bb", "h", "bu", 'hbp','e','buh']) |
        (df["pitch_count"] >= 10)
    )

    return df

def outcomes_in_pitchers_counts(df):
    counts = ["0-1", "0-2", "1-2", "2-2"]

    return (
        df[df["count"].isin(counts)]
        .groupby(["pitcher", "count", "ab_result"])
        .size()
        .reset_index(name="total")
    )

def leadoff_runner_on(df):
    _require_leadoff(df)
    return (
        df[df["leadoff"] & df["ab_result"].isin(["h", "bb", "hbp",'e','buh'])]
        .groupby("pitcher")
        .size()
        .reset_index(name="leadoff_on")
    )

def one_two_three_innings(df):
    innings = (
        df.groupby(["pitcher", "inning"])
        .agg(
            batters=("batter_id", "nunique"),
            outs=("ab_result", lambda x: x.isin(
                ["fbo", "gbo", "fbxo", "k",'bu']
            ).sum())
        )
        .reset_index()
    )

    return (
        innings[(innings["batters"] == 3) & (innings["outs"] == 3)]
        .groupby("pitcher")
        .size()
        .reset_index(name="123_inning")
    )

fp_strike = ["s", "fb"]
def first_pitch_strikes(df):
    return (
        df[(df["pitch_count"] == 1) &
           (df["pitch_result"].isin(fp_strike))]
        .groupby("pitcher")
        .size()
        .reset_index(name="first_pitch_strikes")
    )

def inning_breakdown(df):
    _require_leadoff(df)
    first_pitches = df[df["pitch_count"] == 1]

    summary = (
        first_pitches
        .groupby(["pitcher", "inning"])
        .agg(
            batters_faced=("batter_id", "nunique"),
            first_pitch_strikes=(
                "pitch_result",
                lambda x: x.isin(fp_strike).sum()
            )
        )
        .reset_index()
    )
    summary["fps_rate"] = (
        summary["first_pitch_strikes"] / summary["batters_faced"]
    )
    walks = (
        df[df["ab_result"] == "bb"]
        .groupby(["pitcher", "inning"])
        .size()
        .reset_index(name="walks")
    )
    strikeouts = (
        df[df["ab_result"] == "k"]
        .groupby(["pitcher", "inning"])
        .size()
        .reset_index(name="strikeouts")
    )
    qabs = (
        df[df["qab"]]
        .groupby(["pitcher", "inning"])
        .size()
        .reset_index(name="qabs")
    )
    leadoff_on = (
        df[df["leadoff"] & df["ab_result"].isin(["h",'buh', "bb", "hbp", "e"])]
        .groupby(["pitcher", "inning"])
        .size()
        .reset_index(name="leadoff_on")
    )
    for extra in [walks, strikeouts, qabs, leadoff_on]:
        summary = summary.merge(
            extra,
            on=["pitcher", "inning"],
            how="left"
        )

    return summary.fillna(0)

def total_walks(df):
    return df[df["ab_result"] == "bb"].groupby("pitcher").size().reset_index(name="walks")

def total_strikeouts(df):
    return df[df["ab_result"] == "k"].groupby("pitcher").size().reset_index(name="strikeouts")

def qabs_against(df):
    return df[df["qab"]].groupby("pitcher").size().reset_index(name="qabas")

plevel_func = [
    total_walks,
    total_strikeouts,
    first_pitch_strikes,
    leadoff_runner_on,
    one_two_three_innings,
    qabs_against
]
def pitcher_summary(df):
    summary = pitchers_with_innings(df)

    for func in [
        total_walks,
        total_strikeouts,
        first_pitch_strikes,
        leadoff_runner_on,
        one_two_three_innings,
        qabs_against
    ]:
        summary = summary.merge(func(df), on="pitcher", how="left")

    return summary.fillna(0)

def prepare_game_data(df):
    df = df.copy()
    df["leadoff"] = False
    df = pitch_count_func(df)
    df = (
        df.groupby(["inning", "pitcher", "batter_id"], group_keys=False)
          .apply(counts_func)
          .reset_index(drop=True)
    )
    df = add_leadoff(df)
    df = quality_ab(df)
    return df