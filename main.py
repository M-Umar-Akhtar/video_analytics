from analyzer import analyze_video
from heatmap_generation import generate_liquid_heatmap
from regions import REGIONS
from paths import PATHS, FLOOR_PLAN_REGIONS
from ultralytics import YOLO
import cv2
import sys
from contextlib import redirect_stdout
from pathlib import Path

def load_model():
    return YOLO("yolov8n.pt", verbose=False)  # Nano version (fast + lightweight)

# def run_video_analytics(video_path,floor_path,store_id):
#     model = load_model()
#     counts = analyze_video(video_path,model, REGIONS)
#     map_img = cv2.imread(floor_path)
#     heat = generate_liquid_heatmap(map_img, counts, PATHS, FLOOR_PLAN_REGIONS)
#     BASE_DIR = Path(__file__).resolve().parent.parent   # backend/
#     HEATMAP_DIR = BASE_DIR / "data" / "heatmap"
#     HEATMAP_DIR.mkdir(parents=True, exist_ok=True)
#     output_path = HEATMAP_DIR / f"store_{store_id}_heatmap.png"
#     output_path = str(output_path)
#     cv2.imwrite(output_path, heat)
#     return output_path,counts

def get_floor_map_path(filename="Floor_map1.png"):
    current = Path(__file__).resolve()

    # climb up until we find "analytics" folder
    for parent in current.parents:
        if (parent / "analytics").exists():
            analytics_dir = parent / "analytics"
            break
    else:
        # fallback: assume current parent structure
        analytics_dir = current.parent

    # now safely build path
    floor_map_path = analytics_dir / "floor_map" / filename

    if not floor_map_path.exists():
        raise FileNotFoundError(f"Floor map not found at: {floor_map_path}")

    return floor_map_path

def run_video_analytics(video_path):
    model = load_model()
    counts = analyze_video(video_path, model, REGIONS)
    FLOOR_PATH = get_floor_map_path()
    print("FLOOR_PATH: ",FLOOR_PATH)
    map_img = cv2.imread(str(FLOOR_PATH))
    heat = generate_liquid_heatmap(map_img, counts, PATHS, FLOOR_PLAN_REGIONS)
    # cv2.imwrite → encode to memory
    success, buffer = cv2.imencode(".png", heat)

    if not success:
        raise Exception("Failed to encode heatmap image")

    return buffer.tobytes(), counts

# =========================
# CLI ENTRY POINT
# =========================
if __name__ == "__main__":
    print(get_floor_map_path())
    # if len(sys.argv) < 4:
    #     print("Usage: python main.py <video_path> <floor_image_path> <store_id>")
    #     sys.exit(1)

    # video_path = "analytics\videos\storevideo1.mp4"
    # floor_path = "analytics\floor_map\Floor_map1.png"
    # store_id = 1

    # output_path, counts = run_video_analytics(video_path, floor_path, store_id)

    # print("\nHeatmap saved at:", output_path)
    # print("Counts:", counts)
