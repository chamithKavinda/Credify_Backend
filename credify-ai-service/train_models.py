"""
Credify AI Model Training Pipeline
Trains:
1. Authenticity Classifier (Binary: Authentic vs Fake/Deceptive/Spam)
2. Quality Classifier (Multi-class: HIGH, MEDIUM, LOW)
3. Sentiment Classifier (Multi-class: POSITIVE, NEUTRAL, NEGATIVE)
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix, classification_report
)

# Import our custom linguistic extractor
from linguistic_features import LinguisticFeatureExtractor

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data", "credify_reviews_dataset.csv")
MODELS_DIR = os.path.join(BASE_DIR, "models")

def build_feature_pipeline():
    """Builds a combined TF-IDF + Linguistic Feature Extractor."""
    return FeatureUnion([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=4000,
            sublinear_tf=True,
            strip_accents="unicode"
        )),
        ("linguistic", LinguisticFeatureExtractor())
    ])

def train_and_evaluate():
    print("=" * 65)
    print("CREDIFY AI ENGINE: REVIEW AUTHENTICITY & QUALITY MODEL TRAINING")
    print("=" * 65)
    os.makedirs(MODELS_DIR, exist_ok=True)

    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"Dataset not found at {DATA_PATH}. Run generate_dataset.py first.")

    print(f"\n[1/5] Loading training dataset from: {DATA_PATH}")
    df = pd.read_csv(DATA_PATH)
    print(f"      Total records loaded: {len(df)}")
    print(f"      Authentic samples: {sum(df['label_authenticity'] == 1)}")
    print(f"      Deceptive / Fake samples: {sum(df['label_authenticity'] == 0)}")

    # Stratified Train/Test split
    X = df["review_text"].astype(str)
    y_auth = df["label_authenticity"].astype(int)
    y_qual = df["label_quality"].astype(str)
    y_sent = df["label_sentiment"].astype(str)

    indices = np.arange(len(df))
    idx_train, idx_test = train_test_split(
        indices, test_size=0.20, random_state=42, stratify=y_auth
    )

    X_train, X_test = X.iloc[idx_train], X.iloc[idx_test]
    y_auth_train, y_auth_test = y_auth.iloc[idx_train], y_auth.iloc[idx_test]
    y_qual_train, y_qual_test = y_qual.iloc[idx_train], y_qual.iloc[idx_test]
    y_sent_train, y_sent_test = y_sent.iloc[idx_train], y_sent.iloc[idx_test]

    print(f"      Training split: {len(X_train)} samples | Testing split: {len(X_test)} samples")

    # -------------------------------------------------------------
    # 1. Train Authenticity Model
    # -------------------------------------------------------------
    print("\n[2/5] Training Review Authenticity Classifier (Ensemble TF-IDF + Heuristics)...")
    auth_pipeline = Pipeline([
        ("features", build_feature_pipeline()),
        ("clf", LogisticRegression(C=1.2, max_iter=1000, random_state=42))
    ])
    auth_pipeline.fit(X_train, y_auth_train)

    auth_pred = auth_pipeline.predict(X_test)
    auth_probs = auth_pipeline.predict_proba(X_test)[:, 1]

    acc = float(accuracy_score(y_auth_test, auth_pred))
    prec = float(precision_score(y_auth_test, auth_pred))
    rec = float(recall_score(y_auth_test, auth_pred))
    f1 = float(f1_score(y_auth_test, auth_pred))
    auc = float(roc_auc_score(y_auth_test, auth_probs))
    cm = confusion_matrix(y_auth_test, auth_pred).tolist()

    print(f"      Authenticity Accuracy  : {acc * 100:.2f}%")
    print(f"      Authenticity Precision : {prec * 100:.2f}%")
    print(f"      Authenticity Recall    : {rec * 100:.2f}%")
    print(f"      Authenticity F1-Score  : {f1 * 100:.2f}%")
    print(f"      Authenticity ROC-AUC   : {auc:.4f}")
    print("\n      Confusion Matrix [TN, FP / FN, TP]:")
    print(f"      [{cm[0][0]}, {cm[0][1]} / {cm[1][0]}, {cm[1][1]}]")

    # -------------------------------------------------------------
    # 2. Train Review Quality Model
    # -------------------------------------------------------------
    print("\n[3/5] Training Review Quality Model (HIGH / MEDIUM / LOW)...")
    qual_pipeline = Pipeline([
        ("features", build_feature_pipeline()),
        ("clf", LogisticRegression(C=1.0, max_iter=1000, random_state=42))
    ])
    qual_pipeline.fit(X_train, y_qual_train)
    qual_pred = qual_pipeline.predict(X_test)
    qual_acc = float(accuracy_score(y_qual_test, qual_pred))
    print(f"      Quality Classification Accuracy: {qual_acc * 100:.2f}%")

    # -------------------------------------------------------------
    # 3. Train Sentiment Model
    # -------------------------------------------------------------
    print("\n[4/5] Training Sentiment Model (POSITIVE / NEUTRAL / NEGATIVE)...")
    sent_pipeline = Pipeline([
        ("features", build_feature_pipeline()),
        ("clf", LogisticRegression(C=1.0, max_iter=1000, random_state=42))
    ])
    sent_pipeline.fit(X_train, y_sent_train)
    sent_pred = sent_pipeline.predict(X_test)
    sent_acc = float(accuracy_score(y_sent_test, sent_pred))
    print(f"      Sentiment Classification Accuracy: {sent_acc * 100:.2f}%")

    # -------------------------------------------------------------
    # 4. Save Models and Serialized Pipelines
    # -------------------------------------------------------------
    print("\n[5/5] Exporting trained models, evaluation metrics, and diagnostic plots...")
    auth_model_file = os.path.join(MODELS_DIR, "authenticity_pipeline.joblib")
    qual_model_file = os.path.join(MODELS_DIR, "quality_pipeline.joblib")
    sent_model_file = os.path.join(MODELS_DIR, "sentiment_pipeline.joblib")

    joblib.dump(auth_pipeline, auth_model_file)
    joblib.dump(qual_pipeline, qual_model_file)
    joblib.dump(sent_pipeline, sent_model_file)
    print(f"      Saved: {auth_model_file}")
    print(f"      Saved: {qual_model_file}")
    print(f"      Saved: {sent_model_file}")

    # Save metrics JSON
    metrics_data = {
        "dataset_size": len(df),
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "authenticity": {
            "accuracy": round(acc, 4),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1_score": round(f1, 4),
            "roc_auc": round(auc, 4),
            "confusion_matrix": cm,
            "classification_report": classification_report(y_auth_test, auth_pred, output_dict=True)
        },
        "quality": {
            "accuracy": round(qual_acc, 4),
            "classification_report": classification_report(y_qual_test, qual_pred, output_dict=True)
        },
        "sentiment": {
            "accuracy": round(sent_acc, 4),
            "classification_report": classification_report(y_sent_test, sent_pred, output_dict=True)
        }
    }

    metrics_file = os.path.join(MODELS_DIR, "metrics.json")
    with open(metrics_file, "w", encoding="utf-8") as f:
        json.dump(metrics_data, f, indent=2)
    print(f"      Saved: {metrics_file}")

    # Generate Confusion Matrix Visual
    try:
        fig, ax = plt.subplots(figsize=(6, 5))
        cax = ax.matshow(cm, cmap="Blues")
        fig.colorbar(cax)
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xticklabels(["Fake/Spam (0)", "Authentic (1)"])
        ax.set_yticklabels(["Fake/Spam (0)", "Authentic (1)"])
        ax.set_xlabel("Predicted Label", fontweight="bold", labelpad=10)
        ax.set_ylabel("True Label", fontweight="bold")
        ax.set_title("Credify AI - Review Authenticity Confusion Matrix", fontweight="bold", pad=15)
        for (i, j), val in np.ndenumerate(cm):
            ax.text(j, i, f"{val}", ha="center", va="center", color="red" if i != j else "black", fontsize=14, fontweight="bold")
        plot_path = os.path.join(MODELS_DIR, "confusion_matrix.png")
        plt.tight_layout()
        plt.savefig(plot_path, dpi=200)
        plt.close()
        print(f"      Saved: {plot_path}")
    except Exception as e:
        print(f"      Plot note: {e}")

    print("\n" + "=" * 65)
    print("TRAINING COMPLETED SUCCESSFULLY!")
    print("=" * 65)

if __name__ == "__main__":
    train_and_evaluate()

