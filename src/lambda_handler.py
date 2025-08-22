import json
import logging
import boto3
import os
from typing import Dict, Any
from src.predictor import SalesFunnelPredictor
from src.lead_prioritizer import LeadPrioritizer
from src.feedback_handler import FeedbackHandler
from config import config

# Configure logging
logging.basicConfig(level=getattr(logging, config.log_level))
logger = logging.getLogger(__name__)

# Initialize components
predictor = SalesFunnelPredictor()
prioritizer = LeadPrioritizer()
feedback_handler = FeedbackHandler()

def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Main Lambda handler for sales funnel API"""
    try:
        # Parse request
        http_method = event.get('httpMethod', 'GET')
        path = event.get('path', '/')
        
        # Route requests
        if http_method == 'POST' and path == '/predict':
            return handle_prediction(event)
        elif http_method == 'GET' and path == '/leads/priority':
            return handle_lead_prioritization(event)
        elif http_method == 'POST' and path == '/feedback':
            return handle_feedback(event)
        elif http_method == 'GET' and path == '/health':
            return handle_health_check()
        else:
            return create_response(404, {'error': 'Endpoint not found'})
            
    except Exception as e:
        logger.error(f"Handler error: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def handle_prediction(event: Dict[str, Any]) -> Dict[str, Any]:
    """Handle prediction requests"""
    try:
        body = json.loads(event.get('body', '{}'))
        lead_data = body.get('lead_data', {})
        
        if not lead_data:
            return create_response(400, {'error': 'lead_data is required'})
        
        # Make prediction
        prediction = predictor.predict(lead_data)
        
        return create_response(200, {
            'prediction': prediction,
            'lead_id': lead_data.get('lead_id'),
            'conversion_probability': prediction['conversion_probability'],
            'priority_level': prediction['priority_level']
        })
        
    except Exception as e:
        logger.error(f"Prediction error: {str(e)}")
        return create_response(500, {'error': 'Prediction failed'})

def handle_lead_prioritization(event: Dict[str, Any]) -> Dict[str, Any]:
    """Handle lead prioritization requests"""
    try:
        query_params = event.get('queryStringParameters', {}) or {}
        limit = int(query_params.get('limit', 100))
        priority_level = query_params.get('priority_level', 'high')
        
        # Get prioritized leads
        leads = prioritizer.get_prioritized_leads(limit, priority_level)
        
        return create_response(200, {
            'leads': leads,
            'count': len(leads),
            'priority_level': priority_level
        })
        
    except Exception as e:
        logger.error(f"Prioritization error: {str(e)}")
        return create_response(500, {'error': 'Lead prioritization failed'})

def handle_feedback(event: Dict[str, Any]) -> Dict[str, Any]:
    """Handle prediction feedback"""
    try:
        body = json.loads(event.get('body', '{}'))
        lead_id = body.get('lead_id')
        actual_outcome = body.get('actual_outcome')
        predicted_probability = body.get('predicted_probability')
        
        if not all([lead_id, actual_outcome, predicted_probability]):
            return create_response(400, {'error': 'lead_id, actual_outcome, and predicted_probability are required'})
        
        # Store feedback
        feedback_handler.store_feedback(lead_id, actual_outcome, predicted_probability)
        
        return create_response(200, {'message': 'Feedback stored successfully'})
        
    except Exception as e:
        logger.error(f"Feedback error: {str(e)}")
        return create_response(500, {'error': 'Feedback storage failed'})

def handle_health_check() -> Dict[str, Any]:
    """Handle health check requests"""
    return create_response(200, {
        'status': 'healthy',
        'service': 'sales-funnel-api',
        'version': '1.0.0'
    })

def create_response(status_code: int, body: Dict[str, Any]) -> Dict[str, Any]:
    """Create API Gateway response"""
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Headers': 'Content-Type',
            'Access-Control-Allow-Methods': 'GET,POST,OPTIONS'
        },
        'body': json.dumps(body)
    }
