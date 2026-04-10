import cv2
import os
import numpy as np
import random
from scipy.ndimage import gaussian_filter


# ===============================
# CONFIG
# ===============================

BLOB_SIGMA             = 28     # how far heat spreads (liquid pooling feel)
POINTS_PER_UNIT_LENGTH = 0.5 # heat seed density along paths
SCATTER_RADIUS         = 20     # sideways organic scatter from path line (px)
MAX_COUNT              = 20    # expected peak traffic count (for normalization)
OVERLAY_ALPHA          = 0.90   # overall opacity
GREEN_BASE_INTENSITY   = 0.40   # green base on every path even with zero traffic
LOW_THRESHOLD    = int(0.33 * MAX_COUNT)  # <=5 counts → Low (green)
MEDIUM_THRESHOLD = int(0.66 * MAX_COUNT)  # 6–10 counts → Medium (yellow)
HIGH_THRESHOLD   = MAX_COUNT              # 11–15 counts → High (red)

# ===============================
# COLORMAP  green -> yellow -> red
# ===============================

def build_colormap():
    """
    Sea-green (teal) → yellow → red
    The teal base is visually distinct from yellow so the two zones
    never look like the same color even at low opacity.

    BGR breakdown:
      low  (0.00–0.35): teal/sea-green  — B:120→180, G:180→220, R:0
      mid  (0.35–0.65): teal → yellow   — B drops, R rises
      high (0.65–1.00): yellow → red    — G drops
    """
    cmap = np.zeros((256, 3), dtype=np.uint8)
    for i in range(256):
        t = i / 255.0
        if t < 0.35:
            s = t / 0.35
            r = 0
            g = 180 + int(s * 40)    # 180 → 220
            b = 160 + int(s * 60)    # 120 → 180  (gives the teal/sea-green)
        elif t < 0.65:
            s = (t - 0.35) / 0.30
            r = int(s * 255)         # 0   → 255
            g = 220                  # stays bright green throughout transition
            b = int((1 - s) * 180)   # 180 → 0    (blue fades out)
        else:
            s = (t - 0.65) / 0.35
            r = 255
            g = int((1 - s) * 220)   # 220 → 0
            b = 0
        cmap[i] = (b, g, r)
    return cmap
# def build_colormap():
#     cmap = np.zeros((256, 3), dtype=np.uint8)
#     for i in range(256):
#         t = i / 255.0
#         if t < 0.35:
#             s = t / 0.35
#             r = int(s * 80);  g = 200 + int(s * 55);  b = 0
#         elif t < 0.65:
#             s = (t - 0.35) / 0.30
#             r = 80 + int(s * 175);  g = 255;  b = 0
#         else:
#             s = (t - 0.65) / 0.35
#             r = 255;  g = int((1 - s) * 220);  b = 0
#         cmap[i] = (b, g, r)
#     return cmap

COLORMAP = build_colormap()


# ===============================
# BUILD EXCLUSION MASK FROM REGIONS
# ===============================

def build_exclusion_mask(h, w, FLOOR_PLAN_REGIONS):
    """
    Returns a float32 mask (h x w):
      0.0 = inside a region polygon (shelf/obstacle) — heat is BLOCKED here
      1.0 = walkable floor — heat is ALLOWED here
    """
    mask = np.ones((h, w), dtype=np.float32)   # start fully walkable

    for region in FLOOR_PLAN_REGIONS:
        pts = np.array(region["coords"], dtype=np.int32).reshape((-1, 1, 2))
        cv2.fillPoly(mask.view(np.float32).__array_interface__  # workaround
                     and mask, [pts], 0.0)

    return mask


def build_exclusion_mask(h, w, FLOOR_PLAN_REGIONS):
    """
    Returns uint8 mask: 255=walkable, 0=blocked (region/shelf).
    We use uint8 then convert so fillPoly works cleanly.
    """
    mask = np.full((h, w), 255, dtype=np.uint8)
    for region in FLOOR_PLAN_REGIONS:
        pts = np.array(region["coords"], dtype=np.int32).reshape((-1, 1, 2))
        cv2.fillPoly(mask, [pts], 0)
    return (mask / 255.0).astype(np.float32)   # 1.0=walkable, 0.0=blocked


# ===============================
# SCATTER HEAT ALONG PATH
# ===============================

