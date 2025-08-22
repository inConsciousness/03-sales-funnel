import logging
import boto3
import psycopg2
import json
from datetime import datetime
from typing import Dict, Any
from config import config

logger = logging.getLogger(__name__)

class FeedbackHandler:
    def __init__(self):
        self.db_connection = None
        self.s3_client = boto3.client('s3')
        self.connect_database()
    
    def connect_database(self):
        """Connect to the database"""
        try:
            self.db_connection = psycopg2.connect(
                host=config.db_host,
                port=config.db_port,
                database=config.db_name,
                user=config.db_user,
                password=config.db_password
            )
            logger.info("Database connection established for feedback")
        except Exception as e:
            logger.error(f"Database connection failed: {str(e)}")
            raise
    
    def store_feedback(self, lead_id: str, actual_outcome: bool, predicted_probability: float) -> bool:
        """Store prediction feedback for model improvement"""
        try:
            # Store in database
            query = """
                INSERT INTO prediction_feedback 
                (lead_id, actual_outcome, predicted_probability, feedback_date, prediction_error)
                VALUES (%s, %s, %s, %s, %s)
            """
            
            prediction_error = abs(actual_outcome - predicted_probability)
            feedback_date = datetime.now()
            
            cursor = self.db_connection.cursor()
            cursor.execute(query, (
                lead_id, 
                actual_outcome, 
                predicted_probability, 
                feedback_date,
                prediction_error
            ))
            self.db_connection.commit()
            cursor.close()
            
            # Store in S3 for batch processing
            self.store_feedback_s3(lead_id, actual_outcome, predicted_probability)
            
            logger.info(f"Feedback stored for lead {lead_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to store feedback: {str(e)}")
            return False
    
    def store_feedback_s3(self, lead_id: str, actual_outcome: bool, predicted_probability: float):
        """Store feedback in S3 for batch model retraining"""
        try:
            feedback_data = {
                'lead_id': lead_id,
                'actual_outcome': actual_outcome,
                'predicted_probability': predicted_probability,
                'timestamp': datetime.now().isoformat(),
                'prediction_error': abs(actual_outcome - predicted_probability)
            }
            
            # Append to feedback file in S3
            feedback_key = f"feedback/prediction_feedback_{datetime.now().strftime('%Y-%m-%d')}.jsonl"
            
            # Get existing feedback if any
            try:
                response = self.s3_client.get_object(
                    Bucket=config.s3_bucket,
                    Key=feedback_key
                )
                existing_feedback = response['Body'].read().decode('utf-8')
            except:
                existing_feedback = ""
            
            # Append new feedback
            new_feedback = existing_feedback + json.dumps(feedback_data) + '\n'
            
            # Upload updated feedback
            self.s3_client.put_object(
                Bucket=config.s3_bucket,
                Key=feedback_key,
                Body=new_feedback.encode('utf-8')
            )
            
            logger.info(f"Feedback stored in S3: {feedback_key}")
            
        except Exception as e:
            logger.error(f"Failed to store feedback in S3: {str(e)}")
    
    def get_feedback_analytics(self, days: int = 30) -> Dict[str, Any]:
        """Get analytics on prediction feedback"""
        try:
            query = """
                SELECT 
                    COUNT(*) as total_feedback,
                    AVG(prediction_error) as avg_error,
                    AVG(CASE WHEN actual_outcome = 1 THEN 1 ELSE 0 END) as actual_conversion_rate,
                    AVG(predicted_probability) as avg_predicted_probability,
                    COUNT(CASE WHEN prediction_error > 0.2 THEN 1 END) as high_error_count
                FROM prediction_feedback 
                WHERE feedback_date >= NOW() - INTERVAL '%s days'
            """
            
            cursor = self.db_connection.cursor()
            cursor.execute(query, (days,))
            
            columns = [desc[0] for desc in cursor.description]
            row = cursor.fetchone()
            cursor.close()
            
            if row:
                analytics = dict(zip(columns, row))
                
                # Calculate additional metrics
                total_feedback = analytics['total_feedback']
                if total_feedback > 0:
                    analytics['high_error_rate'] = analytics['high_error_count'] / total_feedback
                    analytics['accuracy'] = 1 - analytics['avg_error']
                else:
                    analytics['high_error_rate'] = 0
                    analytics['accuracy'] = 0
                
                return analytics
            else:
                return {
                    'total_feedback': 0,
                    'avg_error': 0,
                    'actual_conversion_rate': 0,
                    'avg_predicted_probability': 0,
                    'high_error_count': 0,
                    'high_error_rate': 0,
                    'accuracy': 0
                }
                
        except Exception as e:
            logger.error(f"Failed to get feedback analytics: {str(e)}")
            return {}
    
    def get_model_performance_trends(self) -> Dict[str, Any]:
        """Get model performance trends over time"""
        try:
            query = """
                SELECT 
                    DATE(feedback_date) as date,
                    COUNT(*) as feedback_count,
                    AVG(prediction_error) as avg_error,
                    AVG(CASE WHEN actual_outcome = 1 THEN 1 ELSE 0 END) as actual_conversion_rate
                FROM prediction_feedback 
                WHERE feedback_date >= NOW() - INTERVAL '90 days'
                GROUP BY DATE(feedback_date)
                ORDER BY date DESC
            """
            
            cursor = self.db_connection.cursor()
            cursor.execute(query)
            
            columns = [desc[0] for desc in cursor.description]
            rows = cursor.fetchall()
            
            trends = []
            for row in rows:
                trend_data = dict(zip(columns, row))
                # Convert date to string
                if hasattr(trend_data['date'], 'isoformat'):
                    trend_data['date'] = trend_data['date'].isoformat()
                trends.append(trend_data)
            
            cursor.close()
            
            return {
                'daily_trends': trends,
                'total_days': len(trends),
                'avg_daily_feedback': sum(t['feedback_count'] for t in trends) / len(trends) if trends else 0
            }
            
        except Exception as e:
            logger.error(f"Failed to get performance trends: {str(e)}")
            return {'daily_trends': [], 'total_days': 0, 'avg_daily_feedback': 0}
    
    def get_feedback_summary(self) -> Dict[str, Any]:
        """Get summary of recent feedback"""
        try:
            # Get recent feedback entries
            query = """
                SELECT 
                    lead_id,
                    actual_outcome,
                    predicted_probability,
                    prediction_error,
                    feedback_date
                FROM prediction_feedback 
                ORDER BY feedback_date DESC
                LIMIT 10
            """
            
            cursor = self.db_connection.cursor()
            cursor.execute(query)
            
            columns = [desc[0] for desc in cursor.description]
            rows = cursor.fetchall()
            
            recent_feedback = []
            for row in rows:
                feedback_data = dict(zip(columns, row))
                # Convert datetime to string
                if hasattr(feedback_data['feedback_date'], 'isoformat'):
                    feedback_data['feedback_date'] = feedback_data['feedback_date'].isoformat()
                recent_feedback.append(feedback_data)
            
            cursor.close()
            
            # Get analytics
            analytics = self.get_feedback_analytics(30)
            
            return {
                'recent_feedback': recent_feedback,
                'analytics': analytics,
                'trends': self.get_model_performance_trends()
            }
            
        except Exception as e:
            logger.error(f"Failed to get feedback summary: {str(e)}")
            return {'recent_feedback': [], 'analytics': {}, 'trends': {}}
    
    def trigger_model_retraining(self) -> bool:
        """Trigger model retraining based on feedback"""
        try:
            # Check if retraining is needed
            analytics = self.get_feedback_analytics(7)  # Last 7 days
            
            # Trigger retraining if:
            # 1. High error rate (>20%)
            # 2. Significant feedback volume (>100)
            # 3. Declining accuracy trend
            
            should_retrain = (
                analytics.get('high_error_rate', 0) > 0.2 or
                analytics.get('total_feedback', 0) > 100
            )
            
            if should_retrain:
                # Create retraining trigger file in S3
                trigger_data = {
                    'trigger_date': datetime.now().isoformat(),
                    'reason': 'feedback_threshold_met',
                    'analytics': analytics
                }
                
                trigger_key = f"triggers/retrain_trigger_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                
                self.s3_client.put_object(
                    Bucket=config.s3_bucket,
                    Key=trigger_key,
                    Body=json.dumps(trigger_data).encode('utf-8')
                )
                
                logger.info(f"Model retraining triggered: {trigger_key}")
                return True
            else:
                logger.info("Model retraining not needed based on current feedback")
                return False
                
        except Exception as e:
            logger.error(f"Failed to trigger model retraining: {str(e)}")
            return False
