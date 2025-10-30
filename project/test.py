from flask import Flask, request, render_template, jsonify
from google import genai
import base64

# ✅ Initialize Gemini client
import os
client = genai.Client(api_key=("AIzaSyD2sgsTrGOscESRZrgV7tn9lIHqFZ90ddk"))
  # replace with your actual API key

# ✅ Choose a valid model
MODEL_NAME = "gemini-2.0-flash"  # supports text + image

app = Flask(__name__)

# 🧠 Veterinary system prompt
SYSTEM_PROMPT = """You are a veterinary assistant AI.
Always provide:
 Possible pet disease(s) based on symptoms.
 Home care steps (if safe).
"""

# 🐾 Simple fallback dictionary
VET_DICT = {
    "vomiting": "Possible issues: food poisoning, gastritis, intestinal parasites.",
    "cough": "Possible issues: kennel cough, respiratory infection, asthma.",
    "itching": "Possible issues: skin allergy, flea infestation, dermatitis.",
    "limping": "Possible issues: bone fracture, sprain, arthritis.",
    "not eating": "Possible issues: fever, dental problems, stomach infection."
}


@app.route("/")
def home():
    return render_template("index.html")


# 💬 Handle text queries
@app.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.json
        user_message = data.get("message")

        if not user_message:
            return jsonify({"error": "No message provided"}), 400

        # ✅ Generate text response from Gemini
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=[
                SYSTEM_PROMPT,
                f"Pet owner says: {user_message}\nGive veterinary advice."
            ]
        )

        reply = getattr(response, "text", "").strip()

        # 🩹 fallback
        if not reply or "I cannot" in reply:
            for symptom, solution in VET_DICT.items():
                if symptom in user_message.lower():
                    reply = f"(Fallback Suggestion)\n{solution}\n⚠️ Please consult a vet if it continues."
                    break
            else:
                reply = "(Fallback Suggestion) I could not identify this. Please consult a vet."

        return jsonify({"reply": reply})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# 🖼️ Handle image + prompt
@app.route("/analyze", methods=["POST"])
def analyze():
    try:
        if "image" not in request.files:
            return jsonify({"error": "No image uploaded"}), 400

        img = request.files["image"]
        prompt = request.form.get("prompt", "Analyze this veterinary image.")

        # Convert image to base64
        img_bytes = img.read()
        img_base64 = base64.b64encode(img_bytes).decode("utf-8")

        # ✅ Generate multimodal response
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=[
                SYSTEM_PROMPT,
                prompt,
                {
                    "inline_data": {
                        "mime_type": img.content_type,
                        "data": img_base64
                    }
                }
            ]
        )

        reply = getattr(response, "text", "").strip()
        if not reply:
            reply = "(Fallback) Could not analyze the image. Please consult a vet."

        return jsonify({"reply": reply})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True) 