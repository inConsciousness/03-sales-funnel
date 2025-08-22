-- Sales Funnel Analysis Database Schema
-- PostgreSQL Database Schema

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Leads table - Raw lead data from CRM
CREATE TABLE leads (
    lead_id VARCHAR(50) PRIMARY KEY,
    company_name VARCHAR(255) NOT NULL,
    contact_name VARCHAR(255),
    email VARCHAR(255),
    phone VARCHAR(50),
    lead_score INTEGER CHECK (lead_score >= 0 AND lead_score <= 100),
    company_size INTEGER,
    deal_value DECIMAL(15,2),
    days_in_funnel INTEGER,
    interaction_count INTEGER DEFAULT 0,
    email_open_rate DECIMAL(3,2) CHECK (email_open_rate >= 0 AND email_open_rate <= 1),
    website_visits INTEGER DEFAULT 0,
    lead_source VARCHAR(50),
    industry VARCHAR(100),
    region VARCHAR(50),
    sales_stage VARCHAR(50),
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_contact_date TIMESTAMP,
    next_follow_up_date TIMESTAMP
);

-- Processed leads table - Enhanced with ML predictions
CREATE TABLE processed_leads (
    lead_id VARCHAR(50) PRIMARY KEY,
    company_name VARCHAR(255) NOT NULL,
    contact_name VARCHAR(255),
    email VARCHAR(255),
    phone VARCHAR(50),
    lead_score INTEGER,
    company_size INTEGER,
    deal_value DECIMAL(15,2),
    days_in_funnel INTEGER,
    interaction_count INTEGER,
    email_open_rate DECIMAL(3,2),
    website_visits INTEGER,
    lead_source VARCHAR(50),
    industry VARCHAR(100),
    region VARCHAR(50),
    sales_stage VARCHAR(50),
    conversion_probability DECIMAL(3,2) CHECK (conversion_probability >= 0 AND conversion_probability <= 1),
    priority_level VARCHAR(20) CHECK (priority_level IN ('high', 'medium', 'low')),
    confidence_score DECIMAL(3,2),
    key_factors JSONB,
    recommended_actions JSONB,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_contact_date TIMESTAMP,
    next_follow_up_date TIMESTAMP,
    FOREIGN KEY (lead_id) REFERENCES leads(lead_id) ON DELETE CASCADE
);

-- Sales metrics table - Aggregated metrics by industry/stage
CREATE TABLE sales_metrics (
    id SERIAL PRIMARY KEY,
    industry VARCHAR(100),
    sales_stage VARCHAR(50),
    lead_count INTEGER DEFAULT 0,
    avg_conversion_prob DECIMAL(3,2),
    total_deal_value DECIMAL(15,2),
    avg_days_in_funnel INTEGER,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(industry, sales_stage)
);

-- Prediction feedback table - For model improvement
CREATE TABLE prediction_feedback (
    id SERIAL PRIMARY KEY,
    lead_id VARCHAR(50) NOT NULL,
    actual_outcome BOOLEAN NOT NULL,
    predicted_probability DECIMAL(3,2) NOT NULL CHECK (predicted_probability >= 0 AND predicted_probability <= 1),
    prediction_error DECIMAL(3,2) NOT NULL,
    feedback_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    feedback_source VARCHAR(50) DEFAULT 'api',
    notes TEXT,
    FOREIGN KEY (lead_id) REFERENCES leads(lead_id) ON DELETE CASCADE
);

-- Model versions table - Track model deployments
CREATE TABLE model_versions (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(100) NOT NULL,
    version VARCHAR(20) NOT NULL,
    model_path VARCHAR(500) NOT NULL,
    performance_metrics JSONB,
    training_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    deployment_date TIMESTAMP,
    is_active BOOLEAN DEFAULT FALSE,
    created_by VARCHAR(100),
    notes TEXT
);

-- API usage logs table - Track API usage
CREATE TABLE api_usage_logs (
    id SERIAL PRIMARY KEY,
    endpoint VARCHAR(100) NOT NULL,
    method VARCHAR(10) NOT NULL,
    lead_id VARCHAR(50),
    request_data JSONB,
    response_data JSONB,
    status_code INTEGER,
    response_time_ms INTEGER,
    user_agent TEXT,
    ip_address INET,
    request_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (lead_id) REFERENCES leads(lead_id) ON DELETE SET NULL
);

