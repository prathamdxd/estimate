from fastapi import FastAPI, APIRouter, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from typing import List
import uuid
from datetime import datetime

# Import our custom modules
from road_analyzer import RoadQualityAnalyzer
from models import (
    RoadAnalysisRequest, 
    RoadAnalysisResponse, 
    RoadAnalysisSession,
    ImageAnalysisDocument
)

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="Road Quality Analyzer API", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Initialize road analyzer
road_analyzer = RoadQualityAnalyzer()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@api_router.get("/")
async def root():
    return {"message": "Road Quality Analyzer API is running!"}

@api_router.post("/analyze-road", response_model=RoadAnalysisResponse)
async def analyze_road_quality(request: RoadAnalysisRequest, background_tasks: BackgroundTasks):
    """Analyze road quality from uploaded images using computer vision"""
    try:
        logger.info(f"Starting road analysis for session {request.session_id} with {len(request.images)} images")
        
        # Validate input
        if len(request.images) < 1:
            raise HTTPException(status_code=400, detail="At least 1 image is required for analysis")
        
        if len(request.images) > 11:
            raise HTTPException(status_code=400, detail="Maximum 11 images allowed for analysis")
        
        # Perform computer vision analysis
        analysis_result = road_analyzer.analyze_multiple_images([
            {"filename": img.filename, "data": img.data} 
            for img in request.images
        ])
        
        # Create response
        response = RoadAnalysisResponse(
            session_id=request.session_id,
            images=analysis_result['images'],
            overall_assessment=analysis_result['overall_assessment']
        )
        
        # Store results in database (background task)
        background_tasks.add_task(store_analysis_results, response)
        
        logger.info(f"Analysis completed for session {request.session_id}. Result: {response.overall_assessment.majority_category}")
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in road analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

async def store_analysis_results(analysis: RoadAnalysisResponse):
    """Store analysis results in MongoDB"""
    try:
        # Store session summary
        session_doc = RoadAnalysisSession(
            session_id=analysis.session_id,
            total_images=analysis.overall_assessment.total_images,
            majority_category=analysis.overall_assessment.majority_category,
            confidence=analysis.overall_assessment.confidence,
            category_distribution=analysis.overall_assessment.category_distribution
        )
        
        await db.road_analysis_sessions.insert_one(session_doc.dict())
        
        # Store individual image results
        for image_result in analysis.images:
            image_doc = ImageAnalysisDocument(
                session_id=analysis.session_id,
                image_id=image_result.id,
                filename=image_result.filename,
                defects=image_result.defects,
                total_score=image_result.total_score,
                category=image_result.category,
                analysis_text=image_result.analysis
            )
            
            await db.image_analyses.insert_one(image_doc.dict())
            
        logger.info(f"Stored analysis results for session {analysis.session_id}")
        
    except Exception as e:
        logger.error(f"Error storing analysis results: {e}")

@api_router.get("/analysis-history")
async def get_analysis_history(limit: int = 20):
    """Get recent analysis history"""
    try:
        sessions = await db.road_analysis_sessions.find().sort("created_at", -1).limit(limit).to_list(limit)
        return {"sessions": sessions}
    except Exception as e:
        logger.error(f"Error fetching analysis history: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch analysis history")

@api_router.get("/analysis/{session_id}")
async def get_analysis_details(session_id: str):
    """Get detailed analysis results for a specific session"""
    try:
        # Get session summary
        session = await db.road_analysis_sessions.find_one({"session_id": session_id})
        if not session:
            raise HTTPException(status_code=404, detail="Analysis session not found")
        
        # Get image analyses
        images = await db.image_analyses.find({"session_id": session_id}).sort("image_id", 1).to_list(100)
        
        return {
            "session": session,
            "images": images
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching analysis details: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch analysis details")

@api_router.get("/health")
async def health_check():
    """API health check endpoint"""
    try:
        # Test database connection
        await db.command("ping")
        
        return {
            "status": "healthy",
            "database": "connected",
            "analyzer": "ready",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)