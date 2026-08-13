from redact import detect_pii

# Synthetic Ground Truth to evaluate the script's accuracy
# We use this because we don't have labeled ground truth for the Prospectus docx.
test_text = """
Contact Mr. John Doe at john.doe@example.com or his phone +1 555-019-8372.
He works at Acme Corp and lives in Springfield.
His SSN is 000-11-2222 and DOB is 1980-05-15.
The server IP is 192.168.1.1.
Please pay using credit card 4111 1111 1111 1111.
Order number 993481 should NOT be redacted.
"""

# Expected entities (text, label)
# Note: NER might not capture full addresses perfectly, so we use 'Springfield' as GPE for reliable testing.
expected_entities = [
    ("John Doe", "PERSON"),
    ("john.doe@example.com", "EMAIL"),
    ("+1 555-019-8372", "PHONE"),
    ("Acme Corp", "ORG"),
    ("Springfield", "GPE"),
    ("000-11-2222", "SSN"),
    ("1980-05-15", "DOB"),
    ("192.168.1.1", "IP"),
    ("4111 1111 1111 1111", "CC")
]

def evaluate():
    print("Running evaluation on synthetic text...")
    predicted_spans = detect_pii(test_text)
    
    true_positives = 0
    false_positives = 0
    false_negatives = 0
    
    found_expected = []
    
    # Calculate Recall (Did we find the PII we expected to find?)
    for expected_text, expected_label in expected_entities:
        found = False
        for pred in predicted_spans:
            # Soft match to account for slight boundary differences (e.g., trailing spaces)
            if expected_text in pred['text'] or pred['text'] in expected_text:
                true_positives += 1
                found = True
                found_expected.append(pred)
                break
        if not found:
            false_negatives += 1
            print(f"[-] Missed (False Negative): '{expected_text}' ({expected_label})")
            
    # Calculate Precision (Did we predict things that weren't PII?)
    for pred in predicted_spans:
        if pred not in found_expected:
            false_positives += 1
            print(f"[+] Over-redacted (False Positive): '{pred['text']}' ({pred['label']})")
                
    precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0
    recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0
    f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
    
    print("\n--- Evaluation Results ---")
    print(f"True Positives: {true_positives}")
    print(f"False Positives: {false_positives}")
    print(f"False Negatives: {false_negatives}")
    print(f"Precision: {precision:.2f} (How much of what we redacted was actually PII?)")
    print(f"Recall: {recall:.2f} (How much of the total PII did we successfully catch?)")
    print(f"F1-Score: {f1:.2f}")
    
    return precision, recall, f1

if __name__ == "__main__":
    evaluate()
