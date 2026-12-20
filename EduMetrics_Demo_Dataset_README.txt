EduMetrics synthetic demonstration dataset
All student identities, register numbers, contact details and academic records in these files are fictional and generated for demonstration/testing. They are not real college results.

Files:
1. EduMetrics_Demo_Grades_6Sem.csv
   Wide semester-grade format compatible with the currently retrieved data_engine.py (which recognises S1-S6 columns).
2. EduMetrics_Demo_Grades_8Sem.csv
   Eight-semester wide format. The current data_engine.py must be updated from S[1-6] to S[1-8] in BOTH detect_dataset_type and _normalise_semester_grades before uploading this file.
3. EduMetrics_Demo_Attempt_History.csv
   Long format with Subject_Code, Semester, Attempt_Number, Grade, Result_Status, Credits and Source_Record_ID. The currently retrieved data_engine.py's Anna-long normaliser does not retain Semester or Credits in canonical results, so full semester-aware arrear history requires a small data_engine.py enhancement before relying on this file for those views.
4. EduMetrics_Subject_Credits_GradePoints.csv
   Credit and grade-point reference for GPA/CGPA calculations.

Grade rules requested:
O=10, A+=9, A=8, B+=7, B=6, C=5, U=0 (Fail), UA=0 (Absent).
For GPA/CGPA, U and UA should be treated according to the institution's regulation; do not assume these synthetic point values override official regulations.

Dataset size is intentionally small (well below 25 MB per file). Names are natural-looking fictional combinations; they are not claimed to be real people.
