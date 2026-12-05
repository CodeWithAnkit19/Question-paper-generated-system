
import os
import json
from datetime import datetime

import joblib
from pymongo import MongoClient

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

# Database configuration
MONGO_URL = "mongodb://127.0.0.1:27017"
DATABASE_NAME = "PaperForge"
COLLECTION_NAME = "questions"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "difficulty_model.joblib")
REPORT_PATH = os.path.join(BASE_DIR, "evaluation_report.json")


def load_dataset():
    client = MongoClient(MONGO_URL)

    try:
        collection = client[DATABASE_NAME][COLLECTION_NAME]

        documents = list(
            collection.find(
                {},
                {
                    "_id": 0,
                    "question": 1,
                    "difficulty": 1,
                    "questionType": 1,
                    "marks": 1
                }
            )
        )

        return documents

    finally:
        client.close()


def prepare_dataset(documents):
    texts = []
    labels = []

    for item in documents:
        question = str(item.get("question", "")).strip()
        difficulty = str(item.get("difficulty", "")).strip().title()
        question_type = str(item.get("questionType", "")).strip()
        marks = item.get("marks", "")

        if not question:
            continue

        if difficulty not in ["Easy", "Medium", "Hard"]:
            continue

        text = (
            f"Question: {question} "
            f"Question Type: {question_type} "
            f"Marks: {marks}"
        )

        texts.append(text)
        labels.append(difficulty)

    return texts, labels


def train_model():
    print("\nPAPERFORGE MACHINE LEARNING")
    print("=" * 40)

    documents = load_dataset()
    texts, labels = prepare_dataset(documents)

    print("Total usable questions:", len(texts))

    class_counts = {
        label: labels.count(label)
        for label in ["Easy", "Medium", "Hard"]
    }

    print("Class distribution:", class_counts)

    if len(texts) < 30 or len(set(labels)) < 3:
        raise ValueError(
            "Insufficient labelled data for training."
        )

    if min(class_counts.values()) < 5:
        raise ValueError(
            "At least 5 examples per class are required."
        )

    X_train, X_test, y_train, y_test = train_test_split(
        texts,
        labels,
        test_size=0.25,
        random_state=42,
        stratify=labels
    )

    pipeline = Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                lowercase=True,
                stop_words="english",
                ngram_range=(1, 2),
                max_features=3000
            )
        ),
        (
            "classifier",
            LogisticRegression(
                max_iter=1000,
                class_weight="balanced",
                random_state=42
            )
        )
    ])

    print("\nTraining model...")
    pipeline.fit(X_train, y_train)

    predictions = pipeline.predict(X_test)

    accuracy = accuracy_score(y_test, predictions)

    report = classification_report(
        y_test,
        predictions,
        labels=["Easy", "Medium", "Hard"],
        output_dict=True,
        zero_division=0
    )

    matrix = confusion_matrix(
        y_test,
        predictions,
        labels=["Easy", "Medium", "Hard"]
    )

    print("\nTEST RESULTS")
    print("=" * 40)
    print("Training samples:", len(X_train))
    print("Testing samples:", len(X_test))
    print("Accuracy:", round(accuracy * 100, 2), "%")

    print("\nClassification Report:")
    print(
        classification_report(
            y_test,
            predictions,
            labels=["Easy", "Medium", "Hard"],
            zero_division=0
        )
    )

    print("Confusion Matrix:")
    print(matrix)

    # Save the evaluated model for application use.
    # The model has been evaluated on a separate test split.
    joblib.dump(pipeline, MODEL_PATH)

    evaluation = {
        "algorithm": "TF-IDF + Logistic Regression",
        "dataset_size": len(texts),
        "training_samples": len(X_train),
        "testing_samples": len(X_test),
        "accuracy": float(accuracy),
        "class_distribution": class_counts,
        "classification_report": report,
        "confusion_matrix": matrix.tolist(),
        "classes": ["Easy", "Medium", "Hard"],
        "trained_at": datetime.now().isoformat()
    }

    with open(REPORT_PATH, "w", encoding="utf-8") as file:
        json.dump(evaluation, file, indent=4)

    print("\nModel saved:", MODEL_PATH)
    print("Evaluation saved:", REPORT_PATH)
    print("\nTraining completed successfully.")


if __name__ == "__main__":
    train_model()
