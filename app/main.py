import os
import uuid
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from .models import FloorPlanRequest, RoomSpec
from . import parser, layout, drafter

class ParseRequest(BaseModel):
    raw_brief: str
    total_area_sqft: float

class DraftRequest(BaseModel):
    rooms: List[RoomSpec]
    total_area_sqft: float
    plot_width_ft: Optional[float] = None
    plot_depth_ft: Optional[float] = None

app = FastAPI(title="Layout Drafter API")

# Make sure outputs directory exists
OUTPUTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "outputs")
os.makedirs(OUTPUTS_DIR, exist_ok=True)

@app.get("/health")
def health():
    return {"status": "ok", "version": "0.1.0"}

@app.post("/parse")
async def parse_brief(request: ParseRequest):
    try:
        rooms = parser.parse_brief(request.raw_brief, request.total_area_sqft)
        return {"parsed_rooms": [r.dict() for r in rooms]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/draft")
async def generate_draft(request: DraftRequest):
    try:
        # Geometric Engine -> Layout
        floor_plan = layout.generate_layout(request.rooms, request.total_area_sqft, request.plot_width_ft, request.plot_depth_ft)
        
        # DXF Exporter
        filename = f"layout_{uuid.uuid4().hex[:8]}.dxf"
        filepath = os.path.join(OUTPUTS_DIR, filename)
        drafter.export_dxf(floor_plan, filepath)
        
        return {
            "status": "success",
            "dxf_url": f"/outputs/{filename}",
            "warnings": floor_plan.warnings,
            "total_placed_area": floor_plan.total_area
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/outputs/{filename}")
def get_output(filename: str):
    file_path = os.path.join(OUTPUTS_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(file_path, media_type="application/dxf", filename=filename)

@app.get("/")
def index():
    html_content = """
<!DOCTYPE html>
<html>
<head>
    <title>Pipeline: Automated Layout Drafter</title>
    <style>
        body { font-family: system-ui, sans-serif; max-width: 800px; margin: 0 auto; padding: 2rem; background: #f9fafb; color: #111827; }
        .card { background: white; padding: 2rem; border-radius: 8px; box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1); margin-bottom: 2rem; }
        textarea, input { width: 100%; margin-bottom: 1rem; padding: 0.5rem; border: 1px solid #d1d5db; border-radius: 4px; box-sizing: border-box; }
        button { background: #3b82f6; color: white; border: none; padding: 0.75rem 1.5rem; border-radius: 4px; cursor: pointer; font-weight: bold; }
        button:hover { background: #2563eb; }
        .hidden { display: none; }
        pre { background: #f3f4f6; padding: 1rem; border-radius: 4px; overflow-x: auto; font-size: 0.85rem; }
        .step-header { border-bottom: 2px solid #e5e7eb; padding-bottom: 0.5rem; margin-bottom: 1rem; }
        .badge { display: inline-block; background: #10b981; color: white; width: 24px; height: 24px; text-align: center; border-radius: 12px; line-height: 24px; margin-right: 8px; }
    </style>
</head>
<body>
    <h1>Multi-Stage Automated Drafting Pipeline</h1>
    <p>This demonstrates the two-stage process: 1) AI Parsing of unstructured text into structural JSON, 2) Layout routing and DXF generation.</p>

    <!-- Stage 1 -->
    <div class="card" id="stage1">
        <h2 class="step-header"><span class="badge">1</span> AI Structural Analysis</h2>
        <label>Unstructured Architectural Brief:</label>
        <textarea id="brief" rows="4">I want a 3BHK house with an open kitchen, maximize my natural light. Include a study room.</textarea>
        
        <label>Total Plot Area (sqft):</label>
        <input type="number" id="area" value="1500" step="0.1">
        
        <button onclick="analyzeBrief()">Analyze & Extract Requirements</button>
        <div id="loading1" class="hidden" style="margin-top:1rem; color:#6b7280;">Processing with Claude AI...</div>
    </div>

    <!-- Stage 2 -->
    <div class="card hidden" id="stage2">
        <h2 class="step-header"><span class="badge">2</span> Intermediate Structural Format (Editable)</h2>
        <p style="color: #4b5563; font-size: 0.9rem;">The AI has successfully distilled the unstructured text into the following structural JSON constraints enforcing en-suite bindings and architectural parameters. You can edit this JSON manually to fine-tune the layout constraints before drafting!</p>
        <textarea id="jsonViewer" rows="15" style="font-family: monospace; font-size: 0.85rem; background: #282c34; color: #abb2bf; border-radius: 4px; border: none; padding: 1rem; width: 100%; box-sizing: border-box;"></textarea>
        <button onclick="generateLayout()">Pass to Spatial Engine & Draft DXF</button>
        <div id="loading2" class="hidden" style="margin-top:1rem; color:#6b7280;">Running Suite Matrix Core Routing & DXF Build...</div>
    </div>

    <!-- Final Output -->
    <div class="card hidden" id="output">
        <h2 class="step-header">✓ Final Floor Plan Result</h2>
        <pre id="warnings" style="color: #d97706; background: #fef3c7; border: 1px solid #fcd34d;"></pre>
        <a id="downloadBtn" href="#" target="_blank" style="display:inline-block; margin-top:1rem; background:#10b981; color:white; padding:0.75rem 1.5rem; text-decoration:none; border-radius:4px; font-weight:bold;">Download DXF File</a>
    </div>

    <script>
        let parsedRooms = [];
        let targetArea = 0;

        async function analyzeBrief() {
            document.getElementById('loading1').classList.remove('hidden');
            const payload = {
                raw_brief: document.getElementById('brief').value,
                total_area_sqft: parseFloat(document.getElementById('area').value)
            };
            targetArea = payload.total_area_sqft;

            try {
                const res = await fetch('/parse', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                
                if(res.ok) {
                    parsedRooms = data.parsed_rooms;
                    document.getElementById('jsonViewer').value = JSON.stringify(parsedRooms, null, 4);
                    document.getElementById('stage1').classList.add('hidden');
                    document.getElementById('stage2').classList.remove('hidden');
                } else {
                    alert("Error: " + JSON.stringify(data));
                }
            } catch (err) {
                alert("Connection Error");
            } finally {
                document.getElementById('loading1').classList.remove('hidden');
            }
        }

        async function generateLayout() {
            try {
                parsedRooms = JSON.parse(document.getElementById('jsonViewer').value);
            } catch (err) {
                alert("The edited JSON is invalid. Please correct any syntax errors before proceeding.");
                return;
            }

            document.getElementById('loading2').classList.remove('hidden');
            const payload = {
                rooms: parsedRooms,
                total_area_sqft: targetArea
            };

            try {
                const res = await fetch('/draft', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                
                if(res.ok) {
                    document.getElementById('stage2').classList.add('hidden');
                    document.getElementById('output').classList.remove('hidden');
                    document.getElementById('downloadBtn').href = data.dxf_url;
                    const warns = document.getElementById('warnings');
                    if (data.warnings && data.warnings.length > 0) {
                        warns.innerText = "\\nWarnings:\\n" + data.warnings.join("\\n");
                        warns.classList.remove('hidden');
                    } else {
                        warns.classList.add('hidden');
                    }
                } else {
                    alert("Error: " + JSON.stringify(data));
                }
            } catch (err) {
                alert("Connection Error: " + err);
            } finally {
                document.getElementById('loading2').classList.add('hidden');
            }
        }
    </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)
