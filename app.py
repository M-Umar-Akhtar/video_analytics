# app.py

from flask import Flask, request, jsonify
import tempfile
import os
import base64

from main import run_video_analytics

app = Flask(__name__)

@app.route("/", methods=["GET"])
def startup():
    return {"status": "ok"}

@app.route("/analyze", methods=["POST"])
def analyze_video():
    try:
        file = request.files.get("video")

        if not file:
            return jsonify({"error": "No video provided"}), 400

        # -----------------------------
        # SAVE TEMP VIDEO (LOCAL MACHINE)
        # -----------------------------
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as temp_video:
            file.save(temp_video.name)
            temp_video_path = temp_video.name

        # -----------------------------
        # RUN ANALYTICS
        # -----------------------------
       
        heatmap_bytes, counts = run_video_analytics(temp_video_path)
        
        # cleanup temp file
        os.remove(temp_video_path)

        # -----------------------------
        # RETURN RESPONSE
        # -----------------------------
        heatmap_b64 = base64.b64encode(heatmap_bytes).decode()
        return {
            "heatmap": heatmap_b64,  # send as base64
            "counts": counts
        }

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(port=5000, debug=True)