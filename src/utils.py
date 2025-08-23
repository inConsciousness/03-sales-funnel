"""
Utility functions for the Sales Funnel Analysis Engine.
Common helper functions used across the application.
"""

import json
import logging
import hashlib
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Union
import pandas as pd
import numpy as np
from config import config

logger = logging.getLogger(__name__)

class DataValidator:
    """Data validation utilities"""
    
    @staticmethod
    def validate_lead_data(lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and sanitize lead data"""
        required_fields = ['lead_id', 'lead_score', 'company_size', 'deal_value']
        optional_fields = {
            'days_in_funnel': 0,
            'interaction_count': 0,
            'email_open_rate': 0.0,
            'website_visits': 0,
            'lead_source': 'unknown',
            'industry': 'unknown',
            'region': 'unknown',
            'sales_stage': 'unknown'
        }
        
        # Check required fields
        for field in required_fields:
            if field not in lead_data:
                raise ValueError(f"Required field '{field}' is missing")
        
        # Set default values for optional fields
        for field, default_value in optional_fields.items():
            if field not in lead_data:
                lead_data[field] = default_value
        
        # Validate data types and ranges
        lead_data['lead_score'] = float(lead_data['lead_score'])
        lead_data['company_size'] = int(lead_data['company_size'])
        lead_data['deal_value'] = float(lead_data['deal_value'])
        lead_data['days_in_funnel'] = int(lead_data['days_in_funnel'])
        lead_data['interaction_count'] = int(lead_data['interaction_count'])
        lead_data['email_open_rate'] = float(lead_data['email_open_rate'])
        lead_data['website_visits'] = int(lead_data['website_visits'])
        
        # Validate ranges
        if not (0 <= lead_data['lead_score'] <= 100):
            raise ValueError("lead_score must be between 0 and 100")
        if not (0 <= lead_data['email_open_rate'] <= 1):
            raise ValueError("email_open_rate must be between 0 and 1")
        if lead_data['deal_value'] < 0:
            raise ValueError("deal_value must be non-negative")
        
        return lead_data

class FeatureEngineer:
    """Feature engineering utilities"""
    
    @staticmethod
    def create_interaction_features(lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create interaction-based features"""
        features = lead_data.copy()
        
        # Interaction density (interactions per day)
        days_in_funnel = max(lead_data['days_in_funnel'], 1)
        features['interaction_density'] = lead_data['interaction_count'] / days_in_funnel
        
        # Engagement score
        features['engagement_score'] = (
            lead_data['email_open_rate'] * 0.4 +
            min(lead_data['website_visits'] / 10, 1.0) * 0.3 +
            min(lead_data['interaction_count'] / 20, 1.0) * 0.3
        )
        
        # Deal velocity (deal value per day)
        features['deal_velocity'] = lead_data['deal_value'] / days_in_funnel
        
        return features
    
    @staticmethod
    def create_temporal_features(lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create time-based features"""
        features = lead_data.copy()
        
        # Day of week (assuming lead creation date is available)
        current_date = datetime.now()
        features['day_of_week'] = current_date.weekday()
        features['month'] = current_date.month
        features['quarter'] = (current_date.month - 1) // 3 + 1
        
        # Time-based engagement
        features['recent_activity'] = 1 if lead_data['interaction_count'] > 0 else 0
        
        return features

class MetricsCalculator:
    """Performance metrics calculation utilities"""
    
    @staticmethod
    def calculate_conversion_rate(predictions: List[float], actuals: List[int]) -> float:
        """Calculate conversion rate"""
        if not predictions or not actuals:
            return 0.0
        return sum(actuals) / len(actuals)
    
    @staticmethod
    def calculate_auc_score(predictions: List[float], actuals: List[int]) -> float:
        """Calculate ROC AUC score"""
        try:
            from sklearn.metrics import roc_auc_score
            return roc_auc_score(actuals, predictions)
        except ImportError:
            logger.warning("scikit-learn not available for AUC calculation")
            return 0.0
    
    @staticmethod
    def calculate_precision_recall(predictions: List[float], actuals: List[int], threshold: float = 0.5) -> Dict[str, float]:
        """Calculate precision and recall"""
        if not predictions or not actuals:
            return {'precision': 0.0, 'recall': 0.0, 'f1': 0.0}
        
        predicted_labels = [1 if p >= threshold else 0 for p in predictions]
        
        tp = sum(1 for p, a in zip(predicted_labels, actuals) if p == 1 and a == 1)
        fp = sum(1 for p, a in zip(predicted_labels, actuals) if p == 1 and a == 0)
        fn = sum(1 for p, a in zip(predicted_labels, actuals) if p == 0 and a == 1)
        
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
        
        return {'precision': precision, 'recall': recall, 'f1': f1}

class DatabaseUtils:
    """Database utility functions"""
    
    @staticmethod
    def get_connection_string() -> str:
        """Get database connection string"""
        return f"postgresql://{config.db_user}:{config.db_password}@{config.db_host}:{config.db_port}/{config.db_name}"
    
    @staticmethod
    def execute_query(query: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Execute a database query"""
        try:
            import psycopg2
            from psycopg2.extras import RealDictCursor
            
            conn = psycopg2.connect(DatabaseUtils.get_connection_string())
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            cursor.execute(query, params or {})
            results = cursor.fetchall()
            
            cursor.close()
            conn.close()
            
            return [dict(row) for row in results]
            
        except Exception as e:
            logger.error(f"Database query failed: {str(e)}")
            raise

class CacheUtils:
    """Caching utilities"""
    
    _cache = {}
    
    @staticmethod
    def get(key: str) -> Optional[Any]:
        """Get value from cache"""
        if key in CacheUtils._cache:
            value, expiry = CacheUtils._cache[key]
            if expiry > datetime.now():
                return value
            else:
                del CacheUtils._cache[key]
        return None
    
    @staticmethod
    def set(key: str, value: Any, ttl_seconds: int = 300) -> None:
        """Set value in cache with TTL"""
        expiry = datetime.now() + timedelta(seconds=ttl_seconds)
        CacheUtils._cache[key] = (value, expiry)
    
    @staticmethod
    def clear() -> None:
        """Clear all cached data"""
        CacheUtils._cache.clear()

class SecurityUtils:
    """Security utility functions"""
    
    @staticmethod
    def hash_data(data: str) -> str:
        """Hash sensitive data"""
        return hashlib.sha256(data.encode()).hexdigest()
    
    @staticmethod
    def generate_api_key() -> str:
        """Generate a secure API key"""
        return str(uuid.uuid4())
    
    @staticmethod
    def validate_api_key(api_key: str) -> bool:
        """Validate API key format"""
        try:
            uuid.UUID(api_key)
            return True
        except ValueError:
            return False

class LogUtils:
    """Logging utility functions"""
    
    @staticmethod
    def setup_logging(level: str = "INFO") -> None:
        """Setup structured logging"""
        import structlog
        
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.stdlib.PositionalArgumentsFormatter(),
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.UnicodeDecoder(),
                structlog.processors.JSONRenderer()
            ],
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )
        
        logging.basicConfig(
            format="%(message)s",
            level=getattr(logging, level.upper())
        )
    
    @staticmethod
    def log_prediction(lead_id: str, prediction: float, features: Dict[str, Any]) -> None:
        """Log prediction details"""
        logger.info(
            "prediction_made",
            lead_id=lead_id,
            prediction=prediction,
            feature_count=len(features),
            timestamp=datetime.now().isoformat()
        )

def format_response(data: Any, status_code: int = 200, message: str = "Success") -> Dict[str, Any]:
    """Format API response"""
    return {
        "status_code": status_code,
        "message": message,
        "data": data,
        "timestamp": datetime.now().isoformat()
    }

def handle_errors(func):
    """Decorator for error handling"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            logger.error(f"Validation error: {str(e)}")
            return format_response(None, 400, str(e))
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            return format_response(None, 500, "Internal server error")
    return wrapper
