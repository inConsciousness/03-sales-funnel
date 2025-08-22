import xgboost as xgb
import pandas as pd
import numpy as np
import logging
import boto3
import os
from typing import Dict, Any
from config import config

logger = logging.getLogger(__name__)

class SalesFunnelPredictor:
    def __init__(self):
        self.model = None
        self.feature_columns = [
            'lead_score', 'company_size', 'deal_value', 'days_in_funnel',
            'interaction_count', 'email_open_rate', 'website_visits',
            'lead_source', 'industry', 'region', 'sales_stage'
        ]
        self.load_model()
    
    def load_model(self):
        """Load the trained XGBoost model"""
        try:
            # Try to load from local path first
            model_path = f"{config.model_path}/sales_funnel_model.json"
            if os.path.exists(model_path):
                self.model = xgb.XGBClassifier()
                self.model.load_model(model_path)
            else:
                # Load from S3
                s3_client = boto3.client('s3')
                bucket_name = config.s3_bucket
                model_key = "models/sales_funnel_model.json"
                
                # Download model to temp location
                temp_path = "/tmp/sales_funnel_model.json"
                s3_client.download_file(bucket_name, model_key, temp_path)
                
                self.model = xgb.XGBClassifier()
                self.model.load_model(temp_path)
                
            logger.info("Model loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to load model: {str(e)}")
            raise
    
    def preprocess_features(self, lead_data: Dict[str, Any]) -> pd.DataFrame:
        """Preprocess lead data for prediction"""
        try:
            # Create feature vector
            features = {}
            
            # Numerical features
            features['lead_score'] = float(lead_data.get('lead_score', 0))
            features['company_size'] = int(lead_data.get('company_size', 0))
            features['deal_value'] = float(lead_data.get('deal_value', 0))
            features['days_in_funnel'] = int(lead_data.get('days_in_funnel', 0))
            features['interaction_count'] = int(lead_data.get('interaction_count', 0))
            features['email_open_rate'] = float(lead_data.get('email_open_rate', 0))
            features['website_visits'] = int(lead_data.get('website_visits', 0))
            
            # Categorical features - one-hot encoding
            lead_source = lead_data.get('lead_source', 'unknown')
            industry = lead_data.get('industry', 'unknown')
            region = lead_data.get('region', 'unknown')
            sales_stage = lead_data.get('sales_stage', 'unknown')
            
            # Create one-hot encoded features
            for source in ['website', 'email', 'social', 'referral', 'unknown']:
                features[f'lead_source_{source}'] = 1 if lead_source == source else 0
                
            for ind in ['technology', 'healthcare', 'finance', 'retail', 'manufacturing', 'unknown']:
                features[f'industry_{ind}'] = 1 if industry == ind else 0
                
            for reg in ['north', 'south', 'east', 'west', 'central', 'unknown']:
                features[f'region_{reg}'] = 1 if region == reg else 0
                
            for stage in ['prospect', 'qualified', 'proposal', 'negotiation', 'closed', 'unknown']:
                features[f'sales_stage_{stage}'] = 1 if sales_stage == stage else 0
            
            # Convert to DataFrame
            df = pd.DataFrame([features])
            
            # Ensure all required columns are present
            for col in self.feature_columns:
                if col not in df.columns:
                    df[col] = 0
            
            return df
            
        except Exception as e:
            logger.error(f"Feature preprocessing failed: {str(e)}")
            raise
    
    def predict(self, lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """Make prediction for a lead"""
        try:
            # Preprocess features
            features_df = self.preprocess_features(lead_data)
            
            # Make prediction
            if self.model is None:
                raise ValueError("Model not loaded")
            
            # Get prediction probability
            proba = self.model.predict_proba(features_df)[0]
            conversion_probability = float(proba[1])  # Probability of conversion
            
            # Determine priority level
            if conversion_probability >= 0.8:
                priority_level = "high"
            elif conversion_probability >= 0.6:
                priority_level = "medium"
            else:
                priority_level = "low"
            
            # Get feature importance for this prediction
            feature_importance = self.get_feature_importance(features_df)
            
            return {
                'conversion_probability': conversion_probability,
                'priority_level': priority_level,
                'confidence_score': self.calculate_confidence(conversion_probability),
                'key_factors': feature_importance[:3],  # Top 3 factors
                'recommended_actions': self.get_recommendations(conversion_probability, priority_level)
            }
            
        except Exception as e:
            logger.error(f"Prediction failed: {str(e)}")
            raise
    
    def get_feature_importance(self, features_df: pd.DataFrame) -> list:
        """Get feature importance for the prediction"""
        try:
            # Get feature importance scores
            importance_scores = self.model.feature_importances_
            feature_names = self.model.feature_names_in_
            
            # Create feature importance mapping
            feature_importance = list(zip(feature_names, importance_scores))
            feature_importance.sort(key=lambda x: x[1], reverse=True)
            
            return [{'feature': name, 'importance': float(score)} 
                   for name, score in feature_importance[:5]]
                   
        except Exception as e:
            logger.warning(f"Could not get feature importance: {str(e)}")
            return []
    
    def calculate_confidence(self, probability: float) -> float:
        """Calculate confidence score based on probability"""
        # Higher confidence for extreme probabilities
        if probability > 0.9 or probability < 0.1:
            return 0.95
        elif probability > 0.8 or probability < 0.2:
            return 0.85
        else:
            return 0.75
    
    def get_recommendations(self, probability: float, priority: str) -> list:
        """Get recommended actions based on prediction"""
        recommendations = []
        
        if priority == "high":
            recommendations.extend([
                "Immediate follow-up within 24 hours",
                "Schedule demo or meeting",
                "Prepare detailed proposal"
            ])
        elif priority == "medium":
            recommendations.extend([
                "Follow-up within 48 hours",
                "Send relevant case studies",
                "Schedule discovery call"
            ])
        else:
            recommendations.extend([
                "Add to nurture campaign",
                "Send educational content",
                "Monitor for engagement signals"
            ])
        
        return recommendations
