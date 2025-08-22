import time
import psutil
import logging
from prometheus_client import start_http_server, Counter, Histogram, Gauge, Summary
from src.predictor import SalesFunnelPredictor
from src.lead_prioritizer import LeadPrioritizer
from config import config

# Configure logging
logging.basicConfig(level=getattr(logging, config.log_level))
logger = logging.getLogger(__name__)

# Define Prometheus metrics
# API Metrics
http_requests_total = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint', 'status'])
http_request_duration_seconds = Histogram('http_request_duration_seconds', 'HTTP request duration', ['method', 'endpoint'])

# Model Metrics
model_predictions_total = Counter('model_predictions_total', 'Total model predictions')
model_prediction_duration_seconds = Histogram('model_prediction_duration_seconds', 'Model prediction duration')
model_accuracy = Gauge('sales_funnel_model_accuracy', 'Model accuracy score')
model_prediction_error = Gauge('sales_funnel_prediction_error', 'Average prediction error')

# Business Metrics
conversion_rate = Gauge('sales_funnel_conversion_rate', 'Overall conversion rate')
pipeline_value = Gauge('sales_funnel_pipeline_value', 'Total pipeline value')
lead_count = Gauge('sales_funnel_lead_count', 'Total number of leads')

# Infrastructure Metrics
memory_usage_bytes = Gauge('sales_funnel_memory_usage_bytes', 'Memory usage in bytes')
cpu_usage_percent = Gauge('sales_funnel_cpu_usage_percent', 'CPU usage percentage')
database_connections = Gauge('sales_funnel_database_connections', 'Active database connections')

# ETL Metrics
etl_job_status = Gauge('sales_funnel_etl_job_status', 'ETL job status (1=running, 0=failed)')
etl_records_processed = Counter('sales_funnel_etl_records_processed', 'Total records processed by ETL')

class MetricsCollector:
    def __init__(self):
        self.predictor = SalesFunnelPredictor()
        self.prioritizer = LeadPrioritizer()
        
    def collect_system_metrics(self):
        """Collect system-level metrics"""
        try:
            # Memory usage
            memory = psutil.virtual_memory()
            memory_usage_bytes.set(memory.used)
            
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_usage_percent.set(cpu_percent)
            
            logger.debug(f"System metrics collected - Memory: {memory.used}, CPU: {cpu_percent}%")
            
        except Exception as e:
            logger.error(f"Failed to collect system metrics: {str(e)}")
    
    def collect_business_metrics(self):
        """Collect business metrics from database"""
        try:
            # Get funnel analytics
            analytics = self.prioritizer.get_funnel_analytics()
            
            if analytics:
                # Set conversion rate
                conversion_rate.set(analytics.get('conversion_rate', 0))
                
                # Set pipeline value
                pipeline_value.set(analytics.get('total_pipeline_value', 0))
                
                # Set lead count
                lead_count.set(analytics.get('total_leads', 0))
                
            logger.debug("Business metrics collected")
            
        except Exception as e:
            logger.error(f"Failed to collect business metrics: {str(e)}")
    
    def collect_model_metrics(self):
        """Collect model performance metrics"""
        try:
            # Get feedback analytics
            from src.feedback_handler import FeedbackHandler
            feedback_handler = FeedbackHandler()
            analytics = feedback_handler.get_feedback_analytics(7)  # Last 7 days
            
            if analytics:
                # Set model accuracy
                model_accuracy.set(analytics.get('accuracy', 0))
                
                # Set prediction error
                model_prediction_error.set(analytics.get('avg_error', 0))
                
            logger.debug("Model metrics collected")
            
        except Exception as e:
            logger.error(f"Failed to collect model metrics: {str(e)}")
    
    def collect_database_metrics(self):
        """Collect database metrics"""
        try:
            # Check database connection
            if self.prioritizer.db_connection:
                # Get connection status
                cursor = self.prioritizer.db_connection.cursor()
                cursor.execute("SELECT 1")
                cursor.fetchone()
                cursor.close()
                
                database_connections.set(1)
                logger.debug("Database connection healthy")
            else:
                database_connections.set(0)
                logger.warning("Database connection lost")
                
        except Exception as e:
            database_connections.set(0)
            logger.error(f"Database metrics collection failed: {str(e)}")
    
    def collect_all_metrics(self):
        """Collect all metrics"""
        try:
            self.collect_system_metrics()
            self.collect_business_metrics()
            self.collect_model_metrics()
            self.collect_database_metrics()
            
            logger.info("All metrics collected successfully")
            
        except Exception as e:
            logger.error(f"Metrics collection failed: {str(e)}")

def start_metrics_server(port=8000):
    """Start the Prometheus metrics server"""
    try:
        start_http_server(port)
        logger.info(f"Metrics server started on port {port}")
        
        # Initialize metrics collector
        collector = MetricsCollector()
        
        # Collect metrics periodically
        while True:
            collector.collect_all_metrics()
            time.sleep(15)  # Collect every 15 seconds
            
    except Exception as e:
        logger.error(f"Failed to start metrics server: {str(e)}")

if __name__ == "__main__":
    start_metrics_server()
