import io
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

st.set_page_config(page_title="Vizit", layout="wide")

st.title("Vizit – Grade-Level Heatmap")

st.write(
    "Upload your assessment data, choose a grouping column "
    "(like Grade Level) and one or more score columns. "
    "Vizit will show a heatmap of **average scores by grade** "
    "and let you download both charts and summary tables."
)

uploaded_file = st.file_uploader(
    "Upload a CSV or Excel file",
    type=["csv", "xlsx", "xls"]
)

if uploaded_file is not None:
    # --- 1. Read file ---
    if uploaded_file.name.lower().endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_excel(uploaded_file)

    st.subheader("Step 1: Preview your data")
    st.dataframe(df.head())

    # --- 2. Grouping + subject presets + score columns ---
    st.subheader("Step 2: Choose how to group and what to average")

    # Grouping column (Grade Level, School, Teacher, etc.)
    group_col = st.selectbox(
        "Group by (for WY-TOPP, choose Grade or Grade Level):",
        options=df.columns
    )

    # Subject presets: used only to suggest defaults
    SUBJECT_PATTERNS = {
        "None (manual)": [],
        "Math": ["Math", "WY-TOPP Math"],
        "ELA": ["Reading", "ELA", "WY-TOPP Reading / ELA"],
        "Science": ["Science", "WY-TOPP Science"],
    }

    subject_choice = st.selectbox(
        "Subject preset (optional):",
        options=list(SUBJECT_PATTERNS.keys()),
        index=0,
        help="Choose a subject to auto-select common columns, or 'None (manual)' to pick columns yourself."
    )

    # Candidate score columns = everything except the grouping column
    candidate_cols = [c for c in df.columns if c != group_col]

    # Suggest defaults based on subject patterns
    patterns = SUBJECT_PATTERNS[subject_choice]
    if patterns:
        suggested_default = [
            c for c in candidate_cols
            if any(pat in str(c) for pat in patterns)
        ]
    else:
        suggested_default = []

    value_cols = st.multiselect(
        "Score columns to include (scale scores and subscores):",
        options=candidate_cols,
        default=suggested_default or candidate_cols[:2],
    )

    if group_col and value_cols:
        st.subheader("Step 3: Grade-level averages")

        # --- 3. Build numeric summary safely ---
        df_scores = df[[group_col] + value_cols].copy()

        # Force selected score columns to numeric
        for col in value_cols:
            df_scores[col] = pd.to_numeric(df_scores[col], errors="coerce")

        # Group by and average
        summary = (
            df_scores.groupby(group_col)[value_cols]
                     .mean()
                     .round(1)
        )

        st.write("Grade-level summary table (used for the heatmap):")
        st.dataframe(summary)

        if summary.empty:
            st.warning("The summary table is empty. Check that your data are numeric.")
        else:
            # --- 4. Heatmap with numeric annotations ---
            fig, ax = plt.subplots(figsize=(10, 6))
            data = summary.values
            im = ax.imshow(data, aspect="auto")

            # Axes
            ax.set_xticks(np.arange(len(summary.columns)))
            ax.set_xticklabels(summary.columns, rotation=90)
            ax.set_yticks(np.arange(len(summary.index)))
            ax.set_yticklabels(summary.index.astype(str))

            ax.set_xlabel("Test / Subtest")
            ax.set_ylabel(group_col)
            ax.set_title(f"Average scores by {group_col}")

            cbar = fig.colorbar(im)
            cbar.set_label("Average Score")

            # Annotate each cell with numeric value
            for i in range(data.shape[0]):
                for j in range(data.shape[1]):
                    val = data[i, j]
                    if np.isnan(val):
                        continue
                    ax.text(j, i, f"{val:.0f}",
                            ha="center", va="center",
                            color="black", fontsize=8)

            st.pyplot(fig)

            # --- 5. Download heatmap as PNG ---
            png_buf = io.BytesIO()
            fig.savefig(png_buf, format="png", bbox_inches="tight")
            png_buf.seek(0)

            st.download_button(
                label="Download heatmap as PNG",
                data=png_buf,
                file_name="vizit_grade_heatmap.png",
                mime="image/png"
            )

            # --- 6. Multi-sheet Excel export ---
            excel_buf = io.BytesIO()
            with pd.ExcelWriter(excel_buf, engine="openpyxl") as writer:
                # Main sheet
                summary.to_excel(writer, sheet_name="Summary_Selected")

                # Subject-specific sheets
                for subj_name, pats in SUBJECT_PATTERNS.items():
                    if subj_name == "None (manual)":
                        continue
                    subj_cols = [
                        c for c in df_scores.columns
                        if c != group_col and any(pat in str(c) for pat in pats)
                    ]
                    if not subj_cols:
                        continue
                    subj_summary = (
                        df_scores[[group_col] + subj_cols]
                        .groupby(group_col)
                        .mean()
                        .round(1)
                    )
                    subj_summary.to_excel(writer, sheet_name=f"Summary_{subj_name}")

            excel_buf.seek(0)

            st.download_button(
                label="Download Excel summaries",
                data=excel_buf,
                file_name="vizit_summaries.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

    else:
        st.info("Select a grouping column and at least one score column.")
else:
    st.info("Upload a CSV or Excel file to get started.")
