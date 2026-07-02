"""Confidence scoring — combines Signal A and Signal B per planning.md §1 and §2.

- combined_score = 0.6 * signalA + 0.4 * signalB
- verdict thresholds:  >= 0.65 -> likely_ai;  <= 0.35 -> likely_human;  else uncertain
- confidence = 0.5 * distance + 0.5 * agreement
    distance  = abs(combined_score - 0.5) * 2   (0 at the boundary, 1 at the extremes)
    agreement = 1 - abs(signalA - signalB)      (1 when the signals match, 0 when opposite)
"""

WEIGHT_A = 0.6
WEIGHT_B = 0.4

AI_THRESHOLD = 0.65
HUMAN_THRESHOLD = 0.35


def score(signal_a_ai, signal_b_ai):
    """Combine two AI-likelihoods into a verdict, combined score, and confidence."""
    combined_score = WEIGHT_A * signal_a_ai + WEIGHT_B * signal_b_ai

    if combined_score >= AI_THRESHOLD:
        result = "likely_ai"
    elif combined_score <= HUMAN_THRESHOLD:
        result = "likely_human"
    else:
        result = "uncertain"

    distance = abs(combined_score - 0.5) * 2
    agreement = 1 - abs(signal_a_ai - signal_b_ai)
    confidence = round(0.5 * distance + 0.5 * agreement, 2)

    return {
        "result": result,
        "combined_score": round(combined_score, 4),
        "confidence": confidence,
    }
