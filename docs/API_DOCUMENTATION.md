# Sales Funnel Analysis API Documentation

## Overview

The Sales Funnel Analysis API provides predictive analytics for lead conversion probability and intelligent lead prioritization. The API is built on AWS Lambda with API Gateway and provides real-time predictions and insights.

## Base URL

```
https://api.example.com/v1
```

## Authentication

All API requests require authentication using AWS IAM or API keys.

### Headers

```
Authorization: Bearer <your-api-key>
Content-Type: application/json
```

## Endpoints

### 1. Prediction Endpoint

**POST** `/predict`

Predicts the conversion probability for a lead.

#### Request Body

```json
{
  "lead_data": {
    "lead_id": "string",
    "lead_score": "number (0-100)",
    "company_size": "number",
    "deal_value": "number",
    "days_in_funnel": "number",
    "interaction_count": "number",
    "email_open_rate": "number (0-1)",
    "website_visits": "number",
    "lead_source": "string (website|email|social|referral)",
    "industry": "string (technology|healthcare|finance|retail|manufacturing)",
    "region": "string (north|south|east|west|central)",
    "sales_stage": "string (prospect|qualified|proposal|negotiation|closed)"
  }
}
```

#### Response

```json
{
  "prediction": {
    "conversion_probability": 0.85,
    "priority_level": "high",
    "confidence_score": 0.92,
    "key_factors": [
      {
        "feature": "lead_score",
        "importance": 0.25
      },
      {
        "feature": "deal_value",
        "importance": 0.20
      }
    ],
    "recommended_actions": [
      "Immediate follow-up within 24 hours",
      "Schedule demo or meeting",
      "Prepare detailed proposal"
    ]
  },
  "lead_id": "lead_001",
  "conversion_probability": 0.85,
  "priority_level": "high"
}
```

#### Example

```bash
curl -X POST https://api.example.com/v1/predict \
  -H "Authorization: Bearer your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "lead_data": {
      "lead_id": "lead_001",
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
  }'
```

### 2. Lead Prioritization Endpoint

**GET** `/leads/priority`

Retrieves prioritized leads based on conversion probability.

#### Query Parameters

- `limit` (optional): Number of leads to return (default: 100, max: 1000)
- `priority_level` (optional): Filter by priority level (high|medium|low, default: high)

#### Response

```json
{
  "leads": [
    {
      "lead_id": "lead_001",
      "company_name": "Tech Corp",
      "contact_name": "John Doe",
      "email": "john@techcorp.com",
      "phone": "+1-555-0123",
      "lead_score": 85,
      "deal_value": 75000,
      "conversion_probability": 0.85,
      "sales_stage": "qualified",
      "industry": "technology",
      "region": "north",
      "days_in_funnel": 15,
      "last_contact_date": "2023-12-01T10:00:00Z",
      "next_follow_up_date": "2023-12-03T14:00:00Z"
    }
  ],
  "count": 1,
  "priority_level": "high"
}
```

#### Example

```bash
curl -X GET "https://api.example.com/v1/leads/priority?limit=50&priority_level=high" \
  -H "Authorization: Bearer your-api-key"
```

### 3. Feedback Endpoint

**POST** `/feedback`

Submit feedback on prediction accuracy for model improvement.

#### Request Body

```json
{
  "lead_id": "string",
  "actual_outcome": "boolean",
  "predicted_probability": "number (0-1)"
}
```

#### Response

```json
{
  "message": "Feedback stored successfully"
}
```

#### Example

```bash
curl -X POST https://api.example.com/v1/feedback \
  -H "Authorization: Bearer your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "lead_id": "lead_001",
    "actual_outcome": true,
    "predicted_probability": 0.85
  }'
```

### 4. Health Check Endpoint

**GET** `/health`

Check the health status of the API.

#### Response

```json
{
  "status": "healthy",
  "service": "sales-funnel-api",
  "version": "1.0.0",
  "timestamp": "2023-12-01T10:00:00Z"
}
```

#### Example

```bash
curl -X GET https://api.example.com/v1/health
```

### 5. Metrics Endpoint

**GET** `/metrics`

Retrieve Prometheus metrics for monitoring.

#### Response

```
# HELP http_requests_total Total HTTP requests
# TYPE http_requests_total counter
http_requests_total{method="POST",endpoint="/predict",status="200"} 1250

# HELP model_predictions_total Total model predictions
# TYPE model_predictions_total counter
model_predictions_total 1250

# HELP sales_funnel_model_accuracy Model accuracy score
# TYPE sales_funnel_model_accuracy gauge
sales_funnel_model_accuracy 0.85
```

#### Example

```bash
curl -X GET https://api.example.com/v1/metrics
```

