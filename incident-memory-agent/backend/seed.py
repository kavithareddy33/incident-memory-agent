import pathlib
from dotenv import load_dotenv; load_dotenv(pathlib.Path(__file__).resolve().parent.parent / ".env")
import memory
from seed_data import INCIDENTS

memory.ensure_bank()
for inc in INCIDENTS:
    memory.retain_incident(inc)
    print("retained", inc["id"])
