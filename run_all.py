"""Run the whole pipeline:  python run_all.py [--n 3000] [--skip-ol]"""
import subprocess
import sys
from pathlib import Path

src = Path(__file__).parent / "src"
extra = sys.argv[1:]
steps = [("fetch_data.py", extra), ("clean_data.py", []), ("build_db.py", []),
         ("schema_picture.py", []), ("eda.py", []), ("models.py", []), ("run_queries.py", [])]
for name, args in steps:
    print(f"\n===== {name} =====")
    subprocess.run([sys.executable, name, *args], cwd=src, check=True)
print("\nDone. Start the app with:  streamlit run app.py")