-- Alerts table - System alerts and notifications
CREATE TABLE alerts (
    id SERIAL PRIMARY KEY,
    alert_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) CHECK (severity IN ('low', 'medium', 'high', 'critical')),
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    alert_data JSONB,
    is_resolved BOOLEAN DEFAULT FALSE,
    resolved_date TIMESTAMP,
    resolved_by VARCHAR(100),
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better performance
CREATE INDEX idx_leads_industry ON leads(industry);
CREATE INDEX idx_leads_sales_stage ON leads(sales_stage);
CREATE INDEX idx_leads_created_date ON leads(created_date);
CREATE INDEX idx_leads_lead_score ON leads(lead_score);

CREATE INDEX idx_processed_leads_conversion_prob ON processed_leads(conversion_probability);
CREATE INDEX idx_processed_leads_priority_level ON processed_leads(priority_level);
CREATE INDEX idx_processed_leads_industry ON processed_leads(industry);
CREATE INDEX idx_processed_leads_sales_stage ON processed_leads(sales_stage);

CREATE INDEX idx_prediction_feedback_lead_id ON prediction_feedback(lead_id);
CREATE INDEX idx_prediction_feedback_date ON prediction_feedback(feedback_date);
CREATE INDEX idx_prediction_feedback_error ON prediction_feedback(prediction_error);

CREATE INDEX idx_api_usage_logs_endpoint ON api_usage_logs(endpoint);
CREATE INDEX idx_api_usage_logs_date ON api_usage_logs(request_date);
CREATE INDEX idx_api_usage_logs_lead_id ON api_usage_logs(lead_id);

CREATE INDEX idx_alerts_type ON alerts(alert_type);
CREATE INDEX idx_alerts_severity ON alerts(severity);
CREATE INDEX idx_alerts_resolved ON alerts(is_resolved);

-- Create views for common queries
CREATE VIEW high_priority_leads AS
SELECT 
    pl.*,
    l.company_name,
    l.contact_name,
    l.email,
    l.phone
FROM processed_leads pl
JOIN leads l ON pl.lead_id = l.lead_id
WHERE pl.priority_level = 'high'
AND pl.conversion_probability >= 0.8
ORDER BY pl.conversion_probability DESC, pl.deal_value DESC;

CREATE VIEW funnel_analytics AS
SELECT 
    sales_stage,
    COUNT(*) as lead_count,
    AVG(conversion_probability) as avg_conversion_prob,
    SUM(deal_value) as total_deal_value,
    AVG(days_in_funnel) as avg_days_in_funnel
FROM processed_leads
GROUP BY sales_stage
ORDER BY avg_conversion_prob DESC;

CREATE VIEW model_performance AS
SELECT 
    DATE(feedback_date) as date,
    COUNT(*) as feedback_count,
    AVG(prediction_error) as avg_error,
    AVG(CASE WHEN actual_outcome = true THEN 1 ELSE 0 END) as actual_conversion_rate
FROM prediction_feedback
WHERE feedback_date >= CURRENT_DATE - INTERVAL '90 days'
GROUP BY DATE(feedback_date)
ORDER BY date DESC;

-- Create functions for common operations
CREATE OR REPLACE FUNCTION update_lead_priority()
RETURNS TRIGGER AS $$
BEGIN
    -- Update priority level based on conversion probability
    IF NEW.conversion_probability >= 0.8 THEN
        NEW.priority_level := 'high';
    ELSIF NEW.conversion_probability >= 0.6 THEN
        NEW.priority_level := 'medium';
    ELSE
        NEW.priority_level := 'low';
    END IF;
    
    -- Update confidence score
    IF NEW.conversion_probability > 0.9 OR NEW.conversion_probability < 0.1 THEN
        NEW.confidence_score := 0.95;
    ELSIF NEW.conversion_probability > 0.8 OR NEW.conversion_probability < 0.2 THEN
        NEW.confidence_score := 0.85;
    ELSE
        NEW.confidence_score := 0.75;
    END IF;
    
    NEW.updated_date := CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger for automatic priority updates
CREATE TRIGGER trigger_update_priority
    BEFORE INSERT OR UPDATE ON processed_leads
    FOR EACH ROW
    EXECUTE FUNCTION update_lead_priority();

-- Function to calculate prediction error
CREATE OR REPLACE FUNCTION calculate_prediction_error(
    p_actual_outcome BOOLEAN,
    p_predicted_probability DECIMAL
)
RETURNS DECIMAL AS $$
BEGIN
    RETURN ABS(p_actual_outcome::INTEGER - p_predicted_probability);
END;
$$ LANGUAGE plpgsql;

