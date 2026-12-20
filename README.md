# 🎓 EduMetrics — Unified Academic Intelligence System

**EduMetrics** is a data-driven academic analytics platform built with Python and Streamlit. It processes multi-semester student grade records, tracks arrear/attempt history, and automates GPA/CGPA calculations based on university credit regulations.

🔗 **Live Demo:** [Add your Streamlit App Link Here]

## ✨ Key Features
* **Multi-Format Data Ingestion:** Supports both wide-format semester grade sheets (`8 Semesters`) and long-format attempt histories.
* **Automated GPA & CGPA Engine:** Dynamically maps grades (`O`, `A+`, `A`, `B+`, `B`, `C`, `U`, `UA`) to credit points for accurate academic scoring.
* **Arrear & Attempt Tracking:** Monitors subject-wise attempts and result statuses across semesters.
* **Interactive Analytics Dashboard:** Visualizes student performance trends using clean, interactive charts.

## 🛠️ Tech Stack
* **Frontend / Web App:** Streamlit
* **Data Processing:** Python, Pandas, NumPy
* **Visualization:** Plotly / Matplotlib

## 📂 Project Structure
* `app.py` — Main Streamlit web application and UI layout.
* `data_engine.py` — Core data normalization, validation, and GPA/CGPA calculation engine.
* `requirements.txt` — Python dependencies for deployment.
* `EduMetrics_Demo_*.csv` — Synthetic demonstration datasets for testing.

## 🚀 Run Locally
1. Clone the repository:
   ```bash
   git clone https://github.com
   cd EduMetrics
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Launch the Streamlit app:
   ```bash
   streamlit run app.py
   ```

---
**Author:** Shyam Sanjay N
