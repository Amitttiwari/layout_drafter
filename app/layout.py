import math
from typing import List, Tuple
from .models import RoomSpec, FloorPlan, LayoutRoom, Door, Window

MM_PER_FT = 304.8
SQMM_PER_SQFT = MM_PER_FT ** 2

def do_rects_overlap(r1: LayoutRoom, r2: LayoutRoom, tol=10) -> bool:
    return not (r1.x + r1.width - tol <= r2.x or
                r2.x + r2.width - tol <= r1.x or
                r1.y + r1.height - tol <= r2.y or
                r2.y + r2.height - tol <= r1.y)

def share_wall(r1: LayoutRoom, r2: LayoutRoom, tol=100) -> bool:
    # Check if they share a horizontal wall
    h_overlap = max(0, min(r1.x + r1.width, r2.x + r2.width) - max(r1.x, r2.x))
    v_shared = abs((r1.y + r1.height) - r2.y) <= tol or abs((r2.y + r2.height) - r1.y) <= tol
    
    # Check if they share a vertical wall
    v_overlap = max(0, min(r1.y + r1.height, r2.y + r2.height) - max(r1.y, r2.y))
    h_shared = abs((r1.x + r1.width) - r2.x) <= tol or abs((r2.x + r2.width) - r1.x) <= tol
    
    return (h_overlap > 0 and v_shared) or (v_overlap > 0 and h_shared)

