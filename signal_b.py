"""Signal B — Stylometric heuristics (pure Python).

Captures structural statistics of the writing rather than meaning. AI output trends
uniform (even sentence lengths, steady vocabulary, regular punctuation); human writing
is more variable. Each of three sub-metrics is normalized to an AI-likelihood in [0, 1]
and averaged into Signal B's score.

Output format (per planning.md §1):
    {
      "ai_likelihood": <float 0-1>,
      "metrics": {
        "sentence_length_variance": <float>,
        "type_token_ratio": <float>,
        "punctuation_density": <float>
      }
    }
"""

import re
import statistics

_SENTENCE_SPLIT = re.compile(r"[.!?]+")
_WORD = re.compile(r"[A-Za-z']+")
_PUNCT = re.compile(r"[.,!?;:\"'()\-—]")


def _clamp(value):
    return max(0.0, min(1.0, value))


def _split_sentences(text):
    return [s.strip() for s in _SENTENCE_SPLIT.split(text) if s.strip()]


def _words(text):
    return _WORD.findall(text.lower())


def analyze(text):
    """Run Signal B on `text`. Returns {"ai_likelihood": float, "metrics": {...}}."""
    sentences = _split_sentences(text)
    words = _words(text)
    n_words = len(words)

    # Each sub-metric is centered at 0.5 (neutral) so that typical/uninformative prose does
    # not bias the signal; only genuine structural evidence pushes toward 0 (human) or 1 (AI).

    # --- Metric 1: sentence-length variance (in words). Low variance -> uniform -> AI. ---
    sentence_lengths = [len(_words(s)) for s in sentences] or [n_words]
    if len(sentence_lengths) > 1:
        sentence_length_variance = statistics.pvariance(sentence_lengths)
    else:
        sentence_length_variance = 0.0
    # Neutral at variance ~25; very uniform -> AI, very bursty (human) -> 0.
    var_score = _clamp(1.0 - (sentence_length_variance / 50.0))

    # --- Metric 2: type-token ratio (vocabulary diversity). Low diversity -> AI. ---
    type_token_ratio = (len(set(words)) / n_words) if n_words else 0.0
    # Neutral at a typical TTR of 0.85; lower diversity nudges toward AI.
    ttr_score = _clamp(0.5 + (0.85 - type_token_ratio) * 2.5)

    # --- Metric 3: punctuation density (marks per word). Sparse/uniform -> AI. ---
    punctuation_density = (len(_PUNCT.findall(text)) / n_words) if n_words else 0.0
    # Neutral at a typical density of 0.10; sparser (long uniform clauses) nudges toward AI.
    punct_score = _clamp(0.5 + (0.10 - punctuation_density) * 3.0)

    ai_likelihood = round((var_score + ttr_score + punct_score) / 3.0, 4)

    return {
        "ai_likelihood": ai_likelihood,
        "metrics": {
            "sentence_length_variance": round(sentence_length_variance, 4),
            "type_token_ratio": round(type_token_ratio, 4),
            "punctuation_density": round(punctuation_density, 4),
        },
    }
