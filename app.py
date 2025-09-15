import streamlit as st
import pandas as pd
import re

st.set_page_config(page_title="Intern Project Dashboard", layout="wide")
st.title("📊 Intern Project Analysis Dashboard")

# Function to clean text for joining
def clean_text(series):
    return series.astype(str).str.strip().str.lower().str.replace(r'[^a-z0-9]', '', regex=True)

uploaded_file = st.file_uploader("📁 Upload Excel File", type=["xlsx"])

if uploaded_file:
    try:
        # Load sheets
        df_emp = pd.read_excel(uploaded_file, sheet_name="Employee detail")
        df_proj = pd.read_excel(uploaded_file, sheet_name="Project details")
        df_hours = pd.read_excel(uploaded_file, sheet_name="Total Hours Prev")

        # Clean column names
        df_emp.columns = df_emp.columns.str.strip()
        df_proj.columns = df_proj.columns.str.strip()
        df_hours.columns = df_hours.columns.str.strip()

        # Clean join keys
        df_emp["Name_clean"] = clean_text(df_emp["Name"])
        df_proj["Project_clean"] = clean_text(df_proj["Project"])
        df_hours["Name_clean"] = clean_text(df_hours["Name"])
        df_hours["Project_clean"] = clean_text(df_hours["Project"])

        # Convert types
        df_hours["Hours"] = pd.to_numeric(df_hours["Hours"], errors="coerce")
        df_hours["Date"] = pd.to_datetime(df_hours["Date"], errors="coerce")
        df_emp["Salary"] = pd.to_numeric(df_emp["Salary"], errors="coerce")

        # Merge Hours + Employee
        merged = pd.merge(df_hours, df_emp, on="Name_clean", how="left", suffixes=("", "_emp"))

        # Merge + Project
        if "Year" in df_hours.columns and "Year" in df_proj.columns:
            merged = pd.merge(merged, df_proj, on=["Project_clean", "Year"], how="left", suffixes=("", "_proj"))

        # Compute Hourly Wage from Salary (Assuming 20 hrs/week * 16 weeks = 320 hrs/semester)
        merged["Hourly Wage"] = merged["Salary"] / 320
        merged["Computed Wage"] = merged["Hourly Wage"] * merged["Hours"]

        # Sidebar Filters
        with st.sidebar:
            st.header("🔍 Filters")
            interns = st.multiselect("Intern(s)", sorted(merged["Name"].dropna().unique()))
            projects = st.multiselect("Project(s)", sorted(merged["Project"].dropna().unique()))
            years = st.multiselect("Year(s)", sorted(merged["Year"].dropna().unique()))
            terms = st.multiselect("Term(s)", sorted(merged["Term"].dropna().unique()))
            domains = st.multiselect("Domain(s)", sorted(merged["Domain"].dropna().unique()))
            genders = st.multiselect("Sex", sorted(merged["Sex"].dropna().unique()))
            levels = st.multiselect("Undergrad/Grad", sorted(merged["Undergrad/grad"].dropna().unique()))
            progress = st.multiselect("Project Progress", sorted(merged["Project progress"].dropna().unique()))
            production = st.multiselect("Production Status", sorted(merged["Production"].dropna().unique()))

        # Apply filters
        filtered = merged.copy()
        if interns: filtered = filtered[filtered["Name"].isin(interns)]
        if projects: filtered = filtered[filtered["Project"].isin(projects)]
        if years: filtered = filtered[filtered["Year"].isin(years)]
        if terms: filtered = filtered[filtered["Term"].isin(terms)]
        if domains: filtered = filtered[filtered["Domain"].isin(domains)]
        if levels: filtered = filtered[filtered["Undergrad/grad"].isin(levels)]
        if progress: filtered = filtered[filtered["Project progress"].isin(progress)]
        if production: filtered = filtered[filtered["Production"].isin(production)]

        # Summary Metrics
        st.subheader("📈 Summary Metrics")
        if not filtered.empty:
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Total Interns", filtered["Name"].nunique())
            col2.metric("Total Projects", filtered["Project"].nunique())
            col3.metric("Total Hours", int(filtered["Hours"].sum(skipna=True)))
            col4.metric("Total Cost ($)", round(filtered["Computed Wage"].sum(skipna=True), 2))

            # Visualizations
            st.subheader("📊 Visual Insights")

            # Cost per Intern
            st.markdown("**💰 Total Cost per Intern**")
            cost_intern = filtered.groupby("Name")["Computed Wage"].sum().reset_index()
            st.bar_chart(cost_intern.set_index("Name"))

            # Cost per Project
            st.markdown("**📚 Total Cost per Project**")
            cost_project = filtered.groupby("Project")["Computed Wage"].sum().reset_index()
            st.bar_chart(cost_project.set_index("Project"))

            # Cost per Semester
            st.markdown("**📆 Total Cost per Semester**")
            cost_sem = filtered.groupby(["Term", "Year"])["Computed Wage"].sum().reset_index()
            cost_sem["Semester"] = cost_sem["Term"].astype(str) + " " + cost_sem["Year"].astype(str)
            st.bar_chart(cost_sem.set_index("Semester")["Computed Wage"])

            # Project Progress
            if "Project progress" in filtered.columns:
                st.markdown("**🚦 Project Progress Breakdown**")
                st.bar_chart(filtered["Project progress"].value_counts())

            # Production Status
            if "Production" in filtered.columns:
                st.markdown("**🚀 Production Status**")
                st.bar_chart(filtered["Production"].value_counts())

            # Project Type
            if "Project Type" in filtered.columns:
                st.markdown("**🧪 Project Types**")
                st.bar_chart(filtered["Project Type"].value_counts())

            # Table
            st.subheader("📄 Filtered Data Table")
            filtered_display = filtered.drop(columns=["Name_clean", "Project_clean"], errors="ignore").reset_index(drop=True)
            st.dataframe(filtered_display, use_container_width=True)

            # Detailed Cost per Intern per Project
            st.subheader("💵 Cost Breakdown per Project per Intern")
            cost_breakdown = (
                filtered.groupby(["Project", "Name"])
                .agg(
                    Total_Hours=("Hours", "sum"),
                    Hourly_Wage=("Hourly Wage", "first"),
                    Total_Cost=("Computed Wage", "sum")
                )
                .reset_index()
            )
            st.dataframe(cost_breakdown, use_container_width=True)

            # Download Button
            csv = filtered_display.to_csv(index=False).encode("utf-8")
            st.download_button("📥 Download Filtered Data", csv, "filtered_data.csv", "text/csv")

        else:
            st.warning("No data available for the selected filters.")

    except Exception as e:
        st.error(f"❌ Error: {e}")
