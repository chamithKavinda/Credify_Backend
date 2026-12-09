# Credify AI Engine — Review Authenticity & Quality Analysis

This AI module powers the **Credify Dual-Signal System**, automatically verifying consumer reviews to distinguish organic user feedback from fake, bot-generated, promotional, or deceptive submissions.

---

## 1. What This AI Module Does

When a consumer submits a review on Credify, the AI evaluates the text and generates:
1. **Authenticity Status**:
   - `VERIFIED` (Authenticity Score $\ge 0.70$): Organic, evidence-based review. Automatically published to the public feed.
   - `NEEDS_REVIEW` ($0.40 \le \text{Score} < 0.70$): Borderline review. Sent to the Admin Moderation Queue.
   - `FLAGGED` (Score $< 0.40$): Detected as spam, fake, bot-generated, or smear attack. Hidden and flagged.
2. **Credibility Score** ($0 - 100$): The objective credibility index displayed to consumers next to the subjective 1–5 Star rating.
3. **Review Quality** (`HIGH`, `MEDIUM`, `LOW`): Assesses depth, specificity, and informativeness.
4. **Sentiment Analysis** (`POSITIVE`, `NEUTRAL`, `NEGATIVE`): Detects sentiment polarity.
5. **Linguistic Heuristics Diagnostics**:
   - Lexical Diversity (Type-Token Ratio / vocabulary richness)
   - Uppercase Ratio (detects ALL-CAPS shouting)
   - Exclamation & Punctuation Density (detects spam intensity)
   - Spam & Promotional Keyword Matching
   - Personal Pronoun Density (detects genuine first-hand user context)

---

## 2. Directory Structure

```
credify-ai-service/
├── data/
│   └── credify_reviews_dataset.csv   # 2,000 balanced academic review samples
├── models/
│   ├── authenticity_pipeline.joblib  # Trained Authenticity Classifier
│   ├── quality_pipeline.joblib       # Trained Quality Assessment Classifier
│   ├── sentiment_pipeline.joblib     # Trained Sentiment Classifier
│   ├── metrics.json                  # Training & testing validation metrics
│   └── confusion_matrix.png          # Visual Confusion Matrix chart
├── generate_dataset.py               # Generates & expands review training data
├── linguistic_features.py            # Custom NLP feature extractor
├── train_models.py                   # Model training and validation script
├── evaluate_sample.py                # Interactive CLI tool to test any review
├── ai_service.py                     # Production REST API microservice (Port 8000)
└── README.md                         # This guide
```

---

## 3. How to Use (Step-by-Step)

### Step 1: Test Any Review in Terminal (Interactive Evaluation)
You can test any custom review text immediately without starting a server:

```bash
# Test default benchmark samples (Genuine, Fake, Spam, Smear)
python3 credify-ai-service/evaluate_sample.py

# Test any custom review text of your own:
python3 credify-ai-service/evaluate_sample.py "I used this laptop stand for three weeks. Very sturdy aluminum build, but the rubber feet slide slightly on smooth wood."
```

### Step 2: Start the AI REST Microservice
The Spring Boot backend is pre-configured to communicate with this AI service on `http://localhost:8000`:

```bash
# Start the AI Microservice
python3 credify-ai-service/ai_service.py
```
Output:
```
[INFO] Initializing Credify AI Engine...
[INFO] Models loaded successfully into memory.
[INFO] Credify AI Microservice is running at http://localhost:8000
[INFO] Ready to accept review analysis requests from Spring Boot backend.
```

### Step 3: Re-train the AI Models (Optional)
The models are already trained and saved in the `models/` folder. If you ever want to re-train:

```bash
# Optional: Regenerate dataset
python3 credify-ai-service/generate_dataset.py

# Run the training pipeline
python3 credify-ai-service/train_models.py
```

---

## 4. API Endpoints Reference

| Method | Endpoint | Description | Sample Payload |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Service health status | None |
| `GET` | `/metrics` | Validation metrics (Accuracy, F1, ROC-AUC) | None |
| `POST` | `/analyze` | Analyze single review text (Used by Spring Boot) | `{"text": "Sample review text..."}` |
| `POST` | `/batch-analyze` | Analyze multiple reviews in bulk | `{"reviews": ["Review 1", "Review 2"]}` |

### Sample Response from `/analyze`:
```json
{
  "authenticityScore": 0.9626,
  "credibilityScore": 96.3,
  "authenticityStatus": "VERIFIED",
  "qualityCategory": "HIGH",
  "qualityScore": 88.5,
  "sentiment": "POSITIVE",
  "diagnostics": {
    "lexical_diversity": 0.88,
    "caps_ratio": 0.02,
    "excl_ratio": 0.0,
    "norm_spam_score": 0.0,
    "pronoun_density": 0.45
  }
}
```

---

## 5. Academic Explanation for Your Project Defense / Viva

When explaining your AI component to your supervisor **Mr. Sam Vinoth** or project examiners:

1. **The Machine Learning Approach**:
   - Credify uses an **Ensemble Feature Union** combining **TF-IDF N-grams (1–2 grams)** with a dense **12-dimensional Linguistic & Stylistic Feature Extractor**.
   - This captures both lexical phraseology (e.g. promotional spam tokens, discount phrases) and structural behavioral signals (vocabulary entropy, uppercase shouting, exclamation density, pronoun usage).
2. **The Dual-Signal Architecture**:
   - Traditional platforms mix satisfaction with authenticity into a single 5-star rating.
   - Credify explicitly separates **Subjective Customer Satisfaction** (1–5 Stars) from **Objective Algorithmic Credibility** (0–100 Credibility Index).
3. **Automated Moderation Decision Boundary**:
   - Reviews scoring $\ge 70$ are verified and auto-published.
   - Reviews scoring below 40 are flagged and quarantined.
   - Borderline reviews (40–69) route to human moderators for secondary audit.

