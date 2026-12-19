"""
EduMetrics Data Engine
Supports:
1. Numeric marks datasets
2. Semester-wise grade datasets (S1-S8)
3. Anna University long-format datasets

UA = Absent
U = Fail
"""

from io import BytesIO
import re
import pandas as pd


WIDE_GRADE_RULES = {
    "pass": {"O", "A+", "A", "B+", "B", "C"},
    "fail": {"U"},
    "absent": {"UA"},
}

LONG_GRADE_RULES = {
    "pass": {"S", "A", "B", "C", "D", "E"},
    "fail": {"U"},
    "absent": {"UA"},
}

NUMERIC_EXCLUDED = {
    "student_id", "studentid", "reg_number",
    "register_number", "name", "student_name",
    "department", "programme", "program",
    "gender", "year", "semester", "section",
    "class", "email", "phone", "mobile",
    "dob", "date_of_birth"
}

SEMESTER_PATTERN = r"^S[1-8]_.+"


def _clean_columns(df):
    df = df.copy()
    df.columns = [
        str(c).replace("\ufeff", "").strip()
        for c in df.columns
    ]
    return df


def _normalise_id(series):
    return (
        series.astype("string")
        .str.strip()
        .str.replace(r"\.0$", "", regex=True)
        .fillna("")
    )


def _normalise_text(series, fallback="Unknown"):
    return (
        series.fillna(fallback)
        .astype(str)
        .str.strip()
        .replace("", fallback)
    )


def _read_source(source=None, filename=None):
    if isinstance(source, pd.DataFrame):
        return _clean_columns(source)

    if isinstance(source, bytes):
        return _clean_columns(
            pd.read_csv(BytesIO(source), low_memory=False)
        )

    if source is not None and hasattr(source, "read"):
        return _clean_columns(
            pd.read_csv(source, low_memory=False)
        )

    if filename:
        return _clean_columns(
            pd.read_csv(filename, low_memory=False)
        )

    raise ValueError("No dataset was supplied.")


def detect_dataset_type(df):
    cols = set(df.columns)

    long_required = {
        "Reg_Number",
        "Student_Name",
        "Subject_Code",
        "Grade"
    }

    if long_required.issubset(cols):
        return "anna_long"

    if {"Reg_Number", "Student_Name"}.issubset(cols):
        semester_cols = [
            c for c in df.columns
            if re.match(
                SEMESTER_PATTERN,
                str(c),
                flags=re.IGNORECASE
            )
        ]

        if semester_cols:
            return "semester_grades"

    lower = {
        str(c).strip().lower(): c
        for c in df.columns
    }

    id_candidates = {
        "student_id", "studentid",
        "reg_number", "register_number"
    }

    name_candidates = {
        "name", "student_name"
    }

    if (
        id_candidates.intersection(lower)
        and name_candidates.intersection(lower)
    ):
        excluded = {
            x.lower() for x in NUMERIC_EXCLUDED
        }

        numeric_subjects = []

        for col in df.columns:
            if str(col).strip().lower() in excluded:
                continue

            converted = pd.to_numeric(
                df[col],
                errors="coerce"
            )

            if converted.notna().any():
                numeric_subjects.append(col)

        if numeric_subjects:
            return "numeric_marks"

    raise ValueError(
        "Dataset format not recognised. Expected numeric marks, "
        "semester-wise S1_SUBJECT columns, or Anna University "
        "long-format columns."
    )


def _find_column(df, candidates, required=True):
    lookup = {
        str(c).strip().lower(): c
        for c in df.columns
    }

    for candidate in candidates:
        if candidate.lower() in lookup:
            return lookup[candidate.lower()]

    if required:
        raise ValueError(
            f"Missing required column. Expected one of: {candidates}"
        )

    return None


def _result_status(grade, rules):
    if grade in rules["pass"]:
        return "Pass"

    if grade in rules["fail"]:
        return "Fail"

    if grade in rules["absent"]:
        return "Absent"

    return "No result recorded"