def generate_layout(rooms: List[RoomSpec], total_area_sqft: float, plot_width_ft: float = None, plot_depth_ft: float = None) -> FloorPlan:
    target_area_mm = total_area_sqft * SQMM_PER_SQFT

    if plot_width_ft is None:
        # Aspect ratio ~1:1.2
        plot_width_ft = math.sqrt(total_area_sqft / 1.2)
        
    plot_width_mm = plot_width_ft * MM_PER_FT
    # Mathematically force plot_depth so plot area perfectly matches target area
    plot_depth_mm = target_area_mm / plot_width_mm

    corridor_area_mm = plot_width_mm * 900.0
    rooms_area_mm = target_area_mm - corridor_area_mm

    # Semantic Grouping
    public_types = {"living_room", "kitchen", "dining", "balcony"}
    south_r = []; north_r = []
    
    total_min_area = 0
    room_idx = 1
    for spec in rooms:
        for _ in range(spec.count):
            obj = {
                "id": f"{spec.type}_{room_idx}",
                "type": spec.type,
                "area_mm": spec.min_area_sqft * SQMM_PER_SQFT,
                "pref": spec.adjacency_preferences
            }
            if spec.type in public_types: south_r.append(obj)
            else: north_r.append(obj)
            total_min_area += obj["area_mm"]
            room_idx += 1

    # Exact scaling to fix area divergence
    scale = rooms_area_mm / total_min_area if total_min_area > 0 else 1.0
    s_area = 0
    for r in south_r:
        r["area_mm"] *= scale
        s_area += r["area_mm"]
    for r in north_r:
        r["area_mm"] *= scale

    # T-Corridor Geometry
    south_h = s_area / plot_width_mm if plot_width_mm > 0 else 0
    corridor_y = south_h
    corridor_h = 900.0
    north_y = corridor_y + corridor_h
    north_h = plot_depth_mm - north_y
    spine_w = 900.0
    spine_x = (plot_width_mm - spine_w) / 2

    # Pair North rooms into Suites
    unplaced_n = north_r.copy()
    suites = []
    
    # 1. Pair Bathrooms onto Bedrooms
    beds = [r for r in unplaced_n if r["type"] == "bedroom"]
    baths = [r for r in unplaced_n if r["type"] == "bathroom"]
    other = [r for r in unplaced_n if r["type"] not in ["bedroom", "bathroom"]]
    
    for bed in beds:
        suite = [bed]
        if baths:
            bath = baths.pop(0)
            suite.append(bath)
        suites.append(suite)
        
    for bath in baths:
        suites.append([bath])
    for o in other:
        suites.append([o])
        
    # Distribute suites between West and East
    west_suites = []
    east_suites = []
    for i, s in enumerate(suites):
        if i % 2 == 0: west_suites.append(s)
        else: east_suites.append(s)

    layout_rooms = []

    # Partition South Zone (Public) via KD-Tree
    def partition_zone(x, y, w, h, rms, zone_name):
        if not rms: return
        if len(rms) == 1:
            layout_rooms.append(LayoutRoom(id=rms[0]["id"], type=rms[0]["type"], x=x, y=y, width=w, height=h, zone=zone_name))
            return
        total_a = sum(r["area_mm"] for r in rms)
        half_a = total_a / 2
        curr = sum_a = 0
        split_idx = 1
        for i, r in enumerate(rms):
            curr += r["area_mm"]
            if curr >= half_a and i > 0:
                split_idx = i; break
        g1 = rms[:split_idx]; g2 = rms[split_idx:]
        ratio = sum(r["area_mm"] for r in g1) / total_a if total_a > 0 else 0.5
        if w > h:
            w1 = w * ratio
            partition_zone(x, y, w1, h, g1, zone_name)
            partition_zone(x + w1, y, w - w1, h, g2, zone_name)
        else:
            h1 = h * ratio
            partition_zone(x, y, w, h1, g1, zone_name)
            partition_zone(x, y + h1, w, h - h1, g2, zone_name)

    # 1. Public Zone
    partition_zone(0.0, 0.0, plot_width_mm, south_h, south_r, "public")
    
    # 2. Main Corridors (Horizontal + Vertical Spine)
    layout_rooms.append(LayoutRoom(id="horizontal_corridor", type="corridor", x=0.0, y=corridor_y, width=plot_width_mm, height=corridor_h, zone="circulation"))
    layout_rooms.append(LayoutRoom(id="spine_corridor", type="corridor", x=spine_x, y=north_y, width=spine_w, height=north_h, zone="circulation"))

    # 3. Private Suites (Matrix rows)
    def place_suites(x, y, w, h, s_list, is_west):
        if not s_list: return
        total_a = sum(sum(r["area_mm"] for r in suite) for suite in s_list)
        curr_y = y
        for suite in s_list:
            suite_a = sum(r["area_mm"] for r in suite)
            suite_h = h * (suite_a / total_a) if total_a > 0 else 0
            if len(suite) == 1:
                layout_rooms.append(LayoutRoom(id=suite[0]["id"], type=suite[0]["type"], x=x, y=curr_y, width=w, height=suite_h, zone="private"))
            else:
                s_baths = [r for r in suite if r["type"] == "bathroom"]
                s_beds = [r for r in suite if r["type"] == "bedroom"]
                bath = s_baths[0] if s_baths else suite[1]
                bed = s_beds[0] if s_beds else suite[0]
                bath_w = w * (bath["area_mm"] / suite_a)
                bed_w = w - bath_w
                
                # Exterior window is X=0 (if West) or X=plot_width (if East)
                # Interior Spine is X=spine_x (Right of West) or X=spine_x+spine_w (Left of East)
                if is_west:
                    layout_rooms.append(LayoutRoom(id=bath["id"], type=bath["type"], x=x, y=curr_y, width=bath_w, height=suite_h, zone="private"))
                    layout_rooms.append(LayoutRoom(id=bed["id"], type=bed["type"], x=x+bath_w, y=curr_y, width=bed_w, height=suite_h, zone="private"))
                else:
                    layout_rooms.append(LayoutRoom(id=bed["id"], type=bed["type"], x=x, y=curr_y, width=bed_w, height=suite_h, zone="private"))
                    layout_rooms.append(LayoutRoom(id=bath["id"], type=bath["type"], x=x+bed_w, y=curr_y, width=bath_w, height=suite_h, zone="private"))
            curr_y += suite_h

    place_suites(0.0, north_y, spine_x, north_h, west_suites, is_west=True)
    place_suites(spine_x + spine_w, north_y, plot_width_mm - spine_x - spine_w, north_h, east_suites, is_west=False)

    # Adjacency check
    warnings = []
    for lr in layout_rooms:
        if lr.type == "corridor": continue
        spec = next((s for s in rooms if s.type == lr.type), None)
        if not spec: continue
        for pref in spec.adjacency_preferences:
            targets = [tgt for tgt in layout_rooms if tgt.type == pref]
            if targets and not any(share_wall(lr, tgt, tol=50) for tgt in targets):
                warnings.append(f"{lr.id} is not adjacent to any {pref} as requested.")

    # Intelligent Fenestration
    corridors = [r for r in layout_rooms if r.type == "corridor"]
    max_y = plot_depth_mm

    for lr in layout_rooms:
        if lr.type == "corridor": continue
        
        # Windows
        if lr.type in {"bedroom", "living_room"}:
            w_w = min(1200.0, lr.width * 0.8)
            wy_w = min(1200.0, lr.height * 0.8)
            if abs(lr.y) < 10:
                wx = lr.x + (lr.width - w_w) / 2
                lr.windows.append(Window(x1=wx, y1=lr.y, x2=wx+w_w, y2=lr.y))
            elif abs(lr.y + lr.height - max_y) < 10:
                wx = lr.x + (lr.width - w_w) / 2
                lr.windows.append(Window(x1=wx, y1=lr.y+lr.height, x2=wx+w_w, y2=lr.y+lr.height))
            elif abs(lr.x) < 10:
                wy = lr.y + (lr.height - wy_w) / 2
                lr.windows.append(Window(x1=lr.x, y1=wy, x2=lr.x, y2=wy+wy_w))
            elif abs(lr.x + lr.width - plot_width_mm) < 10:
                wy = lr.y + (lr.height - wy_w) / 2
                lr.windows.append(Window(x1=lr.x+lr.width, y1=wy, x2=lr.x+lr.width, y2=wy+wy_w))
                
        # Doors
        dw = min(800.0, lr.width * 0.5, lr.height * 0.5)
        placed_door = False
        
        for corr in corridors:
            if placed_door: break
            # Touch Bottom
            if abs(lr.y - (corr.y + corr.height)) < 10 and lr.x < corr.x + corr.width and lr.x + lr.width > corr.x:
                dx = max(lr.x, corr.x) + 100
                lr.doors.append(Door(x1=dx, y1=lr.y, x2=dx+dw, y2=lr.y))
                placed_door = True
            # Touch Top
            elif abs(lr.y + lr.height - corr.y) < 10 and lr.x < corr.x + corr.width and lr.x + lr.width > corr.x:
                dx = max(lr.x, corr.x) + 100
                lr.doors.append(Door(x1=dx, y1=lr.y+lr.height, x2=dx+dw, y2=lr.y+lr.height))
                placed_door = True
            # Touch Left
            elif abs(lr.x - (corr.x + corr.width)) < 10 and lr.y < corr.y + corr.height and lr.y + lr.height > corr.y:
                dy = max(lr.y, corr.y) + 100
                lr.doors.append(Door(x1=lr.x, y1=dy, x2=lr.x, y2=dy+dw))
                placed_door = True
            # Touch Right
            elif abs(lr.x + lr.width - corr.x) < 10 and lr.y < corr.y + corr.height and lr.y + lr.height > corr.y:
                dy = max(lr.y, corr.y) + 100
                lr.doors.append(Door(x1=lr.x+lr.width, y1=dy, x2=lr.x+lr.width, y2=dy+dw))
                placed_door = True

        if not placed_door:
            spec = next((s for s in rooms if s.type == lr.type), None)
            if spec:
                for pref in spec.adjacency_preferences:
                    targets = [tgt for tgt in layout_rooms if tgt.type == pref and tgt.id != lr.id]
                    for tgt in targets:
                        if abs(lr.x + lr.width - tgt.x) < 10:
                            dy = lr.y + 100 if lr.height > 1000 else lr.y + (lr.height - dw)/2
                            lr.doors.append(Door(x1=lr.x+lr.width, y1=dy, x2=lr.x+lr.width, y2=dy+dw))
                            placed_door = True; break
                        elif abs(lr.x - (tgt.x + tgt.width)) < 10:
                            dy = lr.y + 100 if lr.height > 1000 else lr.y + (lr.height - dw)/2
                            lr.doors.append(Door(x1=lr.x, y1=dy, x2=lr.x, y2=dy+dw))
                            placed_door = True; break
                        elif abs(lr.y + lr.height - tgt.y) < 10:
                            dx = lr.x + 100 if lr.width > 1000 else lr.x + (lr.width - dw)/2
                            lr.doors.append(Door(x1=dx, y1=lr.y+lr.height, x2=dx+dw, y2=lr.y+lr.height))
                            placed_door = True; break
                        elif abs(lr.y - (tgt.y + tgt.height)) < 10:
                            dx = lr.x + 100 if lr.width > 1000 else lr.x + (lr.width - dw)/2
                            lr.doors.append(Door(x1=dx, y1=lr.y, x2=dx+dw, y2=lr.y))
                            placed_door = True; break
                    if placed_door: break

    # Validation
    for i in range(len(layout_rooms)):
        for j in range(i + 1, len(layout_rooms)):
            if do_rects_overlap(layout_rooms[i], layout_rooms[j], tol=50) and not share_wall(layout_rooms[i], layout_rooms[j], tol=50):
                warnings.append(f"Overlap detected between {layout_rooms[i].id} and {layout_rooms[j].id}")

    total_p = sum(r.width * r.height for r in layout_rooms) / SQMM_PER_SQFT
    if abs(total_p - total_area_sqft) > total_area_sqft * 0.05:
        warnings.append(f"Total placed area ({total_p:.1f}) diverges from target ({total_area_sqft:.1f}).")

    return FloorPlan(rooms=layout_rooms, total_area=total_p, warnings=list(set(warnings)))
