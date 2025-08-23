"""
Health check utilities for the Sales Funnel Analysis Engine.
Monitors system components and provides status information.
"""

import os
import json
import logging
import time
import psutil
from datetime import datetime
from typing import Dict, Any, List, Optional
import boto3
import psycopg2
from config import config
from src.utils import LogUtils

logger = logging.getLogger(__name__)

class HealthChecker:
    """System health monitoring and status checking"""
    
    def __init__(self):
        self.checks = {
            'system': self.check_system_health,
            'database': self.check_database_health,
            'model': self.check_model_health,
            'aws': self.check_aws_health,
            'memory': self.check_memory_health,
            'disk': self.check_disk_health
        }
    
    def check_system_health(self) -> Dict[str, Any]:
        """Check basic system health"""
        try:
            health_info = {
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'uptime': time.time() - psutil.boot_time(),
                'cpu_usage': psutil.cpu_percent(interval=1),
                'load_average': psutil.getloadavg(),
                'python_version': f"{os.sys.version_info.major}.{os.sys.version_info.minor}.{os.sys.version_info.micro}",
                'platform': os.sys.platform
            }
            
            # Check if CPU usage is reasonable
            if health_info['cpu_usage'] > 90:
                health_info['status'] = 'warning'
                health_info['message'] = 'High CPU usage detected'
            
            return health_info
            
        except Exception as e:
            logger.error(f"System health check failed: {str(e)}")
            return {
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def check_memory_health(self) -> Dict[str, Any]:
        """Check memory usage"""
        try:
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            health_info = {
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'memory_total_gb': round(memory.total / (1024**3), 2),
                'memory_used_gb': round(memory.used / (1024**3), 2),
                'memory_available_gb': round(memory.available / (1024**3), 2),
                'memory_percent': memory.percent,
                'swap_total_gb': round(swap.total / (1024**3), 2),
                'swap_used_gb': round(swap.used / (1024**3), 2),
                'swap_percent': swap.percent
            }
            
            # Check memory thresholds
            if memory.percent > 90:
                health_info['status'] = 'critical'
                health_info['message'] = 'Memory usage above 90%'
            elif memory.percent > 80:
                health_info['status'] = 'warning'
                health_info['message'] = 'Memory usage above 80%'
            
            return health_info
            
        except Exception as e:
            logger.error(f"Memory health check failed: {str(e)}")
            return {
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def check_disk_health(self) -> Dict[str, Any]:
        """Check disk usage"""
        try:
            disk_usage = psutil.disk_usage('/')
            
            health_info = {
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'disk_total_gb': round(disk_usage.total / (1024**3), 2),
                'disk_used_gb': round(disk_usage.used / (1024**3), 2),
                'disk_free_gb': round(disk_usage.free / (1024**3), 2),
                'disk_percent': disk_usage.percent
            }
            
            # Check disk thresholds
            if disk_usage.percent > 95:
                health_info['status'] = 'critical'
                health_info['message'] = 'Disk usage above 95%'
            elif disk_usage.percent > 85:
                health_info['status'] = 'warning'
                health_info['message'] = 'Disk usage above 85%'
            
            return health_info
            
        except Exception as e:
            logger.error(f"Disk health check failed: {str(e)}")
            return {
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def check_database_health(self) -> Dict[str, Any]:
        """Check database connectivity and health"""
        try:
            start_time = time.time()
            
            # Test database connection
            conn = psycopg2.connect(
                host=config.db_host,
                port=config.db_port,
                database=config.db_name,
                user=config.db_user,
                password=config.db_password
            )
            
            # Test simple query
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            
            response_time = time.time() - start_time
            
            # Get database info
            cursor.execute("SELECT version()")
            version = cursor.fetchone()[0]
            
            cursor.close()
            conn.close()
            
            health_info = {
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'response_time_ms': round(response_time * 1000, 2),
                'version': version.split(',')[0],
                'host': config.db_host,
                'port': config.db_port,
                'database': config.db_name
            }
            
            # Check response time
            if response_time > 5.0:
                health_info['status'] = 'warning'
                health_info['message'] = 'Slow database response'
            elif response_time > 10.0:
                health_info['status'] = 'critical'
                health_info['message'] = 'Very slow database response'
            
            return health_info
            
        except Exception as e:
            logger.error(f"Database health check failed: {str(e)}")
            return {
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now().isoformat(),
                'host': config.db_host,
                'port': config.db_port,
                'database': config.db_name
            }
    
    def check_model_health(self) -> Dict[str, Any]:
        """Check model availability and health"""
        try:
            model_path = f"{config.model_path}/sales_funnel_model.json"
            
            health_info = {
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'model_path': model_path
            }
            
            # Check if model file exists
            if not os.path.exists(model_path):
                health_info['status'] = 'unhealthy'
                health_info['error'] = 'Model file not found'
                return health_info
            
            # Check model file size
            file_size = os.path.getsize(model_path)
            health_info['model_size_mb'] = round(file_size / (1024**2), 2)
            
            # Check model file age
            file_age = time.time() - os.path.getmtime(model_path)
            health_info['model_age_days'] = round(file_age / (24 * 3600), 1)
            
            # Check if model is too old (more than 30 days)
            if file_age > 30 * 24 * 3600:
                health_info['status'] = 'warning'
                health_info['message'] = 'Model file is older than 30 days'
            
            # Try to load model
            try:
                import xgboost as xgb
                model = xgb.XGBClassifier()
                model.load_model(model_path)
                health_info['model_loaded'] = True
                health_info['feature_count'] = len(model.feature_importances_)
            except Exception as e:
                health_info['status'] = 'unhealthy'
                health_info['error'] = f'Failed to load model: {str(e)}'
            
            return health_info
            
        except Exception as e:
            logger.error(f"Model health check failed: {str(e)}")
            return {
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def check_aws_health(self) -> Dict[str, Any]:
        """Check AWS services health"""
        try:
            health_info = {
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'services': {}
            }
            
            # Check S3
            try:
                s3_client = boto3.client('s3')
                s3_client.head_bucket(Bucket=config.s3_bucket)
                health_info['services']['s3'] = {
                    'status': 'healthy',
                    'bucket': config.s3_bucket
                }
            except Exception as e:
                health_info['services']['s3'] = {
                    'status': 'unhealthy',
                    'error': str(e),
                    'bucket': config.s3_bucket
                }
                health_info['status'] = 'warning'
            
            # Check Lambda (if running in Lambda environment)
            if 'AWS_LAMBDA_FUNCTION_NAME' in os.environ:
                try:
                    lambda_client = boto3.client('lambda')
                    function_name = os.environ['AWS_LAMBDA_FUNCTION_NAME']
                    response = lambda_client.get_function(FunctionName=function_name)
                    
                    health_info['services']['lambda'] = {
                        'status': 'healthy',
                        'function_name': function_name,
                        'runtime': response['Configuration']['Runtime'],
                        'timeout': response['Configuration']['Timeout'],
                        'memory_size': response['Configuration']['MemorySize']
                    }
                except Exception as e:
                    health_info['services']['lambda'] = {
                        'status': 'unhealthy',
                        'error': str(e)
                    }
                    health_info['status'] = 'warning'
            
            return health_info
            
        except Exception as e:
            logger.error(f"AWS health check failed: {str(e)}")
            return {
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def run_all_checks(self) -> Dict[str, Any]:
        """Run all health checks"""
        try:
            results = {}
            overall_status = 'healthy'
            
            for check_name, check_func in self.checks.items():
                try:
                    results[check_name] = check_func()
                    
                    # Update overall status
                    if results[check_name]['status'] == 'critical':
                        overall_status = 'critical'
                    elif results[check_name]['status'] == 'unhealthy' and overall_status == 'healthy':
                        overall_status = 'unhealthy'
                    elif results[check_name]['status'] == 'warning' and overall_status == 'healthy':
                        overall_status = 'warning'
                        
                except Exception as e:
                    results[check_name] = {
                        'status': 'unhealthy',
                        'error': str(e),
                        'timestamp': datetime.now().isoformat()
                    }
                    overall_status = 'unhealthy'
            
            # Compile overall health report
            health_report = {
                'status': overall_status,
                'timestamp': datetime.now().isoformat(),
                'checks': results,
                'summary': {
                    'total_checks': len(results),
                    'healthy_checks': sum(1 for r in results.values() if r['status'] == 'healthy'),
                    'warning_checks': sum(1 for r in results.values() if r['status'] == 'warning'),
                    'unhealthy_checks': sum(1 for r in results.values() if r['status'] in ['unhealthy', 'critical'])
                }
            }
            
            return health_report
            
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}")
            return {
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def get_health_summary(self) -> Dict[str, Any]:
        """Get a simplified health summary"""
        try:
            full_report = self.run_all_checks()
            
            summary = {
                'status': full_report['status'],
                'timestamp': full_report['timestamp'],
                'message': self._get_status_message(full_report['status']),
                'critical_issues': [],
                'warnings': []
            }
            
            # Collect issues
            for check_name, check_result in full_report['checks'].items():
                if check_result['status'] == 'critical':
                    summary['critical_issues'].append({
                        'component': check_name,
                        'message': check_result.get('message', check_result.get('error', 'Unknown issue'))
                    })
                elif check_result['status'] == 'warning':
                    summary['warnings'].append({
                        'component': check_name,
                        'message': check_result.get('message', check_result.get('error', 'Unknown issue'))
                    })
            
            return summary
            
        except Exception as e:
            logger.error(f"Failed to get health summary: {str(e)}")
            return {
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def _get_status_message(self, status: str) -> str:
        """Get human-readable status message"""
        messages = {
            'healthy': 'All systems operational',
            'warning': 'Some systems showing warnings',
            'unhealthy': 'Some systems are unhealthy',
            'critical': 'Critical system issues detected'
        }
        return messages.get(status, 'Unknown status')

def create_health_response(health_data: Dict[str, Any]) -> Dict[str, Any]:
    """Create standardized health check response"""
    return {
        'statusCode': 200 if health_data['status'] in ['healthy', 'warning'] else 503,
        'headers': {
            'Content-Type': 'application/json',
            'Cache-Control': 'no-cache'
        },
        'body': json.dumps(health_data, indent=2)
    }

def handle_health_check() -> Dict[str, Any]:
    """Handle health check request"""
    try:
        checker = HealthChecker()
        health_data = checker.get_health_summary()
        return create_health_response(health_data)
        
    except Exception as e:
        logger.error(f"Health check handler failed: {str(e)}")
        error_response = {
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }
        return create_health_response(error_response)

if __name__ == "__main__":
    # Setup logging
    LogUtils.setup_logging()
    
    # Run health check
    checker = HealthChecker()
    report = checker.run_all_checks()
    
    print(json.dumps(report, indent=2))