def _normalise_numeric(df):
    id_col = _find_column(
        df,
        ["Student_ID", "StudentID", "Reg_Number", "Register_Number"]
    )

    name_col = _find_column(
        df,
        ["Name", "Student_Name"]
    )

    dept_col = _find_column(
        df,
        ["Department", "Programme", "Program"],
        required=False
    )

    excluded = {
        x.lower() for x in NUMERIC_EXCLUDED
    }

    subject_cols = []

    for col in df.columns:
        if str(col).strip().lower() in excluded:
            continue

        values = pd.to_numeric(
            df[col],
            errors="coerce"
        )

        if (
            values.notna().any()
            and values.dropna().between(0, 100).all()
        ):
            subject_cols.append(col)

    if not subject_cols:
        raise ValueError(
            "No numeric subject mark columns (0-100) were found."
        )

    students = pd.DataFrame({
        "Student_ID": _normalise_id(df[id_col]),
        "Student_Name": _normalise_text(df[name_col]),
        "Department": (
            _normalise_text(df[dept_col])
            if dept_col else "Not specified"
        ),
        "Source_Row": range(1, len(df) + 1)
    })

    result_parts = []

    for subject in subject_cols:
        marks = pd.to_numeric(
            df[subject],
            errors="coerce"
        )

        part = students.copy()

        part["Subject_Code"] = str(subject)
        part["Semester"] = ""
        part["Attempt_Number"] = 1
        part["Mark"] = marks.values

        part["Grade"] = pd.cut(
            marks,
            bins=[
                -0.001, 39.999, 49.999,
                59.999, 69.999, 79.999,
                89.999, 100
            ],
            labels=[
                "F", "D", "C", "B",
                "A", "A+", "O"
            ]
        ).astype("string").fillna("")

        part["Result_Status"] = marks.apply(
            lambda x:
            "No result recorded"
            if pd.isna(x)
            else ("Pass" if x >= 40 else "Fail")
        )

        result_parts.append(part)

    results = pd.concat(
        result_parts,
        ignore_index=True
    )

    results["Dataset_Type"] = "numeric_marks"
    students["Dataset_Type"] = "numeric_marks"

    return students, results, {
        "dataset_type": "numeric_marks",
        "subjects": subject_cols,
        "grade_rules": "Numeric marks: pass mark >= 40.",
        "has_semester": False,
        "has_attempts": False
    }


def _normalise_semester_grades(df):
    id_col = _find_column(df, ["Reg_Number"])
    name_col = _find_column(df, ["Student_Name"])

    dept_col = _find_column(
        df,
        ["Department", "Programme", "Program"],
        required=False
    )

    subject_cols = [
        c for c in df.columns
        if re.match(
            SEMESTER_PATTERN,
            str(c),
            flags=re.IGNORECASE
        )
    ]

    if not subject_cols:
        raise ValueError(
            "No semester subject columns found. "
            "Use columns such as S1_SUBJECTCODE through S8_SUBJECTCODE."
        )

    students = pd.DataFrame({
        "Student_ID": _normalise_id(df[id_col]),
        "Student_Name": _normalise_text(df[name_col]),
        "Department": (
            _normalise_text(df[dept_col])
            if dept_col else "Not specified"
        ),
        "Source_Row": range(1, len(df) + 1)
    })

    result_parts = []

    for col in subject_cols:
        grades = (
            df[col]
            .fillna("")
            .astype(str)
            .str.strip()
            .str.upper()
            .replace({"NAN": "", "NONE": ""})
        )

        part = students.copy()

        part["Subject_Code"] = str(col).split("_", 1)[1]
        part["Semester"] = str(col).split("_", 1)[0].upper()
        part["Attempt_Number"] = 1
        part["Mark"] = pd.NA
        part["Grade"] = grades.values

        part["Result_Status"] = grades.apply(
            lambda g: _result_status(
                g,
                WIDE_GRADE_RULES
            )
        ).values

        result_parts.append(part)

    results = pd.concat(
        result_parts,
        ignore_index=True
    )

    results = results[
        results["Result_Status"] != "No result recorded"
    ].copy()

    results["Dataset_Type"] = "semester_grades"
    students["Dataset_Type"] = "semester_grades"

    return students, results, {
        "dataset_type": "semester_grades",
        "subjects": sorted({
            str(c).split("_", 1)[1]
            for c in subject_cols
        }),
        "grade_rules": "O/A+/A/B+/B/C = Pass; U = Fail; UA = Absent.",
        "has_semester": True,
        "has_attempts": False
    }


