from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_pipeline():
    brief = "3BHK apartment, 1500 sq ft, open kitchen connected to living, 1 study room, master bedroom with attached bathroom, maximize natural light on south side, servant's room near utility"
    req = {
        "raw_brief": brief,
        "total_area_sqft": 1500.0
    }
    
    # Needs ANTHROPIC_API_KEY to work. If its dummy, it will crash.
    # We will see if it succeeds.
    resp = client.post("/generate", json=req)
    print("STATUS:", resp.status_code)
    print("JSON:", resp.json())
    
    if resp.status_code == 200:
        download_url = resp.json()["download_url"]
        # fetch DXF
        dxf_resp = client.get(download_url)
        print("DXF STATUS:", dxf_resp.status_code)
        print("DXF SIZE:", len(dxf_resp.content))

if __name__ == "__main__":
    test_pipeline()