def scatter_heat_points(heat_map, p1, p2, intensity):
    if intensity <= 0:
        return

    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    length = max(1, np.hypot(dx, dy))
    n_points = max(4, int(length * POINTS_PER_UNIT_LENGTH))

    h, w = heat_map.shape
    perp_x = -dy / length
    perp_y =  dx / length

    for _ in range(n_points):
        t  = random.random()
        cx = p1[0] + t * dx + perp_x * random.gauss(0, SCATTER_RADIUS * 0.5) \
                             + random.gauss(0, SCATTER_RADIUS * 0.2)
        cy = p1[1] + t * dy + perp_y * random.gauss(0, SCATTER_RADIUS * 0.5) \
                             + random.gauss(0, SCATTER_RADIUS * 0.2)

        xi, yi = int(cx), int(cy)
        if 0 <= xi < w and 0 <= yi < h:
            heat_map[yi, xi] += intensity * random.uniform(0.8, 1.2)


# ===============================
# MAIN FUNCTION
# ===============================

def generate_liquid_heatmap(frame, region_counts, PATHS, FLOOR_PLAN_REGIONS):
    """
    Organic blob heatmap that:
      - Draws heat along PATHS (walkable aisles/corridors)
      - MASKS OUT any heat that falls inside FLOOR_PLAN_REGIONS (shelves/obstacles)
      - Green on every path regardless of traffic count
      - Yellow/red where traffic count is high

    Args:
        frame:              BGR floor plan image
        region_counts:      dict {region_name: int}
        PATHS:              list of {"pts": [(x1,y1),(x2,y2)], "region": str|None}
        FLOOR_PLAN_REGIONS: list of {"name": str, "coords": [[x,y],...]}
                            These are OBSTACLES — heat is suppressed inside them.
    """
    # Fixed seed so identical counts always produce identical heatmaps
    random.seed(42)
    np.random.seed(42)

    h, w = frame.shape[:2]

    # -------------------------------------------------
    # 1. BUILD WALKABLE MASK  (1=floor, 0=shelf/region)
    # -------------------------------------------------
    walkable = build_exclusion_mask(h, w, FLOOR_PLAN_REGIONS)

    # -------------------------------------------------
    # 2. SCATTER HEAT ALONG PATHS
    # -------------------------------------------------
    base_map    = np.zeros((h, w), dtype=np.float32)
    traffic_map = np.zeros((h, w), dtype=np.float32)

    for path in PATHS:
        p1, p2 = path["pts"]
        region = path["region"]
        count  = region_counts.get(region, 0) if region else 0

        # Always lay green base on every path
        scatter_heat_points(base_map, p1, p2, GREEN_BASE_INTENSITY)

        if count > 0:
        # Determine traffic intensity based on thresholds
            if count <= LOW_THRESHOLD:
                intensity = 0.2  # low greenish overlay
            elif count <= MEDIUM_THRESHOLD:
                intensity = 0.5  # medium yellow overlay
            else:
                intensity = 0.8  # high red overlay

            scatter_heat_points(traffic_map, p1, p2, intensity)

    # -------------------------------------------------
    # 3. GAUSSIAN SPREAD (liquid pooling)
    # -------------------------------------------------
    def spread(m):
        s1 = gaussian_filter(m, sigma=BLOB_SIGMA)
        s2 = gaussian_filter(m, sigma=BLOB_SIGMA * 0.4)
        return s1 * 0.75 + s2 * 0.35

    base_spread    = spread(base_map)
    traffic_spread = spread(traffic_map)

    # -------------------------------------------------
    # 4. APPLY WALKABLE MASK — punch out shelves/regions
    #    Smooth the mask edge slightly so the cutout looks
    #    natural rather than having a hard pixel border
    # -------------------------------------------------
    # Slightly erode the walkable mask at boundaries for a soft interior edge
    soft_walkable = gaussian_filter(walkable, sigma=3.0)
    soft_walkable = np.clip(soft_walkable, 0, 1)

    base_spread    *= soft_walkable
    traffic_spread *= soft_walkable

    # -------------------------------------------------
    # 5. COMBINE: base anchors green zone, traffic lifts to yellow/red
    # -------------------------------------------------
    base_peak = base_spread.max()
    if base_peak < 1e-6:
        return frame.copy()

    base_norm = (base_spread / base_peak) * 0.40       # 0.0–0.40 = green zone

    traffic_peak = traffic_spread.max()
    traffic_norm = (traffic_spread / traffic_peak) * 0.60 \
                   if traffic_peak > 1e-6 else np.zeros_like(base_norm)

    combined = np.clip(base_norm + traffic_norm, 0, 1.0)
    combined = np.power(combined, 0.55)

    # -------------------------------------------------
    # 6. COLORIZE
    # -------------------------------------------------
    idx     = (combined * 255).astype(np.uint8)
    colored = COLORMAP[idx]

    # -------------------------------------------------
    # 7. ALPHA: presence drives opacity, regions stay transparent
    # -------------------------------------------------
    presence = np.clip(base_spread / base_peak, 0, 1)
    presence = np.power(presence, 0.40)
    alpha    = presence * OVERLAY_ALPHA
    alpha_3  = np.dstack([alpha] * 3)

    # -------------------------------------------------
    # 8. BLEND onto floor plan
    # -------------------------------------------------
    result = frame.astype(np.float32) * (1.0 - alpha_3) \
           + colored.astype(np.float32) * alpha_3
    result = np.clip(result, 0, 255).astype(np.uint8)

    # -------------------------------------------------
    # 9. THIN BLACK BORDER — applied AFTER blend so alpha
    #    compositing cannot wash it out.
    #    Key fix: build the silhouette from alpha*walkable so
    #    region boundaries are never mistaken for blob edges.
    # -------------------------------------------------

    # alpha already has regions zeroed out (via walkable mask on base_spread).
    # Threshold to get only the actual heat blob silhouette.
    alpha_u8     = (alpha * 255).astype(np.uint8)
    _, blob_mask = cv2.threshold(alpha_u8, 25, 255, cv2.THRESH_BINARY)

    # Remove speckle and tiny isolated dots
    blob_mask = cv2.morphologyEx(
        blob_mask,
        cv2.MORPH_OPEN,
        cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    )

    # Erode interior; XOR with original = border ring only
    kernel    = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    eroded    = cv2.erode(blob_mask, kernel, iterations=1)
    edge_ring = cv2.bitwise_xor(blob_mask, eroded)

    # Soft anti-alias on the ring
    edge_f = cv2.GaussianBlur(edge_ring.astype(np.float32), (3, 3), 0) / 255.0
    edge_3 = np.dstack([edge_f] * 3)

    BORDER_STRENGTH = 0
    result = np.clip(result.astype(np.float32) * (1.0 - edge_3 * BORDER_STRENGTH), 0, 255).astype(np.uint8)

    return result