def _normalise_anna_long(df):
    id_col = _find_column(df, ["Reg_Number"])
    name_col = _find_column(df, ["Student_Name"])
    subject_col = _find_column(df, ["Subject_Code"])
    grade_col = _find_column(df, ["Grade"])

    dept_col = _find_column(
        df,
        ["Programme", "Department", "Program"],
        required=False
    )

    attempt_col = _find_column(
        df,
        ["Attempt_Number"],
        required=False
    )

    source_col = _find_column(
        df,
        ["Source_Record_ID"],
        required=False
    )

    semester_col = _find_column(
        df,
        ["Semester", "Sem"],
        required=False
    )

    status_col = _find_column(
        df,
        ["Result_Status"],
        required=False
    )

    students = pd.DataFrame({
        "Student_ID": _normalise_id(df[id_col]),
        "Student_Name": _normalise_text(df[name_col]),
        "Department": (
            _normalise_text(df[dept_col])
            if dept_col else "Not specified"
        )
    })

    students["Source_Row"] = (
        df[source_col].astype(str).values
        if source_col
        else range(1, len(df) + 1)
    )

    students["Dataset_Type"] = "anna_long"

    results = students[
        [
            "Student_ID",
            "Student_Name",
            "Department",
            "Source_Row"
        ]
    ].copy()

    results["Subject_Code"] = (
        df[subject_col]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    results["Semester"] = (
        df[semester_col]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.upper()
        if semester_col else ""
    )

    results["Attempt_Number"] = (
        pd.to_numeric(
            df[attempt_col],
            errors="coerce"
        ).fillna(1).astype(int)
        if attempt_col else 1
    )

    results["Mark"] = pd.NA

    results["Grade"] = (
        df[grade_col]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.upper()
    )

    if status_col:
        results["Result_Status"] = (
            df[status_col]
            .fillna("")
            .astype(str)
            .str.strip()
            .str.title()
        )
    else:
        results["Result_Status"] = results["Grade"].apply(
            lambda g: _result_status(
                g,
                LONG_GRADE_RULES
            )
        )

    results = results[
        results["Subject_Code"] != ""
    ].copy()

    results["Dataset_Type"] = "anna_long"

    has_semester = (
        results["Semester"].astype(str).str.strip().ne("").any()
    )

    return students, results, {
        "dataset_type": "anna_long",
        "subjects": sorted(
            results["Subject_Code"].dropna().unique().tolist()
        ),
        "grade_rules": "S/A/B/C/D/E = Pass; U = Fail; UA = Absent.",
        "has_semester": bool(has_semester),
        "has_attempts": attempt_col is not None
    }


def load_dataset(source=None, filename=None):
    raw = _read_source(source, filename)

    dataset_type = detect_dataset_type(raw)

    if dataset_type == "numeric_marks":
        students, results, metadata = _normalise_numeric(raw)

    elif dataset_type == "semester_grades":
        students, results, metadata = _normalise_semester_grades(raw)

    else:
        students, results, metadata = _normalise_anna_long(raw)

    metadata["source_rows"] = len(raw)
    metadata["student_records"] = len(students)
    metadata["result_rows"] = len(results)

    metadata["department_label"] = (
        "Programme"
        if dataset_type == "anna_long"
        else "Department"
    )

    return students, results, metadata


def summary_metrics(results):
    counts = results["Result_Status"].value_counts()

    passed = int(counts.get("Pass", 0))
    failed = int(counts.get("Fail", 0))
    absent = int(counts.get("Absent", 0))

    denominator = passed + failed + absent

    return {
        "recorded_results": denominator,
        "passed": passed,
        "failed": failed,
        "absent": absent,
        "pass_rate": (
            round(passed / denominator * 100, 2)
            if denominator else 0.0
        )
    }