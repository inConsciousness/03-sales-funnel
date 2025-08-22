import pytest
import json
import requests
import time
from unittest.mock import Mock, patch
from src.lambda_handler import handler
from src.predictor import SalesFunnelPredictor
from src.lead_prioritizer import LeadPrioritizer
from src.feedback_handler import FeedbackHandler

class TestSalesFunnelIntegration:
    
    @pytest.fixture
    def sample_lead_data(self):
        return {
            "lead_id": "test_lead_001",
            "lead_score": 85,
            "company_size": 500,
            "deal_value": 75000,
            "days_in_funnel": 15,
            "interaction_count": 8,
            "email_open_rate": 0.75,
            "website_visits": 12,
            "lead_source": "website",
            "industry": "technology",
            "region": "north",
            "sales_stage": "qualified"
        }
    
    @pytest.fixture
    def mock_event(self):
        return {
            "httpMethod": "POST",
            "path": "/predict",
            "body": json.dumps({
                "lead_data": {
                    "lead_id": "test_lead_001",
                    "lead_score": 85,
                    "company_size": 500,
                    "deal_value": 75000,
                    "days_in_funnel": 15,
                    "interaction_count": 8,
                    "email_open_rate": 0.75,
                    "website_visits": 12,
                    "lead_source": "website",
                    "industry": "technology",
                    "region": "north",
                    "sales_stage": "qualified"
                }
            })
        }
    
    def test_prediction_endpoint_integration(self, mock_event):
        """Test the complete prediction endpoint flow"""
        with patch('src.predictor.SalesFunnelPredictor.load_model'):
            with patch('src.predictor.xgb.XGBClassifier.predict_proba') as mock_predict:
                # Mock prediction response
                mock_predict.return_value = [[0.2, 0.8]]  # 80% conversion probability
                
                # Call the handler
                response = handler(mock_event, {})
                
                # Verify response structure
                assert response['statusCode'] == 200
                body = json.loads(response['body'])
                assert 'prediction' in body
                assert 'conversion_probability' in body
                assert 'priority_level' in body
                assert body['lead_id'] == 'test_lead_001'
    
    def test_lead_prioritization_integration(self):
        """Test lead prioritization integration"""
        with patch('src.lead_prioritizer.psycopg2.connect') as mock_connect:
            # Mock database connection and cursor
            mock_cursor = Mock()
            mock_cursor.description = [
                ('lead_id',), ('company_name',), ('conversion_probability',)
            ]
            mock_cursor.fetchall.return_value = [
                ('lead_001', 'Test Company', 0.85)
            ]
            mock_connect.return_value.cursor.return_value = mock_cursor
            
            prioritizer = LeadPrioritizer()
            leads = prioritizer.get_prioritized_leads(limit=10, priority_level="high")
            
            assert len(leads) > 0
            assert 'lead_id' in leads[0]
            assert 'conversion_probability' in leads[0]
    
    def test_feedback_storage_integration(self):
        """Test feedback storage integration"""
        with patch('src.feedback_handler.psycopg2.connect') as mock_connect:
            with patch('src.feedback_handler.boto3.client') as mock_s3:
                # Mock database connection
                mock_cursor = Mock()
                mock_connect.return_value.cursor.return_value = mock_cursor
                
                # Mock S3 client
                mock_s3_client = Mock()
                mock_s3.return_value = mock_s3_client
                
                feedback_handler = FeedbackHandler()
                result = feedback_handler.store_feedback(
                    lead_id="test_lead_001",
                    actual_outcome=True,
                    predicted_probability=0.8
                )
                
                assert result is True
                mock_cursor.execute.assert_called()
                mock_connect.return_value.commit.assert_called()
    
    def test_model_retraining_trigger(self):
        """Test model retraining trigger based on feedback"""
        with patch('src.feedback_handler.FeedbackHandler.get_feedback_analytics') as mock_analytics:
            with patch('src.feedback_handler.boto3.client') as mock_s3:
                # Mock high error rate scenario
                mock_analytics.return_value = {
                    'high_error_rate': 0.25,  # Above 20% threshold
                    'total_feedback': 150
                }
                
                # Mock S3 client
                mock_s3_client = Mock()
                mock_s3.return_value = mock_s3_client
                
                feedback_handler = FeedbackHandler()
                should_retrain = feedback_handler.trigger_model_retraining()
                
                assert should_retrain is True
                mock_s3_client.put_object.assert_called()
    
    def test_end_to_end_prediction_flow(self, sample_lead_data):
        """Test complete end-to-end prediction flow"""
        with patch('src.predictor.SalesFunnelPredictor.load_model'):
            with patch('src.predictor.xgb.XGBClassifier.predict_proba') as mock_predict:
                # Mock prediction
                mock_predict.return_value = [[0.15, 0.85]]
                
                predictor = SalesFunnelPredictor()
                prediction = predictor.predict(sample_lead_data)
                
                # Verify prediction structure
                assert 'conversion_probability' in prediction
                assert 'priority_level' in prediction
                assert 'confidence_score' in prediction
                assert 'key_factors' in prediction
                assert 'recommended_actions' in prediction
                
                # Verify prediction values
                assert prediction['conversion_probability'] == 0.85
                assert prediction['priority_level'] == 'high'
                assert prediction['confidence_score'] > 0
    
    def test_error_handling_integration(self):
        """Test error handling in integration scenarios"""
        # Test with invalid lead data
        invalid_event = {
            "httpMethod": "POST",
            "path": "/predict",
            "body": json.dumps({
                "lead_data": {}  # Empty data
            })
        }
        
        response = handler(invalid_event, {})
        assert response['statusCode'] == 400
        
        # Test with missing endpoint
        invalid_event = {
            "httpMethod": "GET",
            "path": "/invalid-endpoint"
        }
        
        response = handler(invalid_event, {})
        assert response['statusCode'] == 404
    
    def test_health_check_endpoint(self):
        """Test health check endpoint"""
        health_event = {
            "httpMethod": "GET",
            "path": "/health"
        }
        
        response = handler(health_event, {})
        assert response['statusCode'] == 200
        
        body = json.loads(response['body'])
        assert body['status'] == 'healthy'
        assert body['service'] == 'sales-funnel-api'
    
    def test_cors_headers(self, mock_event):
        """Test CORS headers are properly set"""
        with patch('src.predictor.SalesFunnelPredictor.load_model'):
            with patch('src.predictor.xgb.XGBClassifier.predict_proba') as mock_predict:
                mock_predict.return_value = [[0.2, 0.8]]
                
                response = handler(mock_event, {})
                
                headers = response['headers']
                assert 'Access-Control-Allow-Origin' in headers
                assert 'Access-Control-Allow-Headers' in headers
                assert 'Access-Control-Allow-Methods' in headers
                assert headers['Content-Type'] == 'application/json'
    
    def test_performance_metrics(self, sample_lead_data):
        """Test performance metrics collection"""
        with patch('src.predictor.SalesFunnelPredictor.load_model'):
            with patch('src.predictor.xgb.XGBClassifier.predict_proba') as mock_predict:
                mock_predict.return_value = [[0.2, 0.8]]
                
                start_time = time.time()
                predictor = SalesFunnelPredictor()
                prediction = predictor.predict(sample_lead_data)
                end_time = time.time()
                
                # Verify prediction completes within reasonable time
                assert (end_time - start_time) < 1.0  # Should complete within 1 second
                assert prediction is not None
    
    def test_data_validation(self):
        """Test data validation in the pipeline"""
        # Test with missing required fields
        incomplete_data = {
            "lead_id": "test_lead_002",
            "lead_score": 85
            # Missing other required fields
        }
        
        with patch('src.predictor.SalesFunnelPredictor.load_model'):
            with patch('src.predictor.xgb.XGBClassifier.predict_proba') as mock_predict:
                mock_predict.return_value = [[0.3, 0.7]]
                
                predictor = SalesFunnelPredictor()
                prediction = predictor.predict(incomplete_data)
                
                # Should handle missing fields gracefully
                assert prediction is not None
                assert 'conversion_probability' in prediction
