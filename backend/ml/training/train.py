import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
import joblib
import os

def train():
    data_path = os.path.join(os.path.dirname(__file__), "../data/symptoms.csv")
    df = pd.read_csv(data_path)
    
    # Train Department Classifier
    dept_pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(stop_words='english')),
        ('clf', LogisticRegression(max_iter=200))
    ])
    dept_pipeline.fit(df['symptoms'], df['department'])
    
    # Train Priority Classifier
    priority_pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(stop_words='english')),
        ('clf', LogisticRegression(max_iter=200))
    ])
    priority_pipeline.fit(df['symptoms'], df['priority'])
    
    # Save models
    models_dir = os.path.join(os.path.dirname(__file__), "../models")
    joblib.dump(dept_pipeline, os.path.join(models_dir, "dept_model.joblib"))
    joblib.dump(priority_pipeline, os.path.join(models_dir, "priority_model.joblib"))
    
    print("Models trained and saved successfully.")

if __name__ == "__main__":
    train()
