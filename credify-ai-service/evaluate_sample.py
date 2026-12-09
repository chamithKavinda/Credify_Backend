"""
Credify AI Sample Evaluation CLI Tool
Allows quick testing and verification of any review text against the trained models.
"""

import os
import sys
import joblib
import numpy as np

# Ensure linguistic features class can be unpickled
from linguistic_features import LinguisticFeatureExtractor

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "models")

def load_models():
    auth_file = os.path.join(MODELS_DIR, "authenticity_pipeline.joblib")
    qual_file = os.path.join(MODELS_DIR, "quality_pipeline.joblib")
    sent_file = os.path.join(MODELS_DIR, "sentiment_pipeline.joblib")

    if not all(os.path.exists(p) for p in [auth_file, qual_file, sent_file]):
        print("Error: Trained model files not found. Please run train_models.py first.")
        sys.exit(1)

    auth_model = joblib.load(auth_file)
    qual_model = joblib.load(qual_file)
    sent_model = joblib.load(sent_file)
    extractor = LinguisticFeatureExtractor()
    return auth_model, qual_model, sent_model, extractor

def analyze_review_text(text, auth_model, qual_model, sent_model, extractor):
    text = text.strip()
    if not text:
        return {"error": "Empty text provided"}

    # 1. Authenticity prediction
    probs = auth_model.predict_proba([text])[0]
    # Class order: index 0 = Fake (0), index 1 = Authentic (1)
    classes = list(auth_model.classes_)
    auth_idx = classes.index(1)
    auth_prob = float(probs[auth_idx])
    credibility_score = round(auth_prob * 100.0, 1)

    if auth_prob >= 0.70:
        auth_status = "VERIFIED"
    elif auth_prob >= 0.40:
        auth_status = "NEEDS_REVIEW"
    else:
        auth_status = "FLAGGED"

    # 2. Quality prediction
    qual_label = str(qual_model.predict([text])[0])
    qual_probs = qual_model.predict_proba([text])[0]
    qual_classes = list(qual_model.classes_)
    prob_dict = {c: float(p) for c, p in zip(qual_classes, qual_probs)}
    
    # Continuous quality score (0-100)
    qual_score = round(
        (prob_dict.get("HIGH", 0.0) * 1.0 + prob_dict.get("MEDIUM", 0.0) * 0.55 + prob_dict.get("LOW", 0.0) * 0.15) * 100.0,
        1
    )

    # 3. Sentiment prediction
    sent_label = str(sent_model.predict([text])[0])
    sent_probs = sent_model.predict_proba([text])[0]
    sent_classes = list(sent_model.classes_)
    sent_prob_dict = {c: float(p) for c, p in zip(sent_classes, sent_probs)}

    # 4. Feature diagnostics
    feat_vector = extractor.extract_single(text)
    feature_names = extractor.get_feature_names_out()
    diagnostics = {name: round(float(val), 3) for name, val in zip(feature_names, feat_vector)}

    return {
        "text": text,
        "authenticityScore": round(auth_prob, 4),
        "credibilityScore": credibility_score,
        "authenticityStatus": auth_status,
        "qualityCategory": qual_label,
        "qualityScore": qual_score,
        "sentiment": sent_label,
        "sentimentProbabilities": sent_prob_dict,
        "diagnostics": diagnostics
    }

def print_report(res):
    print("\n" + "=" * 65)
    print("CREDIFY AI - REVIEW EVALUATION REPORT")
    print("=" * 65)
    print(f"Input Text: \"{res['text']}\"\n")
    print("-----------------------------------------------------------------")
    print("1. AUTHENTICITY ANALYSIS (Dual-Signal Authenticity Engine)")
    print("-----------------------------------------------------------------")
    print(f"  • Authenticity Status : [{res['authenticityStatus']}]")
    print(f"  • Credibility Score   : {res['credibilityScore']} / 100")
    print(f"  • Authenticity Prob   : {res['authenticityScore']}")
    print("\n-----------------------------------------------------------------")
    print("2. REVIEW QUALITY & SENTIMENT ANALYSIS")
    print("-----------------------------------------------------------------")
    print(f"  • Quality Level       : {res['qualityCategory']} (Score: {res['qualityScore']}/100)")
    print(f"  • Detected Sentiment  : {res['sentiment']}")
    print("\n-----------------------------------------------------------------")
    print("3. LINGUISTIC & HEURISTIC SIGNALS")
    print("-----------------------------------------------------------------")
    d = res['diagnostics']
    print(f"  • Lexical Diversity   : {d['lexical_diversity'] * 100:.1f}% unique words")
    print(f"  • Uppercase Ratio     : {d['caps_ratio'] * 100:.1f}%")
    print(f"  • Exclamation Density : {d['excl_ratio'] * 100:.1f}%")
    print(f"  • Spam Match Indicator: {d['norm_spam_score']}")
    print(f"  • Personal Pronouns   : {d['pronoun_density']}")
    print("=" * 65 + "\n")

if __name__ == "__main__":
    auth_model, qual_model, sent_model, extractor = load_models()
    if len(sys.argv) > 1:
        text_arg = " ".join(sys.argv[1:])
        res = analyze_review_text(text_arg, auth_model, qual_model, sent_model, extractor)
        print_report(res)
    else:
        # Default test benchmark reviews
        test_samples = [
            # Authentic genuine review
            "I've been using this keyboard for my daily programming work over the past 3 weeks. The mechanical keys feel very crisp and tactile, though the spacebar has a slight metallic rattle. Setup took only 2 minutes on my Mac.",
            # Hyperbolic fake review
            "BEST KEYBOARD IN THE ENTIRE WORLD WOW WOW WOW 100% SATISFACTION GUARANTEED BUY NOW BUY NOW FIVE STARS A+++++",
            # Promotional spam
            "Discount voucher available! Visit http://free-gift-coupons.xyz to get 90% discount on this item immediately!",
            # Malicious fake smear
            "TOTAL FRAUD AND SCAM DO NOT BUY FROM THIS COMPANY THEY ARE CRIMINALS AND THIEVES REPORT THEM TO POLICE!"
        ]
        for s in test_samples:
            res = analyze_review_text(s, auth_model, qual_model, sent_model, extractor)
            print_report(res)

