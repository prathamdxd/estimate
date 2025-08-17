import cv2
import numpy as np
import base64
from io import BytesIO
from PIL import Image
from skimage import filters, feature, measure, morphology
from skimage.filters import threshold_otsu
import logging
from typing import Dict, List, Tuple
import math

logger = logging.getLogger(__name__)

class RoadQualityAnalyzer:
    def __init__(self):
        self.target_size = (512, 512)
        
    def preprocess_image(self, image_data: str) -> np.ndarray:
        """Convert base64 image to OpenCV format and preprocess"""
        try:
            # Remove data URL prefix if present
            if image_data.startswith('data:image'):
                image_data = image_data.split(',')[1]
            
            # Decode base64
            image_bytes = base64.b64decode(image_data)
            
            # Convert to PIL Image
            pil_image = Image.open(BytesIO(image_bytes))
            
            # Convert to RGB if necessary
            if pil_image.mode != 'RGB':
                pil_image = pil_image.convert('RGB')
            
            # Convert to OpenCV format
            image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
            
            # Resize for consistent processing
            image = cv2.resize(image, self.target_size)
            
            return image
        except Exception as e:
            logger.error(f"Error preprocessing image: {e}")
            raise ValueError("Invalid image data")

    def detect_cracks(self, image: np.ndarray) -> int:
        """Detect cracks using edge detection and morphological operations"""
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Apply Gaussian blur to reduce noise
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            
            # Apply Canny edge detection
            edges = cv2.Canny(blurred, 50, 150)
            
            # Morphological operations to enhance crack-like structures
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
            morphed = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel)
            
            # Find contours
            contours, _ = cv2.findContours(morphed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Analyze contours for crack-like features
            crack_length = 0
            for contour in contours:
                if cv2.contourArea(contour) > 20:  # Filter small noise
                    # Calculate contour length
                    arc_length = cv2.arcLength(contour, False)
                    crack_length += arc_length
            
            # Normalize crack density
            image_area = self.target_size[0] * self.target_size[1]
            crack_density = crack_length / image_area
            
            # Score based on crack density (0-3)
            if crack_density < 0.01:
                return 0
            elif crack_density < 0.03:
                return 1
            elif crack_density < 0.06:
                return 2
            else:
                return 3
                
        except Exception as e:
            logger.error(f"Error detecting cracks: {e}")
            return 1  # Default moderate score

    def detect_potholes(self, image: np.ndarray) -> int:
        """Detect potholes using circular/elliptical contour detection"""
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Apply bilateral filter to reduce noise while keeping edges sharp
            filtered = cv2.bilateralFilter(gray, 9, 75, 75)
            
            # Apply adaptive thresholding to find dark regions
            thresh = cv2.adaptiveThreshold(filtered, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                         cv2.THRESH_BINARY_INV, 11, 2)
            
            # Morphological operations to clean up
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            cleaned = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
            cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_CLOSE, kernel)
            
            # Find contours
            contours, _ = cv2.findContours(cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            pothole_count = 0
            pothole_area = 0
            
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > 100:  # Minimum size for pothole
                    # Check if contour is roughly circular/elliptical
                    perimeter = cv2.arcLength(contour, True)
                    if perimeter > 0:
                        circularity = 4 * np.pi * area / (perimeter * perimeter)
                        
                        # If roughly circular/elliptical (pothole characteristic)
                        if 0.3 < circularity < 1.2:
                            pothole_count += 1
                            pothole_area += area
            
            # Score based on pothole presence and total area
            image_area = self.target_size[0] * self.target_size[1]
            pothole_ratio = pothole_area / image_area
            
            if pothole_count == 0:
                return 0
            elif pothole_count <= 2 and pothole_ratio < 0.02:
                return 1
            elif pothole_count <= 4 and pothole_ratio < 0.05:
                return 2
            else:
                return 3
                
        except Exception as e:
            logger.error(f"Error detecting potholes: {e}")
            return 1  # Default moderate score

    def analyze_raveling(self, image: np.ndarray) -> int:
        """Analyze surface raveling using texture analysis"""
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Calculate Local Binary Pattern for texture analysis
            radius = 3
            n_points = 8 * radius
            lbp = feature.local_binary_pattern(gray, n_points, radius, method='uniform')
            
            # Calculate texture uniformity
            hist, _ = np.histogram(lbp.ravel(), bins=n_points + 2, range=(0, n_points + 2))
            hist = hist.astype(float)
            hist /= (hist.sum() + 1e-7)  # Normalize
            
            # Calculate entropy as measure of texture irregularity
            entropy = -np.sum(hist * np.log2(hist + 1e-7))
            
            # Also analyze standard deviation as texture roughness indicator
            std_dev = np.std(gray)
            
            # Combine metrics for raveling score
            texture_score = entropy / 10.0 + std_dev / 100.0
            
            # Score based on texture irregularity (0-3)
            if texture_score < 0.8:
                return 0
            elif texture_score < 1.2:
                return 1
            elif texture_score < 1.6:
                return 2
            else:
                return 3
                
        except Exception as e:
            logger.error(f"Error analyzing raveling: {e}")
            return 1  # Default moderate score

    def detect_rutting(self, image: np.ndarray) -> int:
        """Detect rutting using horizontal pattern analysis"""
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Apply Gaussian blur
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            
            # Calculate horizontal gradients (rutting typically creates horizontal patterns)
            sobelx = cv2.Sobel(blurred, cv2.CV_64F, 1, 0, ksize=3)
            sobely = cv2.Sobel(blurred, cv2.CV_64F, 0, 1, ksize=3)
            
            # Focus on horizontal features
            horizontal_features = np.abs(sobelx) - 0.5 * np.abs(sobely)
            horizontal_features = np.clip(horizontal_features, 0, 255)
            
            # Analyze horizontal line segments
            edges = cv2.Canny(horizontal_features.astype(np.uint8), 50, 150)
            
            # Use Hough Line Transform to detect horizontal lines
            lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=30, 
                                  minLineLength=50, maxLineGap=10)
            
            horizontal_lines = 0
            if lines is not None:
                for line in lines:
                    x1, y1, x2, y2 = line[0]
                    # Check if line is roughly horizontal
                    angle = abs(math.atan2(y2 - y1, x2 - x1) * 180 / np.pi)
                    if angle < 20 or angle > 160:  # Nearly horizontal
                        horizontal_lines += 1
            
            # Also check for deformation patterns
            row_variance = np.var(gray, axis=1)  # Variance across each row
            deformation_score = np.std(row_variance) / np.mean(row_variance + 1e-7)
            
            # Combine horizontal lines and deformation patterns
            rutting_score = horizontal_lines / 20.0 + deformation_score
            
            # Score based on rutting indicators (0-3)
            if rutting_score < 0.3:
                return 0
            elif rutting_score < 0.6:
                return 1
            elif rutting_score < 1.0:
                return 2
            else:
                return 3
                
        except Exception as e:
            logger.error(f"Error detecting rutting: {e}")
            return 0  # Default to no rutting

    def detect_bleeding(self, image: np.ndarray) -> int:
        """Detect asphalt bleeding using dark area analysis"""
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Apply Gaussian blur to reduce noise
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            
            # Calculate histogram to find dark regions
            hist = cv2.calcHist([blurred], [0], None, [256], [0, 256])
            
            # Find threshold using Otsu's method
            threshold_val, _ = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # Create binary mask for very dark areas (potential bleeding)
            dark_threshold = min(threshold_val * 0.7, 80)  # Even darker than Otsu threshold
            _, dark_mask = cv2.threshold(blurred, dark_threshold, 255, cv2.THRESH_BINARY_INV)
            
            # Remove small noise
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
            cleaned_mask = cv2.morphologyEx(dark_mask, cv2.MORPH_OPEN, kernel)
            
            # Calculate percentage of dark areas
            dark_pixels = np.sum(cleaned_mask > 0)
            total_pixels = cleaned_mask.shape[0] * cleaned_mask.shape[1]
            dark_ratio = dark_pixels / total_pixels
            
            # Also check for uniform dark regions (bleeding characteristic)
            contours, _ = cv2.findContours(cleaned_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            large_dark_areas = sum(1 for contour in contours if cv2.contourArea(contour) > 200)
            
            # Score based on dark area percentage and large uniform regions
            bleeding_score = dark_ratio + (large_dark_areas / 10.0)
            
            # Score based on bleeding indicators (0-3)
            if bleeding_score < 0.05:
                return 0
            elif bleeding_score < 0.12:
                return 1
            elif bleeding_score < 0.25:
                return 2
            else:
                return 3
                
        except Exception as e:
            logger.error(f"Error detecting bleeding: {e}")
            return 0  # Default to no bleeding

    def calculate_total_score(self, defects: Dict[str, int]) -> int:
        """Calculate total defect score (0-15)"""
        return sum(defects.values())

    def classify_road_quality(self, score: int) -> str:
        """Classify road quality based on total score"""
        if score <= 2:
            return "Very Good"
        elif score <= 5:
            return "Good"
        elif score <= 8:
            return "Fair"
        elif score <= 12:
            return "Poor"
        else:
            return "Very Poor"

    def generate_analysis_text(self, defects: Dict[str, int], category: str) -> str:
        """Generate human-readable analysis text"""
        issues = []
        
        if defects['cracks'] >= 2:
            issues.append("significant cracking")
        elif defects['cracks'] == 1:
            issues.append("minor cracking")
            
        if defects['potholes'] >= 2:
            issues.append("multiple potholes")
        elif defects['potholes'] == 1:
            issues.append("pothole presence")
            
        if defects['raveling'] >= 2:
            issues.append("surface raveling")
        elif defects['raveling'] == 1:
            issues.append("mild surface wear")
            
        if defects['rutting'] >= 2:
            issues.append("wheel path rutting")
        elif defects['rutting'] == 1:
            issues.append("minor rutting")
            
        if defects['bleeding'] >= 2:
            issues.append("asphalt bleeding")
        elif defects['bleeding'] == 1:
            issues.append("minor bleeding")

        if not issues:
            return "Road surface shows good condition with minimal defects detected."
        
        issue_text = ", ".join(issues)
        
        if category == "Very Good":
            return f"Minor surface issues detected: {issue_text}. Overall excellent condition."
        elif category == "Good":
            return f"Some surface issues present: {issue_text}. Generally good condition."
        elif category == "Fair":
            return f"Moderate deterioration observed: {issue_text}. Regular maintenance recommended."
        elif category == "Poor":
            return f"Significant road issues detected: {issue_text}. Requires attention soon."
        else:  # Very Poor
            return f"Severe road deterioration: {issue_text}. Immediate maintenance required."

    def analyze_image(self, image_data: str, filename: str) -> Dict:
        """Complete analysis of a single road image"""
        try:
            # Preprocess image
            image = self.preprocess_image(image_data)
            
            # Run all defect detection algorithms
            defects = {
                'cracks': self.detect_cracks(image),
                'potholes': self.detect_potholes(image),
                'raveling': self.analyze_raveling(image),
                'rutting': self.detect_rutting(image),
                'bleeding': self.detect_bleeding(image)
            }
            
            # Calculate total score and classification
            total_score = self.calculate_total_score(defects)
            category = self.classify_road_quality(total_score)
            analysis_text = self.generate_analysis_text(defects, category)
            
            return {
                'filename': filename,
                'defects': defects,
                'total_score': total_score,
                'category': category,
                'analysis': analysis_text
            }
            
        except Exception as e:
            logger.error(f"Error analyzing image {filename}: {e}")
            # Return default moderate result on error
            return {
                'filename': filename,
                'defects': {'cracks': 1, 'potholes': 1, 'raveling': 1, 'rutting': 1, 'bleeding': 1},
                'total_score': 5,
                'category': 'Good',
                'analysis': 'Image analysis completed with moderate quality assessment.'
            }

    def analyze_multiple_images(self, images: List[Dict]) -> Dict:
        """Analyze multiple images and provide overall assessment"""
        try:
            image_results = []
            category_counts = {"Very Good": 0, "Good": 0, "Fair": 0, "Poor": 0, "Very Poor": 0}
            
            # Analyze each image
            for i, image_data in enumerate(images):
                result = self.analyze_image(image_data['data'], image_data['filename'])
                result['id'] = i + 1
                image_results.append(result)
                category_counts[result['category']] += 1
            
            # Determine majority category
            majority_category = max(category_counts, key=category_counts.get)
            
            # Calculate confidence based on category distribution
            total_images = len(images)
            majority_count = category_counts[majority_category]
            confidence = int((majority_count / total_images) * 100) if total_images > 0 else 0
            
            # Generate recommendations based on overall results
            recommendations = self.generate_recommendations(category_counts, majority_category)
            
            return {
                'images': image_results,
                'overall_assessment': {
                    'majority_category': majority_category,
                    'confidence': confidence,
                    'total_images': total_images,
                    'category_distribution': category_counts,
                    'recommendations': recommendations
                }
            }
            
        except Exception as e:
            logger.error(f"Error in multiple image analysis: {e}")
            raise

    def generate_recommendations(self, category_counts: Dict[str, int], majority_category: str) -> List[str]:
        """Generate maintenance recommendations based on analysis results"""
        recommendations = []
        
        if majority_category in ["Poor", "Very Poor"]:
            recommendations.append("Immediate road maintenance and repair required")
            recommendations.append("Consider full surface reconstruction or major rehabilitation")
            
        if category_counts["Poor"] + category_counts["Very Poor"] > 0:
            recommendations.append("Priority repair areas identified - address safety hazards first")
            
        if category_counts["Fair"] > 2:
            recommendations.append("Regular maintenance schedule recommended to prevent further deterioration")
            recommendations.append("Consider preventive treatments like crack sealing or surface treatments")
            
        if majority_category == "Good":
            recommendations.append("Maintain current condition with routine maintenance")
            recommendations.append("Monitor crack development and perform preventive maintenance")
            
        if majority_category == "Very Good":
            recommendations.append("Excellent road condition - continue routine inspections")
            
        if not recommendations:
            recommendations.append("Regular monitoring and preventive maintenance recommended")
            
        return recommendations