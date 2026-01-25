import csv
import json
import random
import time
import numpy as np
from pathlib import Path

# =============================
# PATH AMAN
# =============================
BASE_DIR = Path(__file__).resolve().parent.parent
USERS = BASE_DIR / "data" / "users_dummy.csv"
LOG = BASE_DIR / "results" / "experiment_log.csv"

THRESHOLD = 0.80

def similarity(a, b, eps=1e-8):
    return np.dot(a, b) / ((np.linalg.norm(a) * np.linalg.norm(b)) + eps)

def main():
    users = []

    with open(USERS, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            row["biometric_template"] = np.array(
                json.loads(row["biometric_template"])
            )
            users.append(row)

    with open(LOG, "a", newline="", encoding="utf-8") as log:
        writer = csv.writer(log)

        for user in users:
            for i in range(5):

                # Genuine attempt
                noise = np.random.normal(0, 0.05, 128)
                noisy = user["biometric_template"] + noise
                score = similarity(user["biometric_template"], noisy)

                writer.writerow([
                    time.time(),
                    "biometric",
                    user["user_id"],
                    i,
                    "genuine",
                    "success" if score >= THRESHOLD else "fail",
                    random.randint(60, 130),
                    round(score, 3),
                    user["device_type"]
                ])

                # Impostor attempt
                other = random.choice([u for u in users if u["user_id"] != user["user_id"]])
                score = similarity(
                    user["biometric_template"],
                    other["biometric_template"]
                )

                writer.writerow([
                    time.time(),
                    "biometric",
                    user["user_id"],
                    i,
                    "impostor",
                    "success" if score >= THRESHOLD else "fail",
                    random.randint(60, 130),
                    round(score, 3),
                    user["device_type"]
                ])

    print("✅ Biometric test selesai")

if __name__ == "__main__":
    main()
