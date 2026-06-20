import re
import pandas as pd

def remove_reference_numbers():
    print("Reading spam_dataset_1000.csv...")
    df = pd.read_csv('spam_dataset_1000.csv')
    
    # Python Regular Expression to identify 'Ref' followed by an optional space, '#', and digits
    # (?i) makes it case-insensitive so it catches 'Ref', 'ref', 'REF' etc.
    ref_pattern = r'(?i)\bref\s*#\s*\d+\.?'
    
    print("Removing reference numbers from text column...")
    # Apply regex replacement and strip trailing whitespace strings clean
    df['text'] = df['text'].astype(str).str.replace(ref_pattern, '', regex=True).str.strip()
    
    # Save to a brand new cleaned output file
    output_filename = 'spam_dataset_1000_cleaned.csv'
    df.to_csv(output_filename, index=False)
    print(f"Success! Cleaned data saved as '{output_filename}'")

if __name__ == "__main__":
    remove_reference_numbers()