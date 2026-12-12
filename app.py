import pandas as pd
import streamlit as st

st.set_page_config(page_title="Teacher Finder", layout="wide")
st.title("Teacher Finder")

REQUIRED = {"name", "location", "phone", "subjects"}


@st.cache_data
def load_data(source):
    df = pd.read_csv(source, dtype=str).fillna("")
    df.columns = [c.strip().lower() for c in df.columns]
    missing = REQUIRED - set(df.columns)
    if missing:
        raise ValueError(f"Missing column(s): {', '.join(sorted(missing))}")
    # Subjects are stored in one cell, separated by ";" (e.g. "Math;Physics")
    df["subject_list"] = df["subjects"].apply(
        lambda s: [x.strip() for x in s.split(";") if x.strip()]
    )
    # Digits-only phone, used for searching regardless of dashes/spaces
    df["phone_digits"] = df["phone"].str.replace(r"\D", "", regex=True)
    return df


# ---------- Data source ----------
st.sidebar.header("Data")
uploaded = st.sidebar.file_uploader("Upload your own CSV", type="csv")
st.sidebar.caption("Columns needed: name, location, phone, subjects (separate multiple subjects with ;)")

try:
    df = load_data(uploaded if uploaded else "teachers.csv")
except Exception as e:
    st.error(f"Could not load data: {e}")
    st.stop()

# ---------- Filters ----------
st.sidebar.header("Filters")

locations = st.sidebar.multiselect("Location", sorted(df["location"].unique()))

all_subjects = sorted({s for lst in df["subject_list"] for s in lst})
subjects = st.sidebar.multiselect("Subjects taught", all_subjects)
match_mode = st.sidebar.radio(
    "Subject match",
    ["Any of the selected", "All of the selected"],
    disabled=len(subjects) < 2,
)

phone_query = st.sidebar.text_input("Phone number contains")

# ---------- Apply filters ----------
result = df

if locations:
    result = result[result["location"].isin(locations)]

if subjects:
    if match_mode.startswith("All"):
        mask = result["subject_list"].apply(lambda lst: all(s in lst for s in subjects))
    else:
        mask = result["subject_list"].apply(lambda lst: any(s in lst for s in subjects))
    result = result[mask]

if phone_query:
    digits = "".join(ch for ch in phone_query if ch.isdigit())
    if digits:
        result = result[result["phone_digits"].str.contains(digits, regex=False)]

# ---------- Output ----------
st.subheader(f"{len(result)} teacher(s) found")
show = result[["name", "location", "phone", "subjects"]]
st.dataframe(show, use_container_width=True, hide_index=True)

st.download_button(
    "Download results as CSV",
    show.to_csv(index=False),
    "filtered_teachers.csv",
    "text/csv",
)
