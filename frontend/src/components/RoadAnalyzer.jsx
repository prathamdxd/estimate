import React, { useState, useRef } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Progress } from './ui/progress';
import { AlertCircle, Upload, Camera, CheckCircle, AlertTriangle, XCircle, FileImage, Trash2, BarChart3 } from 'lucide-react';
import { roadCategories, defectTypes } from '../mock';
import { useToast } from '../hooks/use-toast';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const RoadAnalyzer = () => {
  const [selectedImages, setSelectedImages] = useState([]);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisProgress, setAnalysisProgress] = useState(0);
  const fileInputRef = useRef(null);
  const { toast } = useToast();

  const handleImageUpload = (event) => {
    const files = Array.from(event.target.files);
    
    if (selectedImages.length + files.length > 11) {
      toast({
        title: "Too many images",
        description: "Maximum 11 images allowed for analysis",
        variant: "destructive"
      });
      return;
    }

    const newImages = files.map(file => ({
      id: Date.now() + Math.random(),
      file,
      name: file.name,
      url: URL.createObjectURL(file),
      size: (file.size / 1024 / 1024).toFixed(2)
    }));

    setSelectedImages(prev => [...prev, ...newImages]);
  };

  const removeImage = (imageId) => {
    setSelectedImages(prev => {
      const updated = prev.filter(img => img.id !== imageId);
      // Clean up object URL
      const imgToRemove = prev.find(img => img.id === imageId);
      if (imgToRemove) {
        URL.revokeObjectURL(imgToRemove.url);
      }
      return updated;
    });
  };

  const convertToBase64 = (file) => {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = reject;
      reader.readAsDataURL(file);
    });
  };

  const analyzeRoad = async () => {
    if (selectedImages.length < 1) {
      toast({
        title: "No images selected",
        description: "Please upload at least 1 image for analysis",
        variant: "destructive"
      });
      return;
    }

    setIsAnalyzing(true);
    setAnalysisProgress(0);
    
    try {
      // Convert images to base64
      setAnalysisProgress(20);
      
      const imageData = await Promise.all(
        selectedImages.map(async (img) => ({
          filename: img.name,
          data: await convertToBase64(img.file)
        }))
      );
      
      setAnalysisProgress(40);
      
      // Send to API
      const response = await axios.post(`${API}/analyze-road`, {
        session_id: `session_${Date.now()}`,
        images: imageData
      });
      
      setAnalysisProgress(80);
      
      // Process results
      setAnalysisResult(response.data);
      setAnalysisProgress(100);
      
      toast({
        title: "Analysis Complete",
        description: `Road quality classified as: ${response.data.overall_assessment.majority_category}`,
      });
      
    } catch (error) {
      console.error('Analysis failed:', error);
      toast({
        title: "Analysis Failed",
        description: error.response?.data?.detail || "Failed to analyze road images. Please try again.",
        variant: "destructive"
      });
    } finally {
      setIsAnalyzing(false);
      setAnalysisProgress(0);
    }
  };

  const clearAll = () => {
    selectedImages.forEach(img => URL.revokeObjectURL(img.url));
    setSelectedImages([]);
    setAnalysisResult(null);
  };

  const getCategoryIcon = (category) => {
    const iconMap = {
      CheckCircle,
      AlertCircle,
      AlertTriangle,
      XCircle
    };
    const iconName = roadCategories[category]?.icon || 'AlertCircle';
    const IconComponent = iconMap[iconName];
    return <IconComponent className="w-5 h-5" />;
  };

  const getCategoryColor = (category) => {
    return roadCategories[category]?.color || '#6b7280';
  };

  return (
    <div className="max-w-6xl mx-auto p-4 space-y-6">
      {/* Header */}
      <div className="text-center space-y-2">
        <h1 className="text-3xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
          Road Quality Analyzer
        </h1>
        <p className="text-gray-600 max-w-2xl mx-auto">
          Upload 10-11 road images for AI-powered quality assessment using computer vision algorithms
        </p>
      </div>

      {/* Image Upload Section */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Camera className="w-5 h-5" />
            Image Upload
          </CardTitle>
          <CardDescription>
            Upload 10-11 clear road images for comprehensive quality analysis
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center hover:border-blue-400 transition-colors">
            <input
              type="file"
              multiple
              accept="image/*"
              onChange={handleImageUpload}
              className="hidden"
              ref={fileInputRef}
            />
            <div className="space-y-4">
              <div className="mx-auto w-12 h-12 bg-blue-50 rounded-lg flex items-center justify-center">
                <Upload className="w-6 h-6 text-blue-600" />
              </div>
              <div>
                <Button 
                  onClick={() => fileInputRef.current?.click()}
                  disabled={selectedImages.length >= 11}
                  className="mb-2"
                >
                  Choose Images
                </Button>
                <p className="text-sm text-gray-500">
                  JPG, PNG up to 10MB each • {selectedImages.length}/11 images selected
                </p>
              </div>
            </div>
          </div>

          {/* Image Preview Grid */}
          {selectedImages.length > 0 && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="font-medium text-gray-900">Selected Images</h3>
                <Button variant="outline" size="sm" onClick={clearAll}>
                  <Trash2 className="w-4 h-4 mr-2" />
                  Clear All
                </Button>
              </div>
              <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
                {selectedImages.map((image) => (
                  <div key={image.id} className="relative group">
                    <div className="aspect-square bg-gray-100 rounded-lg overflow-hidden">
                      <img
                        src={image.url}
                        alt={image.name}
                        className="w-full h-full object-cover"
                      />
                    </div>
                    <Button
                      variant="destructive"
                      size="sm"
                      className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 transition-opacity"
                      onClick={() => removeImage(image.id)}
                    >
                      <XCircle className="w-4 h-4" />
                    </Button>
                    <div className="mt-2 text-xs text-gray-600 truncate">
                      {image.name} ({image.size}MB)
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Analysis Button */}
          <div className="flex justify-center pt-4">
            <Button
              onClick={analyzeRoad}
              disabled={selectedImages.length < 1 || isAnalyzing}
              size="lg"
              className="px-8"
            >
              {isAnalyzing ? (
                <>
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin mr-2" />
                  Analyzing Road Quality...
                </>
              ) : (
                <>
                  <BarChart3 className="w-5 h-5 mr-2" />
                  Analyze Road Quality ({selectedImages.length} image{selectedImages.length !== 1 ? 's' : ''})
                </>
              )}
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Analysis Progress */}
      {isAnalyzing && (
        <Card>
          <CardContent className="pt-6">
            <div className="space-y-4">
              <div className="flex items-center gap-3">
                <FileImage className="w-5 h-5 text-blue-600" />
                <span className="font-medium">Processing road images with computer vision...</span>
              </div>
              <Progress value={analysisProgress} className="h-2" />
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm text-gray-600">
                <div>{analysisProgress > 20 ? '✓' : '⏳'} Converting images</div>
                <div>{analysisProgress > 40 ? '✓' : '⏳'} Detecting defects</div>
                <div>{analysisProgress > 80 ? '✓' : '⏳'} Generating report</div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Analysis Results */}
      {analysisResult && (
        <div className="space-y-6">
          {/* Overall Assessment */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                Overall Road Quality Assessment
                <Badge 
                  style={{ backgroundColor: getCategoryColor(analysisResult.overall_assessment.majority_category) }}
                  className="text-white ml-2"
                >
                  {analysisResult.overall_assessment.majority_category}
                </Badge>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="text-center">
                  <div className="text-3xl font-bold" style={{ color: getCategoryColor(analysisResult.overall_assessment.majority_category) }}>
                    {analysisResult.overall_assessment.majority_category}
                  </div>
                  <div className="text-sm text-gray-600 mt-1">Final Classification</div>
                </div>
                <div className="text-center">
                  <div className="text-3xl font-bold text-blue-600">
                    {analysisResult.overall_assessment.confidence}%
                  </div>
                  <div className="text-sm text-gray-600 mt-1">Confidence Level</div>
                </div>
                <div className="text-center">
                  <div className="text-3xl font-bold text-gray-900">
                    {analysisResult.overall_assessment.total_images}
                  </div>
                  <div className="text-sm text-gray-600 mt-1">Images Analyzed</div>
                </div>
              </div>

              {/* Category Distribution */}
              <div>
                <h4 className="font-medium mb-3">Category Distribution</h4>
                <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
                  {Object.entries(roadCategories).map(([category, info]) => (
                    <div key={category} className="text-center p-3 bg-gray-50 rounded-lg">
                      <div className="flex items-center justify-center mb-2" style={{ color: info.color }}>
                        {getCategoryIcon(category)}
                      </div>
                      <div className="text-sm font-medium">{category}</div>
                      <div className="text-lg font-bold" style={{ color: info.color }}>
                        {analysisResult.overall_assessment.category_distribution[category] || 0}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Recommendations */}
              <div>
                <h4 className="font-medium mb-3">Maintenance Recommendations</h4>
                <ul className="space-y-2">
                  {analysisResult.overall_assessment.recommendations.map((rec, index) => (
                    <li key={index} className="flex items-start gap-2">
                      <AlertCircle className="w-4 h-4 text-amber-500 mt-0.5 flex-shrink-0" />
                      <span className="text-sm text-gray-700">{rec}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </CardContent>
          </Card>

          {/* Detailed Image Analysis */}
          <Card>
            <CardHeader>
              <CardTitle>Detailed Image Analysis</CardTitle>
              <CardDescription>Individual assessment of each road image</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {analysisResult.images.map((image, index) => (
                  <div key={image.id} className="border rounded-lg p-4 space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <FileImage className="w-5 h-5 text-gray-600" />
                        <span className="font-medium">Image {index + 1}</span>
                        <Badge variant="outline">{image.filename}</Badge>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="text-sm text-gray-600">Score: {image.total_score}/15</span>
                        <Badge style={{ backgroundColor: getCategoryColor(image.category) }} className="text-white">
                          {image.category}
                        </Badge>
                      </div>
                    </div>

                    <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
                      {Object.entries(image.defects).map(([defect, score]) => (
                        <div key={defect} className="text-center p-2 bg-gray-50 rounded">
                          <div className="text-xs text-gray-600 mb-1">{defectTypes[defect]?.name}</div>
                          <div className="text-lg font-bold">
                            {score}/{defectTypes[defect]?.maxScore}
                          </div>
                        </div>
                      ))}
                    </div>

                    <p className="text-sm text-gray-700 bg-gray-50 p-3 rounded italic">
                      {image.analysis}
                    </p>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Scoring Guide */}
          <Card>
            <CardHeader>
              <CardTitle>Road Quality Scoring Guide</CardTitle>
              <CardDescription>Understanding the assessment criteria</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <h4 className="font-medium mb-3">Quality Categories</h4>
                  <div className="space-y-3">
                    {Object.entries(roadCategories).map(([category, info]) => (
                      <div key={category} className="flex items-start gap-3 p-3 border rounded-lg">
                        <div className="flex items-center gap-2" style={{ color: info.color }}>
                          {getCategoryIcon(category)}
                          <span className="font-medium">{category}</span>
                        </div>
                        <div className="flex-1">
                          <div className="text-sm font-medium text-gray-600">Score: {info.range}</div>
                          <div className="text-sm text-gray-600">{info.description}</div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <h4 className="font-medium mb-3">Defect Types (0-3 points each)</h4>
                  <div className="space-y-3">
                    {Object.entries(defectTypes).map(([key, defect]) => (
                      <div key={key} className="p-3 border rounded-lg">
                        <div className="font-medium text-gray-900">{defect.name}</div>
                        <div className="text-sm text-gray-600">{defect.description}</div>
                        <div className="text-xs text-gray-500 mt-1">Max Score: {defect.maxScore}</div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
};

export default RoadAnalyzer;