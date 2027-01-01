import os
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

# Sample toy dataset
data = [
    # Cardiology / Emergency
    ("Severe chest pain radiating to the left arm", "Cardiology", "EMERGENCY"),
    ("Crushing chest pressure, sweating, and difficulty breathing", "Cardiology", "EMERGENCY"),
    
    # Emergency Medicine / Emergency
    ("Deep cut on the leg with excessive bleeding", "Emergency Medicine", "EMERGENCY"),
    ("I fell and my arm bone is sticking out and bleeding", "Emergency Medicine", "EMERGENCY"),
    
    # Neurology / Emergency
    ("Sudden weakness on one side of the face and slurred speech", "Neurology", "EMERGENCY"),
    ("My grandfather had a seizure and won't wake up", "Neurology", "EMERGENCY"),
    
    # Ophthalmology / Urgent
    ("Sudden blurry vision in my right eye", "Ophthalmology", "URGENT"),
    ("I got some chemical splashed into my eyes", "Ophthalmology", "URGENT"),
    
    # Gastroenterology / Urgent
    ("Severe stomach pain and vomiting all night", "Gastroenterology", "URGENT"),
    ("Constant nausea and sharp abdominal pain", "Gastroenterology", "URGENT"),
    
    # General Medicine / Normal
    ("I have a mild fever and a sore throat", "General Medicine", "NORMAL"),
    ("Headache and mild cough for two days", "General Medicine", "NORMAL"),
    
    # Dermatology / Normal
    ("Red itchy rash on my arms", "Dermatology", "NORMAL"),
    ("My skin is flaking and slightly itchy", "Dermatology", "NORMAL"),
    
    # Orthopedics / Normal
    ("My knee has been swelling quite a bit after jogging", "Orthopedics", "NORMAL"),
    ("Joint pain in the morning", "Orthopedics", "NORMAL"),
]

def train_model():
    X = [item[0] for item in data]
    # We will train two models: one for department, one for priority
    y_dept = [item[1] for item in data]
    y_prio = [item[2] for item in data]
    
    dept_pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(ngram_range=(1, 2))),
        ('clf', LogisticRegression(class_weight='balanced'))
    ])
    
    prio_pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(ngram_range=(1, 2))),
        ('clf', LogisticRegression(class_weight='balanced'))
    ])
    
    dept_pipeline.fit(X, y_dept)
    prio_pipeline.fit(X, y_prio)
    
    # Ensure models directory exists
    models_dir = os.path.join(os.path.dirname(__file__), "..", "models")
    os.makedirs(models_dir, exist_ok=True)
    
    joblib.dump(dept_pipeline, os.path.join(models_dir, "symptom_dept_model.pkl"))
    joblib.dump(prio_pipeline, os.path.join(models_dir, "symptom_prio_model.pkl"))
    
    print("Models trained and saved successfully.")

if __name__ == "__main__":
    train_model()
