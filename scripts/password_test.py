import csv
import hashlib
import random
import time
from pathlib import Path

# =============================
# PATH AMAN
# =============================
BASE_DIR = Path(__file__).resolve().parent.parent
USERS = BASE_DIR / "data" / "users_dummy.csv"
LOG = BASE_DIR / "results" / "experiment_log.csv"

def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()

def simulate_login(stored_hash: str, attempt_type: str):
    start = time.perf_counter()

    if attempt_type == "genuine":
        # 95% user mengetik password benar
        correct = random.random() < 0.95
        guessed_hash = stored_hash if correct else hash_password("typo_password")
    else:
        # 5% attacker berhasil menebak
        success_attack = random.random() < 0.05
        guessed_hash = stored_hash if success_attack else hash_password("wrong_password")

    success = guessed_hash == stored_hash
    elapsed_ms = (time.perf_counter() - start) * 1000
    return success, round(elapsed_ms, 2)

def main():
    LOG.parent.mkdir(parents=True, exist_ok=True)

    write_header = not LOG.exists()

    with open(LOG, "a", newline="", encoding="utf-8") as log:
        writer = csv.writer(log)

        if write_header:
            writer.writerow([
                "timestamp",
                "method",
                "user_id",
                "attempt_id",
                "attempt_type",
                "authentication_result",
                "elapsed_time_ms",
                "score",
                "device_type"
            ])

        with open(USERS, encoding="utf-8") as f:
            users = list(csv.DictReader(f))

        for user in users:
            for i in range(5):
                for attempt in ("genuine", "impostor"):
                    ok, elapsed = simulate_login(
                        user["password_hash"],
                        attempt
                    )

                    writer.writerow([
                        time.time(),
                        "password",
                        user["user_id"],
                        i,
                        attempt,
                        "success" if ok else "fail",
                        elapsed,
                        "",
                        user["device_type"]
                    ])

    print("✅ Password test selesai")

if __name__ == "__main__":
    main()
