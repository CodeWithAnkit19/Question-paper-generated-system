import os

import joblib
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)

CORS(app, resources={
    r"/*": {
        "origins": "http://localhost:3000"
    }
})

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "difficulty_model.joblib")

# Load the trained ML model
model = joblib.load(MODEL_PATH)

@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "success": True,
        "message": "PaperForge ML service is running."
    })


@app.route("/predict", methods=["POST"])
def predict_difficulty():
    data = request.get_json(silent=True) or {}

    question = str(data.get("question", "")).strip()

    if not question:
        return jsonify({
            "success": False,
            "message": "Question text is required."
        }), 400

    question_type = str(data.get("questionType", "")).strip()
    marks = data.get("marks", "")

    # Keep the input format consistent with model training
    text = (
        f"Question: {question} "
        f"Question Type: {question_type} "
        f"Marks: {marks}"
    )

    prediction = model.predict([text])[0]
    probabilities = model.predict_proba([text])[0]

    confidence_scores = {
        str(label): round(float(score) * 100, 2)
        for label, score in zip(model.classes_, probabilities)
    }

    return jsonify({
        "success": True,
        "predictedDifficulty": str(prediction),
        "confidence": confidence_scores[str(prediction)],
        "probabilities": confidence_scores
    })


if __name__ == "__main__":
    print("Starting PaperForge ML Service...")
    app.run(host="127.0.0.1", port=5001, debug=False)
