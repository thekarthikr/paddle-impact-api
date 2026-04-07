"""
Paddle Impact Pro - FastAPI Backend
Minimal API for mobile app integration
"""

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict
import base64
import io
from PIL import Image
import numpy as np

# Import existing image processing and ML modules
from core.image_processing import preprocess_image, find_impacts, calculate_zones, generate_heatmap
from core.recommendation_engine_ml import build_recommendations

app = FastAPI(
    title="Paddle Impact Pro API",
    description="AI-powered paddle impact analysis for mobile app",
    version="1.0.0"
)

# CORS - Allow mobile app to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your mobile app domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Response models
class AnalysisResponse(BaseModel):
    success: bool
    data: Optional[Dict] = None
    error: Optional[str] = None

@app.get("/")
async def root():
    """Root endpoint - API info"""
    return {
        "name": "Paddle Impact Pro API",
        "version": "1.0.0",
        "status": "online",
        "endpoints": {
            "health": "/health",
            "analyze": "/analyze (POST)"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "message": "API is running"}

@app.post("/analyze", response_model=AnalysisResponse)
async def analyze_paddle(
    image: UploadFile = File(...),
    sweet_spot_x: Optional[float] = Form(None),
    sweet_spot_y: Optional[float] = Form(None),
    bat_weight: Optional[float] = Form(8.0),
    bat_type: Optional[str] = Form("Standard"),
    min_impact_area: Optional[int] = Form(50)
):
    """
    Analyze paddle image for impact marks
    
    Parameters:
    - image: Paddle image file (JPEG/PNG)
    - sweet_spot_x: X coordinate of sweet spot center (0-1, optional)
    - sweet_spot_y: Y coordinate of sweet spot center (0-1, optional)
    - bat_weight: Paddle weight in oz (default: 8.0)
    - bat_type: Paddle type (default: "Standard")
    - min_impact_area: Minimum area for impact detection (default: 50)
    
    Returns:
    - Analysis results with impact stats and recommendations
    """
    
    try:
        # Read uploaded image
        image_bytes = await image.read()
        
        # Step 1: Preprocess image (background removal, paddle extraction)
        cropped_color, cropped_gray, mask_paddle, original_img = preprocess_image(image_bytes)
        
        if cropped_color is None:
            raise HTTPException(status_code=400, detail="Could not process image - paddle not detected")
        
        # Step 2: Find impacts
        impacts = find_impacts(
            cropped_gray, 
            mask_paddle, 
            min_area=min_impact_area
        )
        
        if not impacts:
            return AnalysisResponse(
                success=True,
                data={
                    "impact_count": 0,
                    "message": "No impact marks detected. Try adjusting sensitivity or use a paddle with visible marks.",
                    "stats": {
                        "sweet_spot_percentage": 0,
                        "surround_percentage": 0,
                        "edge_percentage": 0,
                        "accuracy": 0,
                        "consistency": 0
                    },
                    "recommendations": []
                }
            )
        
        # Step 3: Calculate zones
        # If sweet spot coordinates provided, use them; otherwise use center
        h, w = cropped_gray.shape
        if sweet_spot_x is not None and sweet_spot_y is not None:
            sweet_spot_center = (int(sweet_spot_x * w), int(sweet_spot_y * h))
        else:
            sweet_spot_center = (w // 2, h // 2)
        
        # calculate_zones expects: hits, img_width, img_height, sweet_spot_center
        stats_dict, distances, zone_colors = calculate_zones(impacts, w, h, sweet_spot_center)
        
        # Step 4: Calculate statistics from zones
        total_impacts = len(impacts)
        sweet_count = stats_dict['sweet_count']
        surround_count = stats_dict['surround_count']
        edge_count = stats_dict['edge_count']
        
        sweet_pct = stats_dict['sweet_pct']
        surround_pct = stats_dict['surround_pct']
        edge_pct = stats_dict['edge_pct']
        
        # Calculate accuracy (based on sweet spot percentage)
        accuracy = sweet_pct / 100.0
        
        # Calculate consistency (based on dispersion)
        if len(impacts) > 1:
            impact_points = np.array(impacts)
            center = impact_points.mean(axis=0)
            distances = np.linalg.norm(impact_points - center, axis=1)
            avg_distance = distances.mean()
            max_distance = np.linalg.norm([w, h])
            consistency = 1.0 - (avg_distance / max_distance)
            consistency = max(0.0, min(1.0, consistency))
        else:
            consistency = 1.0
        
        stats = {
            "sweet_pct": sweet_pct,
            "surround_pct": surround_pct,
            "edge_pct": edge_pct,
            "accuracy": accuracy,
            "consistency": consistency
        }
        
        # Step 5: Generate recommendations
        recommendations = build_recommendations(stats, bat_weight)
        
        # Format recommendations
        formatted_recommendations = []
        for rec in recommendations:
            formatted_recommendations.append({
                "title": rec.get("title", ""),
                "action": rec.get("action", ""),
                "priority": rec.get("priority", "MEDIUM")
            })
        
        # Step 6: Prepare impact points for mobile app
        impact_points = []
        for cx, cy in impacts:  # Original tuple format
            impact_points.append({
                "x": float(cx) / w,  # Normalized 0-1
                "y": float(cy) / h,
                "area": 100
            })
        
        # Success response
        return AnalysisResponse(
            success=True,
            data={
                "impact_count": total_impacts,
                "stats": {
                    "sweet_spot_percentage": round(sweet_pct, 2),
                    "surround_percentage": round(surround_pct, 2),
                    "edge_percentage": round(edge_pct, 2),
                    "accuracy": round(accuracy * 100, 2),
                    "consistency": round(consistency * 100, 2)
                },
                "zones": {
                    "sweet": sweet_count,
                    "surround": surround_count,
                    "edge": edge_count
                },
                "recommendations": formatted_recommendations,
                "impact_points": impact_points,
                "paddle_info": {
                    "weight": bat_weight,
                    "type": bat_type,
                    "width": w,
                    "height": h
                }
            }
        )
        
    except Exception as e:
        # Error handling with detailed traceback
        import traceback
        error_details = traceback.format_exc()
        print(f"ERROR in /analyze: {error_details}")  # Log to console
        return AnalysisResponse(
            success=False,
            error=f"Analysis failed: {str(e)}"
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
