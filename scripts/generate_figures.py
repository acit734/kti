#!/usr/bin/env python3
import argparse
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import roc_curve, auc, confusion_matrix

# =============================
# DEFAULT PATH
# =============================
BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_LOG = BASE_DIR / "results" / "experiment_log.csv"
DEFAULT_FIG_DIR = BASE_DIR / "figures"

# =============================
# UTILITIES
# =============================
def ensure_dir(path: Path):
    path.mkdir(parents=True, exist_ok=True)


def savefig(fig, path: Path):
    ensure_dir(path.parent)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def has_both_classes(df):
    return df["attempt_type"].nunique() >= 2


def compute_confusion_safe(y_true, y_pred):
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    if cm.shape != (2, 2):
        raise ValueError("Confusion matrix is not 2x2")

    tn, fp, fn, tp = cm.ravel()
    return tn, fp, fn, tp


def compute_far_frr(tn, fp, fn, tp):
    far = fp / (fp + tn) if (fp + tn) > 0 else np.nan
    frr = fn / (tp + fn) if (tp + fn) > 0 else np.nan
    return far, frr


def valid_biometric_scores(df):
    """
    Pastikan:
    - score ada
    - genuine & impostor masing-masing punya minimal 1 score
    """
    if "score" not in df.columns:
        return False
    counts = (
        df.dropna(subset=["score"])
          .groupby("attempt_type")["score"]
          .count()
    )
    return set(counts.index) >= {"genuine", "impostor"} and counts.min() > 0


# =============================
# PASSWORD FIGURES
# =============================
def generate_password_figures(df, out_dir):
    if df.empty:
        print("⚠️ Tidak ada data password")
        return

    ensure_dir(out_dir)

    # Success rate
    rates = (
        df.groupby(["attempt_type", "authentication_result"])
          .size()
          .unstack(fill_value=0)
    )

    success_rate = {
        t: rates.loc[t].get("success", 0) / rates.loc[t].sum()
        for t in rates.index
    }

    fig, ax = plt.subplots()
    ax.bar(success_rate.keys(), success_rate.values())
    ax.set_title("Password Success Rate")
    ax.set_ylabel("Rate")
    savefig(fig, out_dir / "password_success_rate.png")

    # FAR / FRR
    if has_both_classes(df):
        y_true = df["attempt_type"].apply(lambda x: 1 if x == "genuine" else 0)
        y_pred = df["authentication_result"].apply(lambda x: 1 if x == "success" else 0)

        tn, fp, fn, tp = compute_confusion_safe(y_true, y_pred)
        far, frr = compute_far_frr(tn, fp, fn, tp)

        fig, ax = plt.subplots()
        ax.bar(["FAR", "FRR"], [far, frr])
        ax.set_title("Password FAR & FRR")
        savefig(fig, out_dir / "password_far_frr.png")

    # Latency
    lat = pd.to_numeric(df["elapsed_time_ms"], errors="coerce").dropna()
    if not lat.empty:
        fig, ax = plt.subplots()
        ax.boxplot(lat, labels=["Password"])
        ax.set_ylabel("ms")
        ax.set_title("Password Latency")
        savefig(fig, out_dir / "password_latency.png")


# =============================
# BIOMETRIC FIGURES
# =============================
def generate_biometric_figures(df, out_dir):
    if df.empty:
        print("⚠️ Tidak ada data biometrik")
        return

    ensure_dir(out_dir)
    df["score"] = pd.to_numeric(df["score"], errors="coerce")

    # Score distribution
    for t in ["genuine", "impostor"]:
        subset = df[df["attempt_type"] == t]["score"].dropna()
        if subset.empty:
            continue
        fig, ax = plt.subplots()
        ax.hist(subset, bins=30, density=True)
        ax.axvline(0.8, linestyle="--")
        ax.set_title(f"Biometric Score Distribution ({t})")
        ax.set_xlabel("Score")
        ax.set_ylabel("Density")
        savefig(fig, out_dir / f"biometric_score_{t}.png")

    # ROC, AUC, EER
    if valid_biometric_scores(df):
        valid = df.dropna(subset=["score"])
        y_true = valid["attempt_type"].apply(lambda x: 1 if x == "genuine" else 0)
        y_score = valid["score"]

        fpr, tpr, thresholds = roc_curve(y_true, y_score)
        roc_auc = auc(fpr, tpr)

        fnr = 1 - tpr
        idx = np.nanargmin(np.abs(fpr - fnr))
        eer = (fpr[idx] + fnr[idx]) / 2

        fig, ax = plt.subplots()
        ax.plot(fpr, tpr, label=f"AUC={roc_auc:.3f}")
        ax.plot([0, 1], [0, 1], linestyle="--")
        ax.scatter(fpr[idx], tpr[idx], label=f"EER≈{eer:.3f}")
        ax.set_title("Biometric ROC Curve")
        ax.set_xlabel("FPR")
        ax.set_ylabel("TPR")
        ax.legend()
        savefig(fig, out_dir / "biometric_roc.png")

        # FAR / FRR @ threshold
        thr = 0.8
        y_pred = (y_score >= thr).astype(int)
        tn, fp, fn, tp = compute_confusion_safe(y_true, y_pred)
        far, frr = compute_far_frr(tn, fp, fn, tp)

        fig, ax = plt.subplots()
        ax.bar(["FAR", "FRR"], [far, frr])
        ax.set_title(f"Biometric FAR/FRR @ {thr}")
        savefig(fig, out_dir / "biometric_far_frr.png")

    # Latency
    lat = pd.to_numeric(df["elapsed_time_ms"], errors="coerce").dropna()
    if not lat.empty:
        fig, ax = plt.subplots()
        ax.boxplot(lat, labels=["Biometric"])
        ax.set_ylabel("ms")
        ax.set_title("Biometric Latency")
        savefig(fig, out_dir / "biometric_latency.png")