-- Function to get lead insights
CREATE OR REPLACE FUNCTION get_lead_insights(p_lead_id VARCHAR)
RETURNS JSON AS $$
DECLARE
    lead_data JSON;
    insights JSON;
BEGIN
    -- Get lead data
    SELECT json_build_object(
        'lead_id', pl.lead_id,
        'conversion_probability', pl.conversion_probability,
        'priority_level', pl.priority_level,
        'deal_value', pl.deal_value,
        'days_in_funnel', pl.days_in_funnel,
        'industry', pl.industry,
        'avg_conversion_prob', sm.avg_conversion_prob
    ) INTO lead_data
    FROM processed_leads pl
    LEFT JOIN sales_metrics sm ON pl.industry = sm.industry
    WHERE pl.lead_id = p_lead_id;
    
    -- Calculate insights
    SELECT json_build_object(
        'conversion_outlook', 
        CASE 
            WHEN (lead_data->>'conversion_probability')::DECIMAL > 0.9 THEN 'Excellent'
            WHEN (lead_data->>'conversion_probability')::DECIMAL > 0.7 THEN 'Good'
            WHEN (lead_data->>'conversion_probability')::DECIMAL > 0.5 THEN 'Fair'
            ELSE 'Poor'
        END,
        'deal_size',
        CASE 
            WHEN (lead_data->>'deal_value')::DECIMAL > 100000 THEN 'Enterprise'
            WHEN (lead_data->>'deal_value')::DECIMAL > 50000 THEN 'Mid-market'
            ELSE 'SMB'
        END,
        'funnel_health',
        CASE 
            WHEN (lead_data->>'days_in_funnel')::INTEGER > 90 THEN 'Stale - needs attention'
            WHEN (lead_data->>'days_in_funnel')::INTEGER > 60 THEN 'Aging - follow up needed'
            ELSE 'Fresh - good momentum'
        END
    ) INTO insights;
    
    RETURN json_build_object(
        'lead_data', lead_data,
        'insights', insights
    );
END;
$$ LANGUAGE plpgsql;

-- Insert sample data for testing
INSERT INTO leads (lead_id, company_name, contact_name, email, lead_score, company_size, deal_value, days_in_funnel, interaction_count, email_open_rate, website_visits, lead_source, industry, region, sales_stage) VALUES
('lead_001', 'Tech Corp', 'John Doe', 'john@techcorp.com', 85, 500, 75000, 15, 8, 0.75, 12, 'website', 'technology', 'north', 'qualified'),
('lead_002', 'Health Inc', 'Jane Smith', 'jane@healthinc.com', 72, 200, 45000, 25, 6, 0.60, 8, 'email', 'healthcare', 'south', 'proposal'),
('lead_003', 'Finance Ltd', 'Bob Johnson', 'bob@financeltd.com', 95, 1000, 150000, 8, 12, 0.90, 20, 'referral', 'finance', 'east', 'negotiation');

-- Insert sample processed leads
INSERT INTO processed_leads (lead_id, company_name, contact_name, email, lead_score, company_size, deal_value, days_in_funnel, interaction_count, email_open_rate, website_visits, lead_source, industry, region, sales_stage, conversion_probability, key_factors, recommended_actions) VALUES
('lead_001', 'Tech Corp', 'John Doe', 'john@techcorp.com', 85, 500, 75000, 15, 8, 0.75, 12, 'website', 'technology', 'north', 'qualified', 0.85, '[{"feature": "lead_score", "importance": 0.25}]', '["Immediate follow-up", "Schedule demo"]'),
('lead_002', 'Health Inc', 'Jane Smith', 'jane@healthinc.com', 72, 200, 45000, 25, 6, 0.60, 8, 'email', 'healthcare', 'south', 'proposal', 0.65, '[{"feature": "deal_value", "importance": 0.20}]', '["Follow-up within 48 hours", "Send case studies"]'),
('lead_003', 'Finance Ltd', 'Bob Johnson', 'bob@financeltd.com', 95, 1000, 150000, 8, 12, 0.90, 20, 'referral', 'finance', 'east', 'negotiation', 0.92, '[{"feature": "lead_score", "importance": 0.30}]', '["Prepare proposal", "Schedule meeting"]');

-- Insert sample sales metrics
INSERT INTO sales_metrics (industry, sales_stage, lead_count, avg_conversion_prob, total_deal_value, avg_days_in_funnel) VALUES
('technology', 'qualified', 150, 0.75, 5000000, 20),
('healthcare', 'proposal', 80, 0.65, 2500000, 30),
('finance', 'negotiation', 45, 0.85, 8000000, 15);