## Error Responses

### Standard Error Format

```json
{
  "error": "Error message description",
  "code": "ERROR_CODE",
  "timestamp": "2023-12-01T10:00:00Z"
}
```

### Common Error Codes

- `400` - Bad Request: Invalid input data
- `401` - Unauthorized: Invalid or missing authentication
- `403` - Forbidden: Insufficient permissions
- `404` - Not Found: Endpoint not found
- `422` - Unprocessable Entity: Validation errors
- `500` - Internal Server Error: Server-side error
- `503` - Service Unavailable: Service temporarily unavailable

### Example Error Response

```json
{
  "error": "lead_data is required",
  "code": "MISSING_REQUIRED_FIELD",
  "timestamp": "2023-12-01T10:00:00Z"
}
```

## Rate Limiting

- **Standard Plan**: 1000 requests per hour
- **Premium Plan**: 10000 requests per hour
- **Enterprise Plan**: Custom limits

Rate limit headers are included in responses:

```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1640995200
```

## Data Models

### Lead Data Model

```json
{
  "lead_id": "string (required)",
  "lead_score": "number (0-100, required)",
  "company_size": "number (required)",
  "deal_value": "number (required)",
  "days_in_funnel": "number (required)",
  "interaction_count": "number (required)",
  "email_open_rate": "number (0-1, required)",
  "website_visits": "number (required)",
  "lead_source": "string (required)",
  "industry": "string (required)",
  "region": "string (required)",
  "sales_stage": "string (required)"
}
```

### Prediction Response Model

```json
{
  "conversion_probability": "number (0-1)",
  "priority_level": "string (high|medium|low)",
  "confidence_score": "number (0-1)",
  "key_factors": [
    {
      "feature": "string",
      "importance": "number (0-1)"
    }
  ],
  "recommended_actions": ["string"]
}
```

## SDK Examples

### Python SDK

```python
import requests

class SalesFunnelAPI:
    def __init__(self, api_key, base_url="https://api.example.com/v1"):
        self.api_key = api_key
        self.base_url = base_url
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
    
    def predict(self, lead_data):
        response = requests.post(
            f"{self.base_url}/predict",
            headers=self.headers,
            json={"lead_data": lead_data}
        )
        return response.json()
    
    def get_prioritized_leads(self, limit=100, priority_level="high"):
        params = {"limit": limit, "priority_level": priority_level}
        response = requests.get(
            f"{self.base_url}/leads/priority",
            headers=self.headers,
            params=params
        )
        return response.json()

# Usage
api = SalesFunnelAPI("your-api-key")
prediction = api.predict(lead_data)
leads = api.get_prioritized_leads(limit=50)
```

### JavaScript SDK

```javascript
class SalesFunnelAPI {
    constructor(apiKey, baseUrl = 'https://api.example.com/v1') {
        this.apiKey = apiKey;
        this.baseUrl = baseUrl;
        this.headers = {
            'Authorization': `Bearer ${apiKey}`,
            'Content-Type': 'application/json'
        };
    }
    
    async predict(leadData) {
        const response = await fetch(`${this.baseUrl}/predict`, {
            method: 'POST',
            headers: this.headers,
            body: JSON.stringify({ lead_data: leadData })
        });
        return response.json();
    }
    
    async getPrioritizedLeads(limit = 100, priorityLevel = 'high') {
        const params = new URLSearchParams({
            limit: limit,
            priority_level: priorityLevel
        });
        const response = await fetch(`${this.baseUrl}/leads/priority?${params}`, {
            headers: this.headers
        });
        return response.json();
    }
}

// Usage
const api = new SalesFunnelAPI('your-api-key');
const prediction = await api.predict(leadData);
const leads = await api.getPrioritizedLeads(50);
```

## Webhooks

The API supports webhooks for real-time notifications when predictions are made or leads are prioritized.

### Webhook Configuration

```json
{
  "webhook_url": "https://your-app.com/webhook",
  "events": ["prediction.created", "lead.prioritized"],
  "secret": "webhook-secret-key"
}
```

### Webhook Payload

```json
{
  "event": "prediction.created",
  "timestamp": "2023-12-01T10:00:00Z",
  "data": {
    "lead_id": "lead_001",
    "conversion_probability": 0.85,
    "priority_level": "high"
  }
}
```

## Support

For API support and questions:

- **Email**: api-support@example.com
- **Documentation**: https://docs.example.com
- **Status Page**: https://status.example.com
- **GitHub**: https://github.com/example/sales-funnel-api

## Changelog

### v1.0.0 (2023-12-01)
- Initial release
- Prediction endpoint
- Lead prioritization endpoint
- Feedback endpoint
- Health check endpoint
- Metrics endpoint
