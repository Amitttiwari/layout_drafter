import os
from app.models import FloorPlan, LayoutRoom
from app.drafter import export_dxf

def test_export_dxf(tmp_path):
    fp = FloorPlan(
        rooms=[
            LayoutRoom(id="bed_1", type="bedroom", x=0, y=0, width=3000, height=4000, zone="private"),
            LayoutRoom(id="liv_1", type="living_room", x=3000, y=0, width=5000, height=4000, zone="public")
        ],
        total_area=32.0,
        warnings=[]
    )
    
    output_path = str(tmp_path / "test.dxf")
    res = export_dxf(fp, output_path)
    
    assert res == output_path
    assert os.path.exists(output_path)
    
    with open(output_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    assert "WALLS" in content
    assert "OPENINGS" in content
    assert "DIMENSIONS" in content
    assert "ROOM_LABELS" in content
