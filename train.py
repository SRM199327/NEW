import os
import re                     # Regular Expression
import pickle                 # serialize
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.metrics import accuracy_score

def clean_text(text):
    if not isinstance(text, str):
        return ""
    text = text.lower()
    text = re.sub(r'[^a-zA-Z0-9\s]', '', text)
    return text

def train_pipeline():
    file_path = r"C:/Users/sasikumar m/Desktop/NEW/spam_dataset_1000_cleaned.csv"   
    if not os.path.exists(file_path):
        print(f"Error: Could not locate data file at '{file_path}'")
        return

    print(f"Reading records from {file_path}...")
    df = pd.read_csv(file_path, encoding='utf-8')
    df.columns = df.columns.str.strip()
    
    # We will use the exact column names printed by your system:
    # 'Email\xa0 Text' (The hidden special character)
    # We will look for it dynamically to be safe
    target_text_col = [col for col in df.columns if 'Email' in col][0]
    target_label_col = [col for col in df.columns if 'Label' in col or 'label' in col][0]

    print(f"Mapping '{target_text_col}' to 'text' and '{target_label_col}' to 'label'...")

    df = df.rename(columns={target_text_col: 'text', target_label_col: 'label'})
    df = df[['text', 'label']]
    
    # Ensure label is treated as a string and normalized
    df['label'] = df['label'].astype(str).str.lower().str.strip()

    # Apply text cleaning
    df['cleaned_text'] = df['text'].apply(clean_text)
    X = df['cleaned_text']
    y = df['label']

    # Splitting the data
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # Vectorization
    vectorizer = TfidfVectorizer(max_features=3000, stop_words='english')
    X_train_tfidf = vectorizer.fit_transform(X_train)
    X_test_tfidf = vectorizer.transform(X_test)

    # Train model
    print("Training model...")
    model = MultinomialNB(alpha=0.1)
    model.fit(X_train_tfidf, y_train)
    
    # Model Verification
    preds = model.predict(X_test_tfidf)
    print(f"⚙️ Model Verification Base Accuracy: {accuracy_score(y_test, preds) * 100:.2f}%")

    # Saving the files
    with open('spam_model.pkl', 'wb') as m_file:
        pickle.dump(model, m_file)
    with open('vectorizer.pkl', 'wb') as v_file:
        pickle.dump(vectorizer, v_file)
    print("✓ Model files generated successfully!")

    # Saving the files
    with open('spam_model.pkl', 'wb') as m_file:
        pickle.dump(model, m_file)
    with open('vectorizer.pkl', 'wb') as v_file:
        pickle.dump(vectorizer, v_file)
    print("✓ Model files generated successfully!")

    # Saving the files
    with open('spam_model.pkl', 'wb') as m_file:
        pickle.dump(model, m_file)
    with open('vectorizer.pkl', 'wb') as v_file:
        pickle.dump(vectorizer, v_file)
    print("✓ Model files ('spam_model.pkl', 'vectorizer.pkl') generated successfully!")

if __name__ == "__main__":
    train_pipeline()