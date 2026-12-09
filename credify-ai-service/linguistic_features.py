"""
Linguistic and Statistical Feature Extractor for Review Analysis.
Computes stylistic, grammatical, and spam-indicator heuristics from raw review text.
"""

import re
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

# Common promotional, spam, or high-pressure tokens
SPAM_TRIGGERS = [
    r"100%", r"guaranteed", r"click", r"link", r"http", r"www\.", r"\.com", r"\.org", r"\.xyz", r"\.biz",
    r"discount", r"promo", r"voucher", r"free gift", r"gift card", r"cashback", r"scam", r"thieves",
    r"criminals", r"buy now", r"order now", r"call \+", r"whatsapp", r"telegram", r"miraculous",
    r"a\+{3,}", r"five billion", r"best in the universe", r"best in the world"
]

# Personal pronouns indicating genuine first-hand consumer experience
PERSONAL_PRONOUNS = [r"\bi\b", r"\bmy\b", r"\bme\b", r"\bmine\b", r"\bwe\b", r"\bour\b", r"\bus\b"]

class LinguisticFeatureExtractor(BaseEstimator, TransformerMixin):
    """
    Extracts dense engineered numerical features from raw review text.
    Implements scikit-learn BaseEstimator and TransformerMixin for seamless Pipeline integration.
    """
    def __init__(self):
        self.spam_regexes = [re.compile(p, re.IGNORECASE) for p in SPAM_TRIGGERS]
        self.pronoun_regexes = [re.compile(p, re.IGNORECASE) for p in PERSONAL_PRONOUNS]

    def fit(self, X, y=None):
        return self

    def extract_single(self, text):
        if not isinstance(text, str):
            text = str(text or "")

        char_len = len(text)
        words = re.findall(r"\b[A-Za-z0-9'-]+\b", text)
        word_count = len(words)

        if word_count == 0:
            return [0.0] * 12

        # 1. Word count (normalized)
        norm_word_count = min(1.0, word_count / 150.0)

        # 2. Average word length
        avg_word_len = sum(len(w) for w in words) / word_count
        norm_avg_word_len = min(1.0, avg_word_len / 12.0)

        # 3. Capitalization ratio (ALL-CAPS SHOUTING)
        caps_count = sum(1 for c in text if c.isupper())
        caps_ratio = caps_count / max(1, char_len)

        # 4. Exclamation mark density
        excl_count = text.count("!")
        excl_ratio = min(1.0, excl_count / max(1, word_count))

        # 5. Question mark density
        quest_count = text.count("?")
        quest_ratio = min(1.0, quest_count / max(1, word_count))

        # 6. Punctuation density (non-alphanumeric, non-space)
        punct_count = len(re.findall(r"[^\w\s]", text))
        punct_density = punct_count / max(1, char_len)

        # 7. Lexical Diversity (Type-Token Ratio)
        lower_words = [w.lower() for w in words]
        unique_words = len(set(lower_words))
        lexical_diversity = unique_words / word_count

        # 8. Spam trigger matches count
        spam_matches = sum(len(rgx.findall(text)) for rgx in self.spam_regexes)
        norm_spam_score = min(1.0, spam_matches / 3.0)

        # 9. Personal experience pronoun density
        pronoun_matches = sum(len(rgx.findall(text)) for rgx in self.pronoun_regexes)
        pronoun_density = min(1.0, pronoun_matches / max(1, word_count * 0.15))

        # 10. Digit / Number count (prices, durations, models)
        digit_count = sum(1 for c in text if c.isdigit())
        digit_ratio = min(1.0, digit_count / max(1, char_len))

        # 11. Repeated word ratio (e.g., "good good good good")
        repeated_words = word_count - unique_words
        repeat_ratio = repeated_words / max(1, word_count)

        # 12. Character count (log-scaled proxy)
        norm_char_len = min(1.0, char_len / 800.0)

        return [
            norm_word_count,
            norm_avg_word_len,
            caps_ratio,
            excl_ratio,
            quest_ratio,
            punct_density,
            lexical_diversity,
            norm_spam_score,
            pronoun_density,
            digit_ratio,
            repeat_ratio,
            norm_char_len
        ]

    def transform(self, X):
        features = [self.extract_single(text) for text in X]
        return np.array(features, dtype=np.float32)

    def get_feature_names_out(self, input_features=None):
        return np.array([
            "norm_word_count",
            "norm_avg_word_len",
            "caps_ratio",
            "excl_ratio",
            "quest_ratio",
            "punct_density",
            "lexical_diversity",
            "norm_spam_score",
            "pronoun_density",
            "digit_ratio",
            "repeat_ratio",
            "norm_char_len"
        ])