# =============================
# MFA FIGURES
# =============================
def generate_mfa_figures(df, out_dir):
    if df.empty:
        print("⚠️ Tidak ada data MFA")
        return

    ensure_dir(out_dir)

    success = (df["authentication_result"] == "success").mean()
    fig, ax = plt.subplots()
    ax.bar(["MFA"], [success])
    ax.set_ylabel("Rate")
    ax.set_title("MFA Success Rate")
    savefig(fig, out_dir / "mfa_success_rate.png")

    lat = pd.to_numeric(df["elapsed_time_ms"], errors="coerce").dropna()
    if not lat.empty:
        fig, ax = plt.subplots()
        ax.boxplot(lat, labels=["MFA"])
        ax.set_ylabel("ms")
        ax.set_title("MFA Latency")
        savefig(fig, out_dir / "mfa_latency.png")


# =============================
# COMPARISON FIGURES
# =============================
def generate_comparison_figures(df, out_dir):
    ensure_dir(out_dir)

    methods = df["method"].unique()
    success_rates = []
    latencies = []
    security_scores = []

    for m in methods:
        sub = df[df["method"] == m]

        success_rates.append((sub["authentication_result"] == "success").mean())
        latencies.append(
            pd.to_numeric(sub["elapsed_time_ms"], errors="coerce").mean()
        )

        # Security metric (ACADEMICALLY SAFE)
        if m == "biometric" and valid_biometric_scores(sub):
            valid = sub.dropna(subset=["score"])
            y_true = valid["attempt_type"].apply(lambda x: 1 if x == "genuine" else 0)
            y_score = valid["score"]
            fpr, tpr, _ = roc_curve(y_true, y_score)
            security_scores.append(auc(fpr, tpr))
        elif m in ("password",) and has_both_classes(sub):
            y_true = sub["attempt_type"].apply(lambda x: 1 if x == "genuine" else 0)
            y_pred = sub["authentication_result"].apply(lambda x: 1 if x == "success" else 0)
            tn, fp, fn, tp = compute_confusion_safe(y_true, y_pred)
            far, _ = compute_far_frr(tn, fp, fn, tp)
            security_scores.append(1 - far)
        else:
            # MFA or insufficient data → do not overclaim
            security_scores.append(np.nan)

    fig, ax = plt.subplots()
    ax.bar(methods, success_rates)
    ax.set_title("Success Rate Comparison")
    savefig(fig, out_dir / "success_rate_comparison.png")

    fig, ax = plt.subplots()
    ax.bar(methods, latencies)
    ax.set_title("Latency Comparison")
    ax.set_ylabel("ms")
    savefig(fig, out_dir / "latency_comparison.png")

    fig, ax = plt.subplots()
    ax.bar(methods, security_scores)
    ax.set_title("Security Strength Comparison")
    savefig(fig, out_dir / "security_strength_comparison.png")


# =============================
# MAIN
# =============================
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("log_path", nargs="?", default=DEFAULT_LOG)
    parser.add_argument("fig_dir", nargs="?", default=DEFAULT_FIG_DIR)
    args = parser.parse_args()

    log_path = Path(args.log_path)
    fig_dir = Path(args.fig_dir)

    if not log_path.exists():
        print("❌ experiment_log.csv tidak ditemukan")
        sys.exit(1)

    df = pd.read_csv(log_path)

    generate_password_figures(df[df["method"] == "password"], fig_dir / "password")
    generate_biometric_figures(df[df["method"] == "biometric"], fig_dir / "biometric")
    generate_mfa_figures(df[df["method"] == "mfa"], fig_dir / "mfa")
    generate_comparison_figures(df, fig_dir / "comparison")

    print("✅ Semua figures berhasil dibuat (FINAL)")


if __name__ == "__main__":
    main()
