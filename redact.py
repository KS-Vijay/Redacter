import re
import spacy
from docx import Document
from faker import Faker

# Initialize models
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Downloading language model for the spacy")
    from spacy.cli import download
    download("en_core_web_sm")
    nlp = spacy.load("en_core_web_sm")

faker = Faker()
Faker.seed(42) # For reproducible fakes

# Mapping to keep replacement consistent across the document
pii_mapping = {}

def get_fake_value(original_text, entity_type):
    """Returns a consistent fake value for a given PII string."""
    if original_text in pii_mapping:
        return pii_mapping[original_text]
    
    if entity_type == 'EMAIL':
        fake_val = faker.email()
    elif entity_type == 'PHONE':
        fake_val = faker.numerify('+## ##########')
    elif entity_type == 'SSN':
        fake_val = faker.ssn()
    elif entity_type == 'CC':
        fake_val = faker.credit_card_number()
    elif entity_type == 'IP':
        fake_val = faker.ipv4()
    elif entity_type == 'DOB':
        fake_val = faker.date_of_birth().strftime('%Y-%m-%d')
    elif entity_type == 'PERSON':
        fake_val = faker.name()
    elif entity_type == 'ORG':
        fake_val = faker.company()
    elif entity_type in ['GPE', 'FAC', 'LOC']:
        fake_val = faker.address().replace('\n', ', ')
    else:
        fake_val = f"<REDACTED_{entity_type}>"
        
    pii_mapping[original_text] = fake_val
    return fake_val

# Regular expressions for deterministic PII types
REGEX_PATTERNS = {
    'EMAIL': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b',
    # Matches international phone formats +XX XXXXXXXXXX
    'PHONE': r'(?:(?:\+|00)\d{1,3}[\s-]?)?(?:\(?\d{2,4}\)?[\s-]?)?\d{3,4}[\s-]?\d{3,4}[\s-]?\d{3,4}',
    'SSN': r'\b\d{3}-\d{2}-\d{4}\b',
    'CC': r'\b(?:\d[ -]*?){13,16}\b',
    'IP': r'\b(?:\d{1,3}\.){3}\d{1,3}\b',
    'DOB': r'\b(?:19|20)\d{2}[-/]\d{2}[-/]\d{2}\b|\b\d{2}[-/]\d{2}[-/](?:19|20)\d{2}\b'
}

def detect_pii(text):
    """Detects PII spans in the given text using Regex and NER."""
    spans = []
    
    # 1. Regular Expressions for Structured PII
    for entity_type, pattern in REGEX_PATTERNS.items():
        for match in re.finditer(pattern, text):
            original = match.group()
            # Filter weak regex matches
            if entity_type == 'PHONE':
                digits = re.sub(r'\D', '', original)
                if len(digits) < 10 or len(digits) > 15:
                    continue
            if entity_type == 'CC':
                digits = re.sub(r'\D', '', original)
                if len(digits) < 13 or len(digits) > 16:
                    continue
                    
            spans.append({
                'start': match.start(),
                'end': match.end(),
                'label': entity_type,
                'text': original
            })
            
    # 2. Named Entity Recognition (NER) for Unstructured PII
    doc = nlp(text)
    for ent in doc.ents:
        if ent.label_ in ['PERSON', 'ORG', 'GPE', 'FAC', 'LOC']:
            # Optional: Filter out generic words incorrectly labeled by NER
            if len(ent.text) > 2:
                spans.append({
                    'start': ent.start_char,
                    'end': ent.end_char,
                    'label': ent.label_,
                    'text': ent.text
                })
            
    # Resolve overlapping spans (longest match wins)
    spans.sort(key=lambda x: (x['start'], -x['end']))
    
    filtered_spans = []
    last_end = -1
    for span in spans:
        if span['start'] >= last_end:
            filtered_spans.append(span)
            last_end = span['end']
            
    return filtered_spans

def redact_text(text):
    """Redacts PII from a single string."""
    if not text.strip():
        return text
        
    spans = detect_pii(text)
    
    # Replace from end to start to maintain index validity
    for span in reversed(spans):
        fake_val = get_fake_value(span['text'], span['label'])
        text = text[:span['start']] + fake_val + text[span['end']:]
        
    return text

def redact_docx(input_path, output_path):
    """Reads a DOCX, redacts PII, and saves the output."""
    print(f"Reading document: {input_path}")
    doc = Document(input_path)
    
    # Process paragraph texts
    for para in doc.paragraphs:
        if para.text.strip():
            # Trade-off: Operating at the paragraph level instead of run level 
            # might lose some inline formatting (e.g., bolding parts of a word).
            # However, NER models perform best on full sentences/paragraphs.
            para.text = redact_text(para.text)
            
    # Process text inside tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    if para.text.strip():
                        para.text = redact_text(para.text)
                        
    doc.save(output_path)
    print(f"Redaction complete. Output saved to: {output_path}")

if __name__ == "__main__":
    import sys
    input_file = sys.argv[1] if len(sys.argv) > 1 else "Red Herring Prospectus.docx"
    output_file = sys.argv[2] if len(sys.argv) > 2 else "Redacted_Red_Herring_Prospectus.docx"
    
    redact_docx(input_file, output_file)
