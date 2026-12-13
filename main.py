
from pathlib import Path
import runpy


BASE_DIR = Path(__file__).resolve().parent


runpy.run_path(

    str(BASE_DIR / "app.py"),

    run_name="__main__"

)
