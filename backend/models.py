from pydantic import BaseModel, Field
from typing import List, Dict, Optional
from datetime import datetime
import uuid

class ImageData(BaseModel):
    filename: str
    data: str  # base64 encoded image

class RoadAnalysisRequest(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    images: List[ImageData]

class DefectScores(BaseModel):
    cracks: int = Field(ge=0, le=3)
    potholes: int = Field(ge=0, le=3)
    raveling: int = Field(ge=0, le=3)
    rutting: int = Field(ge=0, le=3)
    bleeding: int = Field(ge=0, le=3)

class ImageAnalysisResult(BaseModel):
    id: int
    filename: str
    defects: DefectScores
    total_score: int = Field(ge=0, le=15)
    category: str
    analysis: str

class OverallAssessment(BaseModel):
    majority_category: str
    confidence: int = Field(ge=0, le=100)
    total_images: int
    category_distribution: Dict[str, int]
    recommendations: List[str]

class RoadAnalysisResponse(BaseModel):
    session_id: str
    images: List[ImageAnalysisResult]
    overall_assessment: OverallAssessment
    created_at: datetime = Field(default_factory=datetime.utcnow)

class RoadAnalysisSession(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    total_images: int
    majority_category: str
    confidence: int
    category_distribution: Dict[str, int]

class ImageAnalysisDocument(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    image_id: int
    filename: str
    defects: DefectScores
    total_score: int
    category: str
    analysis_text: str
    created_at: datetime = Field(default_factory=datetime.utcnow)