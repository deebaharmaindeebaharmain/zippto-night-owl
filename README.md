# Zippto Night Owl

Does midnight-to-4 AM delivery pay? See `Zippto_Night_Owl_Report.pdf` (CFO memo on page 1).

## Run
Put the dataset files in `data/`, then:

    python clean.py data
    python run_questions.py     # the 12 answers
    python verify.py            # independent pandas recomputation
    python experiment.py
    python extra.py             # unit economics, scenarios, bonus
    python export_dashboard.py
    python make_report.py       # needs reportlab, matplotlib
    streamlit run app.py

SQL is in questions.sql and views.sql; result tables are the CSV files.
