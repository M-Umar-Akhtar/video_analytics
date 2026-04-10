import cv2
import numpy as np
from collections import defaultdict
from shapely.geometry import Point

REGION_COLORS = {
    "Cash": (0, 255, 255), 
    "Refrigerator": (255, 165, 0),     
    "Coffee": (0, 255, 0),  
    "Aisle1": (0, 0, 255),       
    "ATM": (255, 0, 255),          
    "Aisle2": (0, 0, 255),        
    "Aisle3": (0, 0, 255),         
    "Aisle4": (0, 0, 255),         
}

def get_center(box):
    x1, y1, x2, y2 = box
    return int((x1 + x2) / 2), int((y1 + y2) / 2)

def find_region(cx, cy, regions):
    point = Point(cx, cy)
    for name, polygon in regions.items():
        if polygon.contains(point):
            return name
    return None


def draw_regions(frame, regions):
    for name, polygon in regions.items():
        color = REGION_COLORS.get(name, (255, 255, 255))  # fallback to white
        
        # Get polygon points
        pts = [(int(x), int(y)) for x, y in polygon.exterior.coords]
        
        # Draw polygon edges
        for i in range(len(pts)-1):
            cv2.line(frame, pts[i], pts[i+1], color, 2)
        
        # Get centroid (center) of the polygon
        centroid = polygon.centroid
        x_center = int(centroid.x)
        y_center = int(centroid.y)
        
        # Get text size to draw background rectangle
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.6
        thickness = 2
        (text_width, text_height), baseline = cv2.getTextSize(name, font, font_scale, thickness)
        
        # Calculate background rectangle coordinates
        padding = 5
        rect_x1 = x_center - text_width // 2 - padding
        rect_y1 = y_center - text_height // 2 - padding
        rect_x2 = x_center + text_width // 2 + padding
        rect_y2 = y_center + text_height // 2 + padding + baseline
        
        # Draw light grey background rectangle
        cv2.rectangle(frame, (rect_x1, rect_y1), (rect_x2, rect_y2), (200, 200, 200), -1)
        
        # Draw text centered on the polygon
        text_x = x_center - text_width // 2
        text_y = y_center + text_height // 2
        cv2.putText(frame, name, (text_x, text_y), font, font_scale, color, thickness)


def analyze_video(video_path, model, regions, save_path="videos/analyzed_video.mp4"):
    cap = cv2.VideoCapture(video_path)

    # Get video properties
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    frame_skip = 5
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    final_frames = total_frames // frame_skip 
    final_frames = final_frames // 30
    #print("final frames: ",final_frames)
    # Video writer
    fourcc = cv2.VideoWriter_fourcc(*'avc1')  # 'mp4v' or 'XVID'
    out = cv2.VideoWriter(save_path, fourcc, final_frames, (width, height))

    # region -> person_id -> frames_inside
    region_dwell = defaultdict(lambda: defaultdict(int))
    frame_id = 0

    # dwell-time rule
    FPS_ASSUMED = 30
    DWELL_SECONDS = 2
    MIN_FRAMES_IN_REGION = int((FPS_ASSUMED / frame_skip) * DWELL_SECONDS)

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame_id += 1
        if frame_id % frame_skip != 0:
            continue

        # TRACKING
        results = model.track(frame, persist=True, classes=[0])[0]

        draw_regions(frame, regions)

        # If no tracking IDs yet
        if results.boxes.id is not None:
            for box, cls, track_id in zip(results.boxes.xyxy, results.boxes.cls, results.boxes.id):
                if int(cls) != 0:
                    continue

                track_id = int(track_id)
                x1, y1, x2, y2 = map(int, box)
                cx, cy = get_center((x1, y1, x2, y2))
                region = find_region(cx, cy, regions)

                # Draw bounding box
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0,0,255), 2)

                label = f"ID {track_id}"
                if region:
                    label += f" | {region}"
                    region_dwell[region][track_id] += 1

                cv2.putText(frame, label, (x1, y1-10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,255), 2)

        # Show frame
        #cv2.imshow("Retail Analytics Debug View", frame)

        # Save frame to video
        out.write(frame)

        # if cv2.waitKey(1) & 0xFF == ord('q'):
        #     break

    cap.release()
    out.release()   # release the writer
    cv2.destroyAllWindows()

    # Final qualified counts
    final_counts = {region: 0 for region in regions.keys()}

    #print("\nFinal Region Crowd Results (Dwell-Time Filtered):\n")
    for region, people in region_dwell.items():
        qualified = [pid for pid, frames in people.items() if frames >= MIN_FRAMES_IN_REGION]
        final_counts[region] = len(qualified)

    return final_counts