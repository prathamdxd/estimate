// Mock data for road quality analysis
export const mockRoadAnalysis = {
  "session_1": {
    images: [
      {
        id: 1,
        filename: "road_sample_1.jpg",
        defects: {
          cracks: 1,
          potholes: 0,
          raveling: 1,
          rutting: 0,
          bleeding: 0
        },
        total_score: 2,
        category: "Very Good",
        analysis: "Minimal surface cracking detected. Overall smooth surface with good uniformity."
      },
      {
        id: 2,
        filename: "road_sample_2.jpg",
        defects: {
          cracks: 2,
          potholes: 1,
          raveling: 2,
          rutting: 1,
          bleeding: 0
        },
        total_score: 6,
        category: "Fair",
        analysis: "Moderate cracking and some raveling visible. Small potholes detected."
      },
      {
        id: 3,
        filename: "road_sample_3.jpg",
        defects: {
          cracks: 3,
          potholes: 2,
          raveling: 3,
          rutting: 2,
          bleeding: 1
        },
        total_score: 11,
        category: "Poor",
        analysis: "Significant deterioration with multiple cracks and potholes. Surface shows rutting."
      }
    ],
    overall_assessment: {
      majority_category: "Fair",
      confidence: 78,
      total_images: 3,
      category_distribution: {
        "Very Good": 1,
        "Good": 0,
        "Fair": 1,
        "Poor": 1,
        "Very Poor": 0
      },
      recommendations: [
        "Regular maintenance required for crack sealing",
        "Monitor pothole development",
        "Consider surface treatment in deteriorated areas"
      ]
    }
  }
};

export const roadCategories = {
  "Very Good": {
    range: "0-2",
    description: "No cracks, smooth, uniform texture",
    color: "#22c55e",
    icon: "CheckCircle"
  },
  "Good": {
    range: "3-5", 
    description: "Few small cracks/patches, mild raveling",
    color: "#84cc16",
    icon: "CheckCircle"
  },
  "Fair": {
    range: "6-8",
    description: "Visible cracking, some potholes/patches, moderate raveling",
    color: "#f59e0b",
    icon: "AlertCircle"
  },
  "Poor": {
    range: "9-12",
    description: "Widespread cracks, multiple potholes, rutting",
    color: "#f97316",
    icon: "AlertTriangle"
  },
  "Very Poor": {
    range: "13-15",
    description: "Severe alligator cracks, disintegration, many potholes",
    color: "#ef4444",
    icon: "XCircle"
  }
};

export const defectTypes = {
  cracks: {
    name: "Cracks",
    description: "Linear surface breaks and fissures",
    maxScore: 3
  },
  potholes: {
    name: "Potholes", 
    description: "Bowl-shaped holes in road surface",
    maxScore: 3
  },
  raveling: {
    name: "Raveling",
    description: "Loss of surface material and aggregate",
    maxScore: 3
  },
  rutting: {
    name: "Rutting",
    description: "Permanent deformation in wheel paths",
    maxScore: 3
  },
  bleeding: {
    name: "Bleeding",
    description: "Asphalt binder on surface",
    maxScore: 3
  }
};