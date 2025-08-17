# Road Quality Analyzer - Backend Integration Contracts

## API Contracts

### 1. Road Analysis Endpoint
**POST /api/analyze-road**
```json
Request:
{
  "session_id": "string",
  "images": [
    {
      "filename": "string",
      "data": "base64_encoded_image"
    }
  ]
}

Response:
{
  "session_id": "string",
  "overall_assessment": {
    "majority_category": "Fair",
    "confidence": 78,
    "total_images": 11,
    "category_distribution": {
      "Very Good": 2,
      "Good": 1,
      "Fair": 4,
      "Poor": 3,
      "Very Poor": 1
    },
    "recommendations": ["string"]
  },
  "images": [
    {
      "id": "integer",
      "filename": "string", 
      "defects": {
        "cracks": 2,
        "potholes": 1,
        "raveling": 2,
        "rutting": 0,
        "bleeding": 1
      },
      "total_score": 6,
      "category": "Fair",
      "analysis": "string"
    }
  ]
}
```

## Mock Data Replacement

### Current Mock Data (frontend/src/mock.js)
- `mockRoadAnalysis.session_1` - Will be replaced with real API response
- `roadCategories` - Static categories, keep as reference
- `defectTypes` - Static defect types, keep as reference

### Frontend Integration Changes
1. Replace mock analysis in `RoadAnalyzer.jsx`
2. Add real image upload to backend
3. Handle loading states during analysis
4. Add error handling for failed analysis

## Backend Implementation Plan

### 1. Computer Vision Pipeline
**Image Processing Steps:**
- Load image using OpenCV
- Preprocessing: resize, denoise, enhance contrast
- Edge detection for cracks using Canny edge detector
- Contour analysis for pothole detection
- Texture analysis using LBP (Local Binary Patterns)
- Surface uniformity assessment

**Scoring Algorithm:**
- **Cracks (0-3)**: Edge density and crack length analysis
- **Potholes (0-3)**: Circular/elliptical contour detection
- **Raveling (0-3)**: Texture roughness measurement
- **Rutting (0-3)**: Longitudinal deformation detection
- **Bleeding (0-3)**: Dark area percentage analysis

### 2. Model Components
```python
class RoadAnalyzer:
    - detect_cracks(image) -> score (0-3)
    - detect_potholes(image) -> score (0-3)
    - analyze_raveling(image) -> score (0-3)
    - detect_rutting(image) -> score (0-3)
    - detect_bleeding(image) -> score (0-3)
    - calculate_total_score(defects) -> total (0-15)
    - classify_road_quality(score) -> category
```

### 3. Database Schema
```python
class RoadAnalysisSession:
    - session_id: str
    - created_at: datetime
    - total_images: int
    - overall_category: str
    - confidence: float
    
class ImageAnalysis:
    - session_id: str  
    - image_id: int
    - filename: str
    - file_path: str
    - cracks_score: int
    - potholes_score: int
    - raveling_score: int
    - rutting_score: int
    - bleeding_score: int
    - total_score: int
    - category: str
    - analysis_text: str
```

## Required Python Packages
```
opencv-python==4.8.1.78
opencv-python-headless==4.8.1.78
numpy>=1.24.0
Pillow>=10.0.0
scikit-image>=0.21.0
```

## Frontend Integration Changes

### Image Upload Modification
```javascript
// Convert images to base64 for API
const convertToBase64 = (file) => {
  return new Promise((resolve) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.readAsDataURL(file);
  });
};

// API call replacement
const analyzeRoad = async () => {
  setIsAnalyzing(true);
  
  const imageData = await Promise.all(
    selectedImages.map(async (img) => ({
      filename: img.name,
      data: await convertToBase64(img.file)
    }))
  );
  
  const response = await axios.post(`${API}/analyze-road`, {
    session_id: `session_${Date.now()}`,
    images: imageData
  });
  
  setAnalysisResult(response.data);
  setIsAnalyzing(false);
};
```

## Error Handling
- Invalid image format
- Processing timeout (>30 seconds)
- Insufficient image quality
- Server overload protection
- File size validation (max 10MB per image)

## Performance Optimizations
- Image resizing before processing (max 1024x1024)
- Parallel processing of multiple images
- Caching of processed results
- Background task queue for heavy processing