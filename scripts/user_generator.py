import csv
import hashlib
import random
import string
import numpy as np
from pathlib import Path

# =============================
# PATH AMAN (berbasis file ini)
# =============================
BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT = BASE_DIR / "data" / "users_dummy.csv"

def random_username():
    return ''.join(random.choices(string.ascii_lowercase, k=8))

def generate_password(level):
    if level == "weak":
        return ''.join(random.choices(string.ascii_lowercase, k=6))
    if level == "medium":
        return ''.join(random.choices(string.ascii_letters + string.digits, k=8))
    return ''.join(random.choices(string.ascii_letters + string.digits + "!@#$%", k=12))

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def biometric_template():
    return np.random.rand(128).tolist()

def main(n_users=100):
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "user_id",
            "username",
            "password_complexity",
            "password_hash",
            "biometric_template",
            "device_type"
        ])

        for i in range(1, n_users + 1):
            level = random.choice(["weak", "medium", "strong"])
            pw = generate_password(level)

            writer.writerow([
                i,
                random_username(),
                level,
                hash_password(pw),
                biometric_template(),
                random.choice(["laptop", "mobile", "desktop"])
            ])

    print(f"✅ users_dummy.csv berhasil dibuat di:\n{OUTPUT}")

if __name__ == "__main__":
    main()
