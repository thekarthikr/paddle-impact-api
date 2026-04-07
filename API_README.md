# Paddle Impact Pro API

AI-powered paddle impact analysis backend for mobile app.

## Endpoints

### GET /
API information and available endpoints

### GET /health  
Health check endpoint

### POST /analyze
Analyze paddle image for impact marks

**Parameters:**
- `image` (file): Paddle image (JPEG/PNG)
- `sweet_spot_x` (float, optional): X coordinate of sweet spot center (0-1)
- `sweet_spot_y` (float, optional): Y coordinate of sweet spot center (0-1)
- `bat_weight` (float, optional): Paddle weight in oz (default: 8.0)
- `bat_type` (string, optional): Paddle type (default: "Standard")
- `min_impact_area` (int, optional): Minimum area for impact detection (default: 50)

**Response:**
```json
{
  "success": true,
  "data": {
    "impact_count": 43,
    "stats": {
      "sweet_spot_percentage": 45.2,
      "surround_percentage": 38.5,
      "edge_percentage": 16.3,
      "accuracy": 75.3,
      "consistency": 82.1
    },
    "zones": {
      "sweet": 19,
      "surround": 17,
      "edge": 7
    },
    "recommendations": [
      {
        "title": "Great Form",
        "action": "Sweet Spot Concentration Score is excellent...",
        "priority": "LOW"
      }
    ],
    "impact_points": [
      {"x": 0.45, "y": 0.52, "area": 100},
      ...
    ],
    "paddle_info": {
      "weight": 8.0,
      "type": "Standard",
      "width": 1024,
      "height": 1536
    }
  }
}
```

## Deployment

### Railway.app
1. Connect GitHub repo
2. Railway auto-detects Python
3. Uses requirements-api.txt
4. Starts with: `uvicorn api:app --host 0.0.0.0 --port $PORT`

### Local Development
```bash
pip install -r requirements-api.txt
uvicorn api:app --reload --port 8000
```

## Tech Stack
- FastAPI
- OpenCV (image processing)
- scikit-learn (ML models)
- rembg (background removal)
- NumPy, SciPy (numerical computing)
