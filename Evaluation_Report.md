# PII Redaction Tool Evaluation Report

## Evaluation Methodology

Since the provided `Red Herring Prospectus.docx` does not have an accompanying "Ground Truth" label map (a dataset detailing exactly where every piece of PII is located), it is impossible to calculate true objective accuracy metrics directly on the document itself.

To evaluate the script's effectiveness, we created a **Synthetic Ground Truth Test** (`evaluate.py`). This test features a paragraph of text intentionally seeded with various forms of PII (Names, Addresses, Emails, Phones, SSNs, IPs, CCs) alongside non-PII text (like order numbers) to test both detection capability and false-positive resilience.

## Test Results

* **True Positives (Correctly redacted PII):** 9
* **False Positives (Non-PII incorrectly redacted):** 3
* **False Negatives (Missed PII):** 0

### Metrics

* **Recall: 1.00 (100%)**
  * The tool successfully identified and redacted *all* instances of PII present in the synthetic dataset. This high recall is achieved due to the strictness of the Regular Expressions combined with the wide net cast by the `spaCy` NER model. In a real-world scenario like handling a Prospectus, high recall is generally preferred over high precision (it's better to accidentally redact a non-sensitive word than to leak a real SSN).

* **Precision: 0.75 (75%)**
  * 75% of the items the tool decided to redact were actual PII. The remaining 25% were False Positives.

### Analysis of False Positives

During the test, the script falsely identified the following strings as PII:
* `"SSN"` (Flagged by NER as `ORG`)
* `"DOB"` (Flagged by NER as `ORG`)
* `"Order"` (Flagged by NER as `PERSON`)

**Why did this happen?** 
Machine Learning models (like the `en_core_web_sm` NER model we used) rely heavily on capitalization and sentence structure context. Short acronyms or capitalized nouns at the start of sentences ("Order number 993481...") are frequently misclassified by lightweight models as Organizations or Names. 

**Possible Mitigations:**
To improve precision in a production environment, one could:
1. Implement an "Allowlist" of common non-PII business terms (e.g., "Order", "Ticket", "SSN", "DOB") that override the NER model.
2. Use a larger, more contextually aware Transformer model (like `roberta-base`) instead of the small `spaCy` statistical model, at the cost of significantly higher processing time.