# ===============================
# LEGEND
# ===============================

def draw_legend(frame):
    h, w  = frame.shape[:2]
    lx, ly, bar_h = w - 160, h - 130, 90
    overlay = frame.copy()
    cv2.rectangle(overlay, (lx - 8, ly - 20), (lx + 120, ly + bar_h + 10),
                  (30, 30, 30), -1)
    cv2.addWeighted(overlay, 0.55, frame, 0.45, 0, frame)
    for i in range(bar_h):
        t     = 1.0 - i / bar_h
        color = tuple(int(c) for c in COLORMAP[int(t * 255)])
        cv2.line(frame, (lx, ly + i), (lx + 28, ly + i), color, 1)
    for label, offset in [("High", 10), ("Medium", bar_h // 2 + 4), ("Low", bar_h)]:
        cv2.putText(frame, label, (lx + 34, ly + offset),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.42, (240, 240, 240), 1)
    return frame


# ===============================
# DEBUG HELPERS
# ===============================

def draw_paths_debug(frame, PATHS):
    """Show path lines for alignment checking."""
    img = frame.copy()
    for path in PATHS:
        cv2.line(img, path["pts"][0], path["pts"][1], (255, 255, 255), 2)
        for pt in path["pts"]:
            cv2.circle(img, pt, 4, (0, 200, 255), -1)
        if path.get("region"):
            mid = ((path["pts"][0][0] + path["pts"][1][0]) // 2,
                   (path["pts"][0][1] + path["pts"][1][1]) // 2)
            cv2.putText(img, path["region"], mid,
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 0), 1)
    return img

def draw_regions_debug(frame, FLOOR_PLAN_REGIONS):
    """Show region exclusion polygons for alignment checking."""
    img = frame.copy()
    for region in FLOOR_PLAN_REGIONS:
        pts = np.array(region["coords"], dtype=np.int32)
        cv2.polylines(img, [pts], isClosed=True, color=(0, 0, 255), thickness=2)
        cx = int(np.mean(pts[:, 0]))
        cy = int(np.mean(pts[:, 1]))
        cv2.putText(img, region["name"], (cx - 20, cy),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 100, 255), 1)
    return img


