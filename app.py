from flask import Flask, render_template
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import KNeighborsClassifier

app = Flask(__name__)

# Load dataset
data = pd.read_csv("medical_dataset.csv")

# Input and output
X = data["complex"]
y = data["simple"]

# Convert text into vectors
vectorizer = TfidfVectorizer()

X_vectors = vectorizer.fit_transform(X)

# ML Algorithm
model = KNeighborsClassifier(n_neighbors=1)

# Train model
model.fit(X_vectors, y)

@app.route("/")
def home():

    results = []

    for i in range(len(data)):

        text = data["complex"][i]

        # Convert text into vector
        text_vector = vectorizer.transform([text])

        # Predict simplified diagnosis
        prediction = model.predict(text_vector)[0]

        results.append({

            "patient_name": data["patient_name"][i],

            "age": data["age"][i],

            "gender": data["gender"][i],

            "complex": text,

            "simple": prediction
        })

    return render_template(
        "index.html",
        results=results
    )

if __name__ == "__main__":
    app.run(debug=True)