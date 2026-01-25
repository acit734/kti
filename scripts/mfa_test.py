import csv
import random
import time
from pathlib import Path

# =============================
# PATH AMAN
# =============================
BASE_DIR = Path(__file__).resolve().parent.parent
USERS = BASE_DIR / "data" / "users_dummy.csv"
LOG = BASE_DIR / "results" / "experiment_log.csv"

def main():
    with open(USERS, encoding="utf-8") as f:
        users = list(csv.DictReader(f))

    with open(LOG, "a", newline="", encoding="utf-8") as log:
        writer = csv.writer(log)

        for user in users:
            for i in range(3):
                pw_ok = random.random() > 0.1
                otp_ok = random.random() > 0.15
                success = pw_ok and otp_ok

                writer.writerow([
                    time.time(),
                    "mfa",
                    user["user_id"],
                    i,
                    "genuine",
                    "success" if success else "fail",
                    random.randint(220, 420),
                    "",
                    user["device_type"]
                ])

    print("✅ MFA test selesai")

if __name__ == "__main__":
    main()
