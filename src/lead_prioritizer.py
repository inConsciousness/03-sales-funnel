import pandas as pd
import logging
import boto3
import psycopg2
from typing import List, Dict, Any
from config import config

logger = logging.getLogger(__name__)

class LeadPrioritizer:
    def __init__(self):
        self.db_connection = None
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
            logger.info("Database connection established")
        except Exception as e:
            logger.error(f"Database connection failed: {str(e)}")
            raise
    
    def get_prioritized_leads(self, limit: int = 100, priority_level: str = "high") -> List[Dict[str, Any]]:
        """Get prioritized leads from database"""
        try:
            # Define priority thresholds
            if priority_level == "high":
                min_probability = 0.8
            elif priority_level == "medium":
                min_probability = 0.6
            else:  # low
                min_probability = 0.3
            
            # Query prioritized leads
            query = """
                SELECT 
                    lead_id,
                    company_name,
                    contact_name,
                    email,
                    phone,
                    lead_score,
                    deal_value,
                    conversion_probability,
                    sales_stage,
                    industry,
                    region,
                    days_in_funnel,
                    last_contact_date,
                    next_follow_up_date
                FROM processed_leads 
                WHERE conversion_probability >= %s
                ORDER BY conversion_probability DESC, deal_value DESC
                LIMIT %s
            """
            
            cursor = self.db_connection.cursor()
            cursor.execute(query, (min_probability, limit))
            
            # Fetch results
            columns = [desc[0] for desc in cursor.description]
            rows = cursor.fetchall()
            
            # Convert to list of dictionaries
            leads = []
            for row in rows:
                lead_dict = dict(zip(columns, row))
                # Convert datetime objects to strings
                for key, value in lead_dict.items():
                    if hasattr(value, 'isoformat'):
                        lead_dict[key] = value.isoformat()
                leads.append(lead_dict)
            
            cursor.close()
            
            logger.info(f"Retrieved {len(leads)} {priority_level} priority leads")
            return leads
            
        except Exception as e:
            logger.error(f"Failed to get prioritized leads: {str(e)}")
            raise
    
    def get_lead_insights(self, lead_id: str) -> Dict[str, Any]:
        """Get detailed insights for a specific lead"""
        try:
            query = """
                SELECT 
                    l.*,
                    m.lead_count,
                    m.avg_conversion_prob,
                    m.total_deal_value
                FROM processed_leads l
                LEFT JOIN sales_metrics m ON l.industry = m.industry
                WHERE l.lead_id = %s
            """
            
            cursor = self.db_connection.cursor()
            cursor.execute(query, (lead_id,))
            
            columns = [desc[0] for desc in cursor.description]
            row = cursor.fetchone()
            
            if row:
                lead_data = dict(zip(columns, row))
                # Convert datetime objects
                for key, value in lead_data.items():
                    if hasattr(value, 'isoformat'):
                        lead_data[key] = value.isoformat()
                
                # Add insights
                insights = self.calculate_insights(lead_data)
                lead_data['insights'] = insights
                
                cursor.close()
                return lead_data
            else:
                cursor.close()
                return None
                
        except Exception as e:
            logger.error(f"Failed to get lead insights: {str(e)}")
            raise
    
    def calculate_insights(self, lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate insights for a lead"""
        insights = {}
        
        # Conversion probability analysis
        prob = lead_data.get('conversion_probability', 0)
        if prob > 0.9:
            insights['conversion_outlook'] = "Excellent"
        elif prob > 0.7:
            insights['conversion_outlook'] = "Good"
        elif prob > 0.5:
            insights['conversion_outlook'] = "Fair"
        else:
            insights['conversion_outlook'] = "Poor"
        
        # Deal value analysis
        deal_value = lead_data.get('deal_value', 0)
        if deal_value > 100000:
            insights['deal_size'] = "Enterprise"
        elif deal_value > 50000:
            insights['deal_size'] = "Mid-market"
        else:
            insights['deal_size'] = "SMB"
        
        # Funnel stage analysis
        days_in_funnel = lead_data.get('days_in_funnel', 0)
        if days_in_funnel > 90:
            insights['funnel_health'] = "Stale - needs attention"
        elif days_in_funnel > 60:
            insights['funnel_health'] = "Aging - follow up needed"
        else:
            insights['funnel_health'] = "Fresh - good momentum"
        
        # Industry comparison
        industry_avg = lead_data.get('avg_conversion_prob', 0)
        if prob > industry_avg * 1.2:
            insights['industry_performance'] = "Above average"
        elif prob < industry_avg * 0.8:
            insights['industry_performance'] = "Below average"
        else:
            insights['industry_performance'] = "Average"
        
        return insights
    
    def get_funnel_analytics(self) -> Dict[str, Any]:
        """Get overall funnel analytics"""
        try:
            query = """
                SELECT 
                    sales_stage,
                    COUNT(*) as lead_count,
                    AVG(conversion_probability) as avg_probability,
                    SUM(deal_value) as total_value,
                    AVG(days_in_funnel) as avg_days
                FROM processed_leads
                GROUP BY sales_stage
                ORDER BY avg_probability DESC
            """
            
            cursor = self.db_connection.cursor()
            cursor.execute(query)
            
            columns = [desc[0] for desc in cursor.description]
            rows = cursor.fetchall()
            
            funnel_data = []
            for row in rows:
                stage_data = dict(zip(columns, row))
                funnel_data.append(stage_data)
            
            cursor.close()
            
            # Calculate overall metrics
            total_leads = sum(stage['lead_count'] for stage in funnel_data)
            total_value = sum(stage['total_value'] for stage in funnel_data)
            
            return {
                'funnel_stages': funnel_data,
                'total_leads': total_leads,
                'total_pipeline_value': total_value,
                'conversion_rate': self.calculate_overall_conversion_rate()
            }
            
        except Exception as e:
            logger.error(f"Failed to get funnel analytics: {str(e)}")
            raise
    
    def calculate_overall_conversion_rate(self) -> float:
        """Calculate overall conversion rate"""
        try:
            query = """
                SELECT 
                    COUNT(CASE WHEN sales_stage = 'closed' THEN 1 END) as closed_leads,
                    COUNT(*) as total_leads
                FROM processed_leads
            """
            
            cursor = self.db_connection.cursor()
            cursor.execute(query)
            row = cursor.fetchone()
            cursor.close()
            
            if row and row[1] > 0:
                return float(row[0]) / float(row[1])
            else:
                return 0.0
                
        except Exception as e:
            logger.error(f"Failed to calculate conversion rate: {str(e)}")
            return 0.0
