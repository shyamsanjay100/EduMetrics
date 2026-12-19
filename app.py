import streamlit as st
import pandas as pd
import plotly.express as px
import sqlite3
import re

from io import BytesIO
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from data_engine import load_dataset, summary_metrics


# ==========================================================
# CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="EduMetrics | Academic Intelligence",
    page_icon="🎓",
    layout="wide"
)

DB_NAME = "edumetrics.db"

PASS_MARK = 40
ATTENDANCE_LIMIT = 75

SEMESTERS = [f"S{i}" for i in range(1, 9)]

GRADE_OPTIONS = [
    "O", "A+", "A", "B+", "B", "C",
    "S", "D", "E", "U", "UA"
]


# ==========================================================
# DATABASE
# ==========================================================

def get_connection():
    return sqlite3.connect(DB_NAME)


def initialize_database():

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS credits (
                department TEXT,
                semester TEXT,
                subject_code TEXT,
                credit REAL,
                PRIMARY KEY (
                    department,
                    semester,
                    subject_code
                )
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS grade_points (
                grade TEXT PRIMARY KEY,
                point REAL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                student_id TEXT,
                subject_code TEXT,
                semester TEXT,
                attended REAL,
                conducted REAL,
                PRIMARY KEY (
                    student_id,
                    subject_code,
                    semester
                )
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                setting TEXT PRIMARY KEY,
                value TEXT
            )
        """)

        existing = pd.read_sql_query(
            "SELECT * FROM grade_points",
            conn
        )

        if existing.empty:

            # Editable starting template.
            # User must verify these against university rules.
            template = {
                "O": 10,
                "A+": 9,
                "A": 8,
                "B+": 7,
                "B": 6,
                "C": 5,
                "S": 10,
                "D": 7,
                "E": 6
            }

            for grade, point in template.items():

                conn.execute(
                    """
                    INSERT OR IGNORE INTO grade_points
                    VALUES (?, ?)
                    """,
                    (grade, point)
                )


initialize_database()

# ---------------- PROFESSIONAL UI/UX DESIGN ----------------

st.markdown("""
<style>

/* =====================================
   GLOBAL THEME
===================================== */

.stApp {
    background: #F5F7FC !important;
    color: #172033 !important;
    font-family: 'Segoe UI', sans-serif !important;
}

[data-testid="stAppViewContainer"] {
    background: #F5F7FC !important;
}

[data-testid="stMain"] {
    background: #F5F7FC !important;
}

.main .block-container {
    padding: 2rem 2.5rem 3rem 2.5rem;
    max-width: 1500px;
}

/* =====================================
   HEADINGS
===================================== */

h1 {
    color: #172554 !important;
    font-size: 2.1rem !important;
    font-weight: 800 !important;
}

h2 {
    color: #1E3A8A !important;
    font-size: 1.6rem !important;
    font-weight: 750 !important;
}

h3, h4, h5, h6 {
    color: #263B65 !important;
    font-weight: 700 !important;
}

/* =====================================
   NORMAL TEXT
===================================== */

p, li, label,
.stMarkdown,
.stText,
.stCaption,
[data-testid="stWidgetLabel"] {
    color: #263449 !important;
}

.stCaption {
    color: #526078 !important;
}

/* =====================================
   SIDEBAR
===================================== */

[data-testid="stSidebar"] {
    background: #FFFFFF !important;
    border-right: 1px solid #E2E8F0 !important;
}

[data-testid="stSidebar"] * {
    color: #24324A !important;
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2 {
    color: #1E3A8A !important;
}

/* =====================================
   METRIC CARDS
===================================== */

[data-testid="stMetric"] {
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 14px !important;
    padding: 18px !important;
    box-shadow: 0 3px 12px rgba(15, 23, 42, 0.05) !important;
}

[data-testid="stMetricLabel"] {
    color: #526078 !important;
}

[data-testid="stMetricValue"] {
    color: #172554 !important;
    font-weight: 800 !important;
}

[data-testid="stMetricDelta"] {
    color: #15803D !important;
}

/* =====================================
   TEXT INPUTS
===================================== */

[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stTextArea"] textarea {
    background: #FFFFFF !important;
    color: #172033 !important;
    -webkit-text-fill-color: #172033 !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 9px !important;
    min-height: 42px !important;
    opacity: 1 !important;
}

[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder {
    color: #64748B !important;
    -webkit-text-fill-color: #64748B !important;
    opacity: 1 !important;
}

/* =====================================
   SELECTBOX
===================================== */

[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div {
    background: #FFFFFF !important;
    color: #172033 !important;
    border-color: #CBD5E1 !important;
}

[data-testid="stSelectbox"] *,
[data-testid="stMultiSelect"] * {
    opacity: 1 !important;
}

[role="listbox"],
[role="option"] {
    background: #FFFFFF !important;
    color: #172033 !important;
}

[role="option"]:hover {
    background: #E8EEFF !important;
}

/* =====================================
   FILE UPLOADER
===================================== */

[data-testid="stFileUploader"] {
    background: #FFFFFF !important;
    border: 1px solid #DCE3EF !important;
    border-radius: 12px !important;
    padding: 12px !important;
}

[data-testid="stFileUploader"] * {
    color: #263449 !important;
    opacity: 1 !important;
}

[data-testid="stFileUploader"] section {
    background: #F8FAFF !important;
    border: 1px dashed #94A3B8 !important;
    border-radius: 10px !important;
}

/* =====================================
   BUTTONS
===================================== */

.stButton button,
.stDownloadButton button {
    background: #4338CA !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 9px !important;
    font-weight: 650 !important;
    padding: 9px 18px !important;
    transition: 0.2s ease;
}

.stButton button:hover,
.stDownloadButton button:hover {
    background: #312E81 !important;
    color: #FFFFFF !important;
    border: none !important;
}

/* =====================================
   ALERTS
===================================== */

[data-testid="stAlert"] {
    border-radius: 10px !important;
    border: 1px solid #D6E3F5 !important;
}

[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] div {
    opacity: 1 !important;
    font-weight: 500 !important;
}

/* =====================================
   DATAFRAMES
===================================== */

[data-testid="stDataFrame"] {
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 12px !important;
}

/* =====================================
   EXPANDERS
===================================== */

[data-testid="stExpander"] {
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 10px !important;
}

[data-testid="stExpander"] summary {
    color: #172554 !important;
    font-weight: 650 !important;
}

/* =====================================
   CHECKBOX & RADIO
===================================== */

[data-testid="stCheckbox"] label,
[data-testid="stRadio"] label {
    color: #263449 !important;
}

/* =====================================
   TABS
===================================== */

.stTabs [data-baseweb="tab-list"] {
    gap: 10px;
    border-bottom: 1px solid #E2E8F0;
}

.stTabs [data-baseweb="tab"] {
    color: #475569 !important;
    font-weight: 600 !important;
}

.stTabs [aria-selected="true"] {
    color: #4338CA !important;
}

/* =====================================
   FORMS
===================================== */

[data-testid="stForm"] {
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 12px !important;
    padding: 20px !important;
}

/* =====================================
   DIVIDERS
===================================== */

hr {
    border-color: #E2E8F0 !important;
}

/* =====================================
   RESPONSIVE DESIGN
===================================== */

@media screen and (max-width: 768px) {

    .main .block-container {
        padding: 1rem !important;
    }

    h1 {
        font-size: 1.6rem !important;
    }

    h2 {
        font-size: 1.3rem !important;
    }

    [data-testid="stMetric"] {
        padding: 12px !important;
    }

}

/* =====================================
   REMOVE UNNECESSARY VISUAL CLUTTER
===================================== */

[data-testid="stDecoration"] {
    display: none !important;
}
/* USER INSTRUCTIONS - WHITE TEXT */

/* Information and guidance messages */
[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] div {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

/* File uploader instructions */
[data-testid="stFileUploader"] section p,
[data-testid="stFileUploader"] section span,
[data-testid="stFileUploader"] section small {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

/* Student name / register number placeholder */
[data-testid="stTextInput"] input::placeholder {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    opacity: 1 !important;
}

/* Help and guidance text */
[data-testid="stTooltipContent"],
[data-testid="stTooltipContent"] * {
    color: #FFFFFF !important;
}


/* GPA AND CGPA HEADINGS ONLY */

h1:has(+ [data-testid="stMarkdownContainer"]),
h2:has(+ [data-testid="stMarkdownContainer"]) {
    color: inherit !important;
}

/* GPA / CGPA text with dedicated classes */
.gpa-title,
.cgpa-title {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}
</style>
""", unsafe_allow_html=True)
# ==========================================================
# DATABASE HELPERS
# ==========================================================

def read_table(table):

    with get_connection() as conn:

        return pd.read_sql_query(
            f"SELECT * FROM {table}",
            conn
        )


def save_credits(data):

    required = {
        "Department",
        "Semester",
        "Subject_Code",
        "Credit"
    }

    if not required.issubset(data.columns):
        raise ValueError(
            "Credit file must contain Department, Semester, "
            "Subject_Code and Credit columns."
        )

    clean = data.copy()

    clean["Credit"] = pd.to_numeric(
        clean["Credit"],
        errors="coerce"
    )

    if clean["Credit"].isna().any():
        raise ValueError("Invalid credit values found.")

    if (clean["Credit"] <= 0).any():
        raise ValueError("Credits must be greater than zero.")

    clean["Semester"] = (
        clean["Semester"].astype(str).str.upper().str.strip()
    )

    clean["Department"] = (
        clean["Department"].astype(str).str.strip()
    )

    clean["Subject_Code"] = (
        clean["Subject_Code"].astype(str).str.strip()
    )

    with get_connection() as conn:

        for _, row in clean.iterrows():

            conn.execute("""
                INSERT INTO credits
                (department, semester, subject_code, credit)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(department, semester, subject_code)
                DO UPDATE SET credit=excluded.credit
            """, (
                row["Department"],
                row["Semester"],
                row["Subject_Code"],
                float(row["Credit"])
            ))


def get_credit(department, semester, subject):

    with get_connection() as conn:

        row = conn.execute("""
            SELECT credit
            FROM credits
            WHERE department=?
            AND semester=?
            AND subject_code=?
        """, (
            str(department),
            str(semester),
            str(subject)
        )).fetchone()

    return float(row[0]) if row else None


def get_grade_points():

    data = read_table("grade_points")

    if data.empty:
        return {}

    return dict(
        zip(data["grade"], data["point"])
    )


def get_latest_attempts(data):

    if data.empty:
        return data.copy()

    temp = data.copy()

    temp["Attempt_Number"] = pd.to_numeric(
        temp["Attempt_Number"],
        errors="coerce"
    ).fillna(1)

    temp = temp.sort_values(
        ["Attempt_Number"],
        kind="stable"
    )

    return temp.drop_duplicates(
        subset=["Student_ID", "Subject_Code", "Semester"],
        keep="last"
    )


# ==========================================================
# GPA ENGINE
# ==========================================================

def calculate_student_gpa(
    student_results,
    department,
    semester,
    grade_points
):

    data = student_results[
        student_results["Semester"].astype(str).str.upper()
        == str(semester).upper()
    ].copy()

    if data.empty:
        return None, "No results available."

    data = get_latest_attempts(data)

    weighted_total = 0
    total_credits = 0
    missing = []

    for _, row in data.iterrows():

        status = str(row["Result_Status"]).strip()

        if status != "Pass":
            continue

        subject = str(row["Subject_Code"]).strip()
        grade = str(row["Grade"]).strip().upper()

        credit = get_credit(
            department,
            semester,
            subject
        )

        point = grade_points.get(grade)

        if credit is None:
            missing.append(f"{subject}: credit missing")
            continue

        if point is None:
            missing.append(f"{subject}: grade point missing")
            continue

        weighted_total += credit * float(point)
        total_credits += credit

    if missing:
        return None, " | ".join(missing)

    if total_credits == 0:
        return None, "No eligible passed subjects with credits."

    return round(weighted_total / total_credits, 2), None


def calculate_cgpa(
    student_results,
    department,
    grade_points
):

    if student_results.empty:
        return None, "No results available."

    if (
        student_results["Semester"]
        .astype(str)
        .str.strip()
        .eq("")
        .any()
    ):
        return None, (
            "Semester information is missing. "
            "CGPA cannot be calculated reliably."
        )

    latest = get_latest_attempts(student_results)

    weighted_total = 0
    total_credits = 0
    missing = []

    for _, row in latest.iterrows():

        if row["Result_Status"] != "Pass":
            continue

        semester = str(row["Semester"]).upper()
        subject = str(row["Subject_Code"]).strip()
        grade = str(row["Grade"]).upper().strip()

        credit = get_credit(
            department,
            semester,
            subject
        )

        point = grade_points.get(grade)

        if credit is None:
            missing.append(
                f"{semester} {subject}: credit missing"
            )
            continue

        if point is None:
            missing.append(
                f"{grade}: grade point missing"
            )
            continue

        weighted_total += credit * float(point)
        total_credits += credit

    if missing:
        return None, " | ".join(missing[:20])

    if total_credits == 0:
        return None, "No eligible credits found."

    return round(weighted_total / total_credits, 2), None


# ==========================================================
# DATA LOADING
# ==========================================================

@st.cache_data(show_spinner=False)
def get_excel_sheets(file_bytes):

    excel = pd.ExcelFile(
        BytesIO(file_bytes)
    )

    return excel.sheet_names


@st.cache_data(show_spinner=False)
def process_dataset(file_bytes, file_name, sheet_name=None):

    extension = file_name.lower().rsplit(".", 1)[-1]

    if extension in ("xlsx", "xls"):

        dataframe = pd.read_excel(
            BytesIO(file_bytes),
            sheet_name=sheet_name or 0
        )

        return load_dataset(
            source=dataframe,
            filename=file_name
        )

    return load_dataset(
        source=file_bytes,
        filename=file_name
    )


def load_default_dataset():

    possible_files = [
        "AI_DS_AM_Results.csv",
        "students.csv",
        "Anna_University_Results.csv"
    ]

    for filename in possible_files:

        try:

            with open(filename, "rb") as file:
                content = file.read()

            return process_dataset(
                content,
                filename
            )

        except FileNotFoundError:
            continue

    raise FileNotFoundError(
        "No default dataset found."
    )


# ==========================================================
# COMMON HELPERS
# ==========================================================

def get_unique_students(students):

    return (
        students
        .drop_duplicates("Student_ID", keep="first")
        .copy()
        .reset_index(drop=True)
    )


def student_label(row):

    return (
        f"{row['Student_Name']} | {row['Student_ID']}"
    )


def get_student_results(results, student_id):

    return results[
        results["Student_ID"].astype(str)
        == str(student_id)
    ].copy()


def show_result_metrics(data):

    metrics = summary_metrics(data)

    a, b, c, d = st.columns(4)

    a.metric("Recorded Results", metrics["recorded_results"])
    b.metric("Pass", metrics["passed"])
    c.metric("Fail", metrics["failed"])
    d.metric("Absent", metrics["absent"])


def make_student_pdf(student, results):

    buffer = BytesIO()

    pdf = canvas.Canvas(
        buffer,
        pagesize=A4
    )

    width, height = A4
    y = height - 50

    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(45, y, "EduMetrics Academic Report")

    y -= 35

    pdf.setFont("Helvetica", 10)

    details = [
        f"Student: {student['Student_Name']}",
        f"Register Number: {student['Student_ID']}",
        f"Department: {student['Department']}"
    ]

    for item in details:
        pdf.drawString(45, y, item)
        y -= 18

    y -= 15

    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(45, y, "Academic Results")

    y -= 22
    pdf.setFont("Helvetica", 9)

    for _, row in results.iterrows():

        text = (
            f"{row['Subject_Code']} | "
            f"{row['Grade']} | "
            f"{row['Result_Status']} | "
            f"{row['Semester']}"
        )

        pdf.drawString(45, y, text[:110])

        y -= 15

        if y < 50:
            pdf.showPage()
            y = height - 50
            pdf.setFont("Helvetica", 9)

    pdf.save()
    buffer.seek(0)

    return buffer


# ==========================================================
# HEADER
# ==========================================================

st.markdown("""
<div class="hero">
    <h1>🎓 EduMetrics</h1>
    <p>Unified Academic Intelligence System</p>
    <span class="small-note">
        Academic Analytics · GPA · CGPA · Arrear Tracking
    </span>
</div>
""", unsafe_allow_html=True)


# ==========================================================
# SIDEBAR
# ==========================================================

PAGES = [
    "Dashboard",
    "Semester Analytics",
    "Subject Analytics",
    "Student Search",
    "Student Profile",
    "Student Comparison",
    "Credit Management",
    "GPA & CGPA Calculator",
    "Individual Arrear History",
    "Department Arrear Analytics",
    "Attendance Management",
    "Academic Progress",
    "Student Ranking",
    "Data Validation",
    "Reports & Downloads",
    "Settings",
    "Raw Data"
]

with st.sidebar:

    st.title("🎓 EduMetrics")

    st.caption("Academic Performance Platform")

    uploaded = st.file_uploader(
        "Upload Academic Dataset",
        type=["csv", "xlsx", "xls"]
    )

    selected_sheet = None

    if uploaded and uploaded.name.lower().endswith(
        (".xlsx", ".xls")
    ):

        try:

            sheets = get_excel_sheets(
                uploaded.getvalue()
            )

            selected_sheet = st.selectbox(
                "Excel Worksheet",
                sheets
            )

        except Exception as error:
            st.error(str(error))

    st.divider()

    page = st.radio(
        "Navigation",
        PAGES
    )

    st.divider()

    st.caption("Supported formats")
    st.write("CSV · XLSX · XLS")
    st.caption("Semester support: S1 to S8")


# ==========================================================
# LOAD DATASET
# ==========================================================

try:

    if uploaded:

        students, results, metadata = process_dataset(
            uploaded.getvalue(),
            uploaded.name,
            selected_sheet
        )

    else:

        students, results, metadata = load_default_dataset()

except FileNotFoundError:

    st.warning(
        "Upload an academic dataset using the sidebar."
    )

    st.info(
        "Supported: Numeric Marks, Semester Grades, "
        "Anna University Long Format."
    )

    st.stop()

except Exception as error:

    st.error(f"Dataset loading failed: {error}")
    st.stop()


# ==========================================================
# DATA PREPARATION
# ==========================================================

students = get_unique_students(students)

dataset_type = metadata["dataset_type"]

semester_available = metadata["has_semester"]
attempts_available = metadata["has_attempts"]

departments = sorted(
    students["Department"]
    .dropna()
    .astype(str)
    .unique()
)

with st.sidebar:

    selected_departments = st.multiselect(
        "Department Filter",
        departments,
        default=departments
    )

filtered_students = students[
    students["Department"].astype(str).isin(
        selected_departments
    )
].copy()

filtered_ids = set(
    filtered_students["Student_ID"].astype(str)
)

filtered_results = results[
    results["Student_ID"].astype(str).isin(
        filtered_ids
    )
].copy()

grade_points = get_grade_points()


# ==========================================================
# DASHBOARD
# ==========================================================

if page == "Dashboard":

    st.header("Academic Dashboard")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Total Students",
        len(filtered_students)
    )

    c2.metric(
        "Total Subjects",
        filtered_results["Subject_Code"].nunique()
    )

    c3.metric(
        "Result Records",
        len(filtered_results)
    )

    c4.metric(
        "Pass Rate",
        f"{summary_metrics(filtered_results)['pass_rate']}%"
    )

    st.divider()

    left, right = st.columns(2)

    with left:

        status_data = (
            filtered_results["Result_Status"]
            .value_counts()
            .reset_index()
        )

        status_data.columns = [
            "Status", "Count"
        ]

        st.plotly_chart(
            px.pie(
                status_data,
                names="Status",
                values="Count",
                title="Result Status Distribution"
            ),
            use_container_width=True
        )

    with right:

        grade_data = (
            filtered_results["Grade"]
            .value_counts()
            .reset_index()
        )

        grade_data.columns = [
            "Grade", "Count"
        ]

        st.plotly_chart(
            px.bar(
                grade_data,
                x="Grade",
                y="Count",
                title="Grade Distribution"
            ),
            use_container_width=True
        )

    st.subheader("Department Overview")

    dept = (
        filtered_results
        .groupby("Department")
        .agg(
            Total=("Result_Status", "count"),
            Pass=("Result_Status", lambda x: (x == "Pass").sum()),
            Fail=("Result_Status", lambda x: (x == "Fail").sum()),
            Absent=("Result_Status", lambda x: (x == "Absent").sum())
        )
        .reset_index()
    )

    st.dataframe(
        dept,
        use_container_width=True,
        hide_index=True
    )


# ==========================================================
# SEMESTER ANALYTICS
# ==========================================================

elif page == "Semester Analytics":

    st.header("Semester Analytics")

    if not semester_available:

        st.warning(
            "This dataset does not contain semester information."
        )

    else:

        semesters = sorted(
            filtered_results["Semester"]
            .dropna()
            .unique()
        )

        semester = st.selectbox(
            "Select Semester",
            semesters
        )

        data = filtered_results[
            filtered_results["Semester"] == semester
        ]

        show_result_metrics(data)

        subject_summary = (
            data.groupby("Subject_Code")
            .agg(
                Total=("Result_Status", "count"),
                Pass=("Result_Status", lambda x: (x == "Pass").sum()),
                Fail=("Result_Status", lambda x: (x == "Fail").sum()),
                Absent=("Result_Status", lambda x: (x == "Absent").sum())
            )
            .reset_index()
        )

        st.dataframe(
            subject_summary,
            use_container_width=True,
            hide_index=True
        )

        st.plotly_chart(
            px.bar(
                subject_summary,
                x="Subject_Code",
                y=["Pass", "Fail", "Absent"],
                barmode="group",
                title=f"{semester} Subject Results"
            ),
            use_container_width=True
        )


# ==========================================================
# SUBJECT ANALYTICS
# ==========================================================

elif page == "Subject Analytics":

    st.header("Subject Analytics")

    subjects = sorted(
        filtered_results["Subject_Code"].unique()
    )

    if subjects:

        subject = st.selectbox(
            "Select Subject",
            subjects
        )

        data = filtered_results[
            filtered_results["Subject_Code"] == subject
        ]

        show_result_metrics(data)

        st.dataframe(
            data,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No subjects found.")


# ==========================================================
# STUDENT SEARCH
# ==========================================================

elif page == "Student Search":

    st.header("Student Search")

    query = st.text_input(
        "Search student name or register number"
    )

    if query:

        mask = (
            filtered_students["Student_Name"]
            .str.contains(query, case=False, na=False)
            |
            filtered_students["Student_ID"]
            .str.contains(query, case=False, na=False)
        )

        st.dataframe(
            filtered_students[mask],
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("Enter a name or register number.")


# ==========================================================
# STUDENT PROFILE
# ==========================================================

elif page == "Student Profile":

    st.header("Student Profile")

    if not len(filtered_students):

        st.warning("No students found.")

    else:

        labels = filtered_students.apply(
            lambda row: student_label(row),
            axis=1
        ).tolist()

        selected = st.selectbox(
            "Select Student",
            labels
        )

        student = filtered_students.iloc[
            labels.index(selected)
        ]

        data = get_student_results(
            filtered_results,
            student["Student_ID"]
        )

        st.subheader(student["Student_Name"])

        st.caption(
            f"Register Number: {student['Student_ID']}"
        )

        st.caption(
            f"Department: {student['Department']}"
        )

        show_result_metrics(data)

        st.subheader("Academic History")

        st.dataframe(
            data,
            use_container_width=True,
            hide_index=True
        )

        if semester_available:

            progress = (
                data.groupby("Semester")
                .agg(
                    Pass=("Result_Status", lambda x: (x == "Pass").sum()),
                    Fail=("Result_Status", lambda x: (x == "Fail").sum()),
                    Absent=("Result_Status", lambda x: (x == "Absent").sum())
                )
                .reset_index()
            )

            st.plotly_chart(
                px.bar(
                    progress,
                    x="Semester",
                    y=["Pass", "Fail", "Absent"],
                    barmode="group"
                ),
                use_container_width=True
            )

        pdf = make_student_pdf(student, data)

        st.download_button(
            "Download Student PDF",
            pdf,
            file_name=f"{student['Student_ID']}_report.pdf",
            mime="application/pdf"
        )


# ==========================================================
# STUDENT COMPARISON
# ==========================================================

elif page == "Student Comparison":

    st.header("Student Comparison")

    labels = filtered_students.apply(
        student_label,
        axis=1
    ).tolist()

    selected = st.multiselect(
        "Select 2 to 5 students",
        labels,
        max_selections=5
    )

    if len(selected) >= 2:

        rows = []

        for label in selected:

            student = filtered_students.iloc[
                labels.index(label)
            ]

            data = get_student_results(
                filtered_results,
                student["Student_ID"]
            )

            metric = summary_metrics(data)

            rows.append({
                "Student": student["Student_Name"],
                "Register Number": student["Student_ID"],
                "Pass": metric["passed"],
                "Fail": metric["failed"],
                "Absent": metric["absent"],
                "Pass Rate": metric["pass_rate"]
            })

        comparison = pd.DataFrame(rows)

        st.dataframe(
            comparison,
            use_container_width=True,
            hide_index=True
        )

        st.plotly_chart(
            px.bar(
                comparison,
                x="Student",
                y=["Pass", "Fail", "Absent"],
                barmode="group"
            ),
            use_container_width=True
        )

    else:

        st.info("Select at least two students.")


# ==========================================================
# CREDIT MANAGEMENT
# ==========================================================

elif page == "Credit Management":

    st.header("Credit Management")

    st.info(
        "Subject credits are stored locally in edumetrics.db "
        "and remain available after restarting the app."
    )

    st.subheader("Add / Update Subject Credit")

    with st.form("credit_form"):

        dept = st.selectbox(
            "Department",
            departments
        )

        semester = st.selectbox(
            "Semester",
            SEMESTERS
        )

        subject = st.text_input(
            "Subject Code"
        )

        credit = st.number_input(
            "Credits",
            min_value=0.5,
            max_value=20.0,
            value=3.0,
            step=0.5
        )

        submitted = st.form_submit_button(
            "Save Credit"
        )

        if submitted:

            if not subject.strip():

                st.error("Enter a subject code.")

            else:

                save_credits(
                    pd.DataFrame([{
                        "Department": dept,
                        "Semester": semester,
                        "Subject_Code": subject.strip(),
                        "Credit": credit
                    }])
                )

                st.success("Credit saved successfully.")

    st.divider()

    st.subheader("Upload Credit Excel / CSV")

    credit_file = st.file_uploader(
        "Upload credit mapping",
        type=["csv", "xlsx"],
        key="credit_upload"
    )

    if credit_file:

        try:

            if credit_file.name.endswith(".csv"):
                credit_data = pd.read_csv(credit_file)
            else:
                credit_data = pd.read_excel(credit_file)

            st.dataframe(credit_data)

            if st.button("Import Credit Mapping"):

                save_credits(credit_data)

                st.success("Credit mappings imported.")

        except Exception as error:

            st.error(str(error))

    st.subheader("Saved Credits")

    saved_credits = read_table("credits")

    st.dataframe(
        saved_credits,
        use_container_width=True,
        hide_index=True
    )


# ==========================================================
# GPA AND CGPA
# ==========================================================

elif page == "GPA & CGPA Calculator":

    st.header("GPA & CGPA Calculator")

    if not semester_available:

        st.warning(
            "This dataset has no semester information. "
            "GPA/CGPA cannot be reliably calculated."
        )

    else:

        labels = filtered_students.apply(
            student_label,
            axis=1
        ).tolist()

        if not labels:

            st.warning("No students available.")

        else:

            selected = st.selectbox(
                "Select Student",
                labels
            )

            student = filtered_students.iloc[
                labels.index(selected)
            ]

            data = get_student_results(
                filtered_results,
                student["Student_ID"]
            )

            st.markdown(
    '<h3 style="color:#FFFFFF !important;">Semester GPA</h3>',
    unsafe_allow_html=True
)

            semester = st.selectbox(
                "Choose Semester",
                SEMESTERS
            )

            if st.button("Calculate GPA"):

                gpa, error = calculate_student_gpa(
                    data,
                    student["Department"],
                    semester,
                    grade_points
                )

                if error:
                    st.error(error)
                else:
                    st.success(
                        f"{semester} GPA: {gpa:.2f}"
                    )

            st.divider()

            st.markdown(
    '<h3 style="color:#FFFFFF !important;">Overall CGPA</h3>',
    unsafe_allow_html=True
)

            if st.button("Calculate CGPA"):

                cgpa, error = calculate_cgpa(
                    data,
                    student["Department"],
                    grade_points
                )

                if error:
                    st.error(error)
                else:
                    st.success(
                        f"CGPA: {cgpa:.2f}"
                    )

            st.caption(
                "GPA and CGPA use weighted credits. "
                "Only passed subjects contribute to the earned-credit "
                "calculation. Verify grade-point rules with your university."
            )


# ==========================================================
# INDIVIDUAL ARREAR HISTORY
# ==========================================================

elif page == "Individual Arrear History":

    st.header("Individual Arrear History")

    labels = filtered_students.apply(
        student_label,
        axis=1
    ).tolist()

    if labels:

        selected = st.selectbox(
            "Select Student",
            labels
        )

        student = filtered_students.iloc[
            labels.index(selected)
        ]

        data = get_student_results(
            filtered_results,
            student["Student_ID"]
        )

        if attempts_available:

            history = data.sort_values(
                "Attempt_Number"
            )

            latest = get_latest_attempts(data)

            pending = latest[
                latest["Result_Status"].isin(
                    ["Fail", "Absent"]
                )
            ]

            cleared = latest[
                latest["Result_Status"] == "Pass"
            ]

            st.metric("Pending Arrears", len(pending))
            st.metric("Cleared Subjects", len(cleared))

            st.subheader("Full Attempt History")

            st.dataframe(
                history,
                use_container_width=True,
                hide_index=True
            )

        else:

            pending = data[
                data["Result_Status"].isin(
                    ["Fail", "Absent"]
                )
            ]

            st.warning(
                "This dataset does not provide attempt history. "
                "Previous arrear clearances cannot be inferred."
            )

            st.metric(
                "Current Fail / Absent Records",
                len(pending)
            )

            st.dataframe(
                data,
                use_container_width=True,
                hide_index=True
            )

    else:

        st.info("No students found.")


# ==========================================================
# DEPARTMENT ARREAR ANALYTICS
# ==========================================================

elif page == "Department Arrear Analytics":

    st.header("Department Arrear Analytics")

    if attempts_available:

        latest = get_latest_attempts(
            filtered_results
        )

    else:

        latest = filtered_results.copy()

    arrears = latest[
        latest["Result_Status"].isin(
            ["Fail", "Absent"]
        )
    ]

    department_summary = (
        arrears.groupby("Department")
        .agg(
            Arrear_Records=("Student_ID", "count"),
            Students=("Student_ID", "nunique"),
            Subjects=("Subject_Code", "nunique")
        )
        .reset_index()
    )

    st.dataframe(
        department_summary,
        use_container_width=True,
        hide_index=True
    )

    st.plotly_chart(
        px.bar(
            department_summary,
            x="Department",
            y="Arrear_Records",
            title="Department-wise Arrear Records"
        ),
        use_container_width=True
    )

    if not attempts_available:

        st.info(
            "This dataset has no attempt history. "
            "These figures represent current fail/absent records, "
            "not confirmed historical pending arrears."
        )


# ==========================================================
# ATTENDANCE MANAGEMENT
# ==========================================================

elif page == "Attendance Management":

    st.header("Attendance Management")

    st.info(
        "Upload CSV or Excel with columns: "
        "Student_ID, Subject_Code, Semester, Attended, Conducted."
    )

    attendance_file = st.file_uploader(
        "Upload Attendance Dataset",
        type=["csv", "xlsx"],
        key="attendance_file"
    )

    if attendance_file:

        try:

            if attendance_file.name.endswith(".csv"):
                attendance_data = pd.read_csv(attendance_file)
            else:
                attendance_data = pd.read_excel(attendance_file)

            required = {
                "Student_ID",
                "Subject_Code",
                "Semester",
                "Attended",
                "Conducted"
            }

            if not required.issubset(attendance_data.columns):

                st.error(
                    f"Required columns: {sorted(required)}"
                )

            else:

                attendance_data["Attended"] = pd.to_numeric(
                    attendance_data["Attended"],
                    errors="coerce"
                )

                attendance_data["Conducted"] = pd.to_numeric(
                    attendance_data["Conducted"],
                    errors="coerce"
                )

                valid = attendance_data.dropna(
                    subset=["Attended", "Conducted"]
                ).copy()

                valid = valid[
                    (valid["Conducted"] > 0)
                    & (valid["Attended"] >= 0)
                    & (valid["Attended"] <= valid["Conducted"])
                ]

                valid["Percentage"] = (
                    valid["Attended"]
                    / valid["Conducted"]
                    * 100
                ).round(2)

                st.dataframe(
                    valid,
                    use_container_width=True,
                    hide_index=True
                )

                shortage = valid[
                    valid["Percentage"] < ATTENDANCE_LIMIT
                ]

                a, b = st.columns(2)

                a.metric(
                    "Attendance Records",
                    len(valid)
                )

                b.metric(
                    "Shortage Records",
                    len(shortage)
                )

                st.subheader("Attendance Shortage")

                st.dataframe(
                    shortage,
                    use_container_width=True,
                    hide_index=True
                )

                if st.button("Save Attendance Records"):

                    with get_connection() as conn:

                        for _, row in valid.iterrows():

                            conn.execute("""
                                INSERT INTO attendance
                                VALUES (?, ?, ?, ?, ?)
                                ON CONFLICT(
                                    student_id,
                                    subject_code,
                                    semester
                                )
                                DO UPDATE SET
                                    attended=excluded.attended,
                                    conducted=excluded.conducted
                            """, (
                                str(row["Student_ID"]),
                                str(row["Subject_Code"]),
                                str(row["Semester"]),
                                float(row["Attended"]),
                                float(row["Conducted"])
                            ))

                    st.success("Attendance saved.")

        except Exception as error:

            st.error(str(error))

    st.subheader("Previously Saved Attendance")

    saved = read_table("attendance")

    if not saved.empty:

        saved["Percentage"] = (
            saved["attended"]
            / saved["conducted"]
            * 100
        ).round(2)

    st.dataframe(
        saved,
        use_container_width=True,
        hide_index=True
    )


# ==========================================================
# ACADEMIC PROGRESS
# ==========================================================

elif page == "Academic Progress":

    st.header("Academic Progress Tracking")

    if not semester_available:

        st.warning("Semester data is required.")

    else:

        labels = filtered_students.apply(
            student_label,
            axis=1
        ).tolist()

        if labels:

            selected = st.selectbox(
                "Select Student",
                labels
            )

            student = filtered_students.iloc[
                labels.index(selected)
            ]

            data = get_student_results(
                filtered_results,
                student["Student_ID"]
            )

            progress = (
                data.groupby("Semester")
                .agg(
                    Pass=("Result_Status", lambda x: (x == "Pass").sum()),
                    Fail=("Result_Status", lambda x: (x == "Fail").sum()),
                    Absent=("Result_Status", lambda x: (x == "Absent").sum())
                )
                .reset_index()
            )

            st.dataframe(
                progress,
                use_container_width=True,
                hide_index=True
            )

            st.plotly_chart(
                px.line(
                    progress,
                    x="Semester",
                    y="Pass",
                    markers=True,
                    title="Semester-wise Passed Subjects"
                ),
                use_container_width=True
            )


# ==========================================================
# STUDENT RANKING
# ==========================================================

elif page == "Student Ranking":

    st.header("Student Performance Ranking")

    ranking_rows = []

    for _, student in filtered_students.iterrows():

        data = get_student_results(
            filtered_results,
            student["Student_ID"]
        )

        if data.empty:
            continue

        metric = summary_metrics(data)

        ranking_rows.append({
            "Student_ID": student["Student_ID"],
            "Student_Name": student["Student_Name"],
            "Department": student["Department"],
            "Pass": metric["passed"],
            "Fail": metric["failed"],
            "Absent": metric["absent"],
            "Pass_Rate": metric["pass_rate"]
        })

    ranking = pd.DataFrame(ranking_rows)

    if not ranking.empty:

        ranking = ranking.sort_values(
            ["Pass_Rate", "Pass"],
            ascending=False
        ).reset_index(drop=True)

        ranking.insert(
            0,
            "Rank",
            range(1, len(ranking) + 1)
        )

        st.dataframe(
            ranking,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download Ranking CSV",
            ranking.to_csv(index=False).encode("utf-8-sig"),
            file_name="student_ranking.csv",
            mime="text/csv"
        )


# ==========================================================
# DATA VALIDATION
# ==========================================================

elif page == "Data Validation":

    st.header("Data Validation & Quality Report")

    issues = []

    duplicate_ids = students[
        students["Student_ID"].duplicated(keep=False)
    ]

    if not duplicate_ids.empty:

        issues.append({
            "Issue": "Duplicate student IDs",
            "Count": len(duplicate_ids)
        })

    missing_ids = (
        students["Student_ID"].astype(str).str.strip() == ""
    ).sum()

    if missing_ids:

        issues.append({
            "Issue": "Missing student IDs",
            "Count": int(missing_ids)
        })

    missing_names = (
        students["Student_Name"].astype(str).str.strip() == ""
    ).sum()

    if missing_names:

        issues.append({
            "Issue": "Missing student names",
            "Count": int(missing_names)
        })

    invalid_status = (
        ~results["Result_Status"].isin([
            "Pass",
            "Fail",
            "Absent",
            "No result recorded"
        ])
    ).sum()

    if invalid_status:

        issues.append({
            "Issue": "Unrecognised result status",
            "Count": int(invalid_status)
        })

    missing_subject = (
        results["Subject_Code"].astype(str).str.strip() == ""
    ).sum()

    if missing_subject:

        issues.append({
            "Issue": "Missing subject code",
            "Count": int(missing_subject)
        })

    report = pd.DataFrame(issues)

    a, b, c = st.columns(3)

    a.metric("Student Records", len(students))
    b.metric("Result Records", len(results))
    c.metric("Detected Issues", len(report))

    if report.empty:

        st.success("No validation issues detected.")

    else:

        st.warning("Some data quality issues were detected.")

        st.dataframe(
            report,
            use_container_width=True,
            hide_index=True
        )

    st.subheader("Duplicate Student Records")

    st.dataframe(
        duplicate_ids,
        use_container_width=True,
        hide_index=True
    )


# ==========================================================
# REPORTS AND DOWNLOADS
# ==========================================================

elif page == "Reports & Downloads":

    st.header("Reports & Downloads")

    st.subheader("Download Academic Results")

    csv_data = filtered_results.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        "Download Results CSV",
        csv_data,
        file_name="edumetrics_results.csv",
        mime="text/csv"
    )

    excel_buffer = BytesIO()

    with pd.ExcelWriter(
        excel_buffer,
        engine="openpyxl"
    ) as writer:

        filtered_students.to_excel(
            writer,
            sheet_name="Students",
            index=False
        )

        filtered_results.to_excel(
            writer,
            sheet_name="Results",
            index=False
        )

        read_table("credits").to_excel(
            writer,
            sheet_name="Credits",
            index=False
        )

    st.download_button(
        "Download Complete Excel Report",
        excel_buffer.getvalue(),
        file_name="edumetrics_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


# ==========================================================
# SETTINGS
# ==========================================================

elif page == "Settings":

    st.header("Academic Settings")

    st.subheader("Grade Point Configuration")

    points = read_table("grade_points")

    edited = st.data_editor(
        points,
        num_rows="dynamic",
        use_container_width=True,
        key="grade_editor"
    )

    if st.button("Save Grade Point Rules"):

        try:

            edited["grade"] = (
                edited["grade"]
                .astype(str)
                .str.upper()
                .str.strip()
            )

            edited["point"] = pd.to_numeric(
                edited["point"],
                errors="raise"
            )

            if edited["grade"].duplicated().any():
                raise ValueError("Duplicate grade entries.")

            if (
                (edited["point"] < 0).any()
                or (edited["point"] > 10).any()
            ):
                raise ValueError(
                    "Grade points must be between 0 and 10."
                )

            with get_connection() as conn:

                conn.execute("DELETE FROM grade_points")

                for _, row in edited.iterrows():

                    conn.execute("""
                        INSERT INTO grade_points
                        VALUES (?, ?)
                    """, (
                        row["grade"],
                        float(row["point"])
                    ))

            st.success("Grade point rules saved.")

            st.rerun()

        except Exception as error:

            st.error(str(error))

    st.divider()

    st.subheader("Attendance Shortage Limit")

    new_limit = st.number_input(
        "Minimum attendance percentage",
        min_value=1,
        max_value=100,
        value=ATTENDANCE_LIMIT
    )

    st.info(
        "This setting is currently a display/configuration "
        "value for the attendance module. "
        "The default shortage threshold is 75%."
    )


# ==========================================================
# RAW DATA
# ==========================================================

elif page == "Raw Data":

    st.header("Dataset Explorer")

    st.caption(
        f"{len(filtered_results):,} result records"
    )

    query = st.text_input(
        "Search student, register number or subject"
    )

    view = filtered_results.copy()

    if query:

        mask = (
            view["Student_Name"].astype(str).str.contains(
                query,
                case=False,
                na=False
            )
            |
            view["Student_ID"].astype(str).str.contains(
                query,
                case=False,
                na=False
            )
            |
            view["Subject_Code"].astype(str).str.contains(
                query,
                case=False,
                na=False
            )
        )

        view = view[mask]

    st.dataframe(
        view,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download Filtered CSV",
        view.to_csv(index=False).encode("utf-8-sig"),
        file_name="edumetrics_filtered.csv",
        mime="text/csv"
    )


# ==========================================================
# FOOTER
# ==========================================================

st.divider()

st.caption(
    "EduMetrics | Unified Academic Intelligence System"
)

st.caption(
    "Academic calculations depend on the accuracy of "
    "uploaded results, semester details, credits and "
    "university grade-point rules."
)