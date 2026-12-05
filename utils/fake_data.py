"""utils/fake_data.py - Generate realistic name + DOB"""
import random
from datetime import date, timedelta

FIRST_NAMES = ["Emma","Liam","Olivia","Noah","Ava","Ethan","Sophia","Mason",
               "Isabella","Logan","Mia","Lucas","Amelia","Jackson","Harper",
               "Aiden","Evelyn","Carter","Abigail","Grayson","Emily","Julian",
               "Elizabeth","Jayden","Scarlett","Luke","Madison","Ryan","Grace"]
LAST_NAMES  = ["Smith","Johnson","Williams","Brown","Jones","Garcia","Miller",
               "Davis","Rodriguez","Martinez","Hernandez","Lopez","Gonzalez",
               "Wilson","Anderson","Thomas","Taylor","Moore","Jackson","Martin",
               "Lee","Perez","Thompson","White","Harris","Sanchez","Clark","Lewis"]

def random_name() -> tuple:
    return random.choice(FIRST_NAMES), random.choice(LAST_NAMES)

def random_dob(min_age: int = 25, max_age: int = 40) -> str:
    """Return DOB YYYY-MM-DD. Default: usia 25-40 tahun (hindari young age check)."""
    today = date.today()
    start = today - timedelta(days=max_age * 365)
    end   = today - timedelta(days=min_age * 365)
    delta = (end - start).days
    dob   = start + timedelta(days=random.randint(0, delta))
    return dob.strftime("%Y-%m-%d")
