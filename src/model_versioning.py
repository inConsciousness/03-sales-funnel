"""
Model versioning utilities for the Sales Funnel Analysis Engine.
Manages model versions, tracks performance, and handles model deployment.
"""

import os
import json
import logging
import shutil
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
import xgboost as xgb
from config import config
from src.utils import LogUtils

logger = logging.getLogger(__name__)

class ModelVersionManager:
    """Manage model versions and track performance"""
    
    def __init__(self, model_dir: str = None):
        self.model_dir = model_dir or config.model_path
        self.version_file = os.path.join(self.model_dir, "model_versions.json")
        self.ensure_model_directory()
        self.load_version_history()
    
    def ensure_model_directory(self) -> None:
        """Ensure model directory exists"""
        os.makedirs(self.model_dir, exist_ok=True)
    
    def load_version_history(self) -> None:
        """Load model version history"""
        try:
            if os.path.exists(self.version_file):
                with open(self.version_file, 'r') as f:
                    self.version_history = json.load(f)
            else:
                self.version_history = {
                    'versions': [],
                    'current_version': None,
                    'last_updated': None
                }
                self.save_version_history()
        except Exception as e:
            logger.error(f"Failed to load version history: {str(e)}")
            self.version_history = {
                'versions': [],
                'current_version': None,
                'last_updated': None
            }
    
    def save_version_history(self) -> None:
        """Save version history to file"""
        try:
            self.version_history['last_updated'] = datetime.now().isoformat()
            with open(self.version_file, 'w') as f:
                json.dump(self.version_history, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save version history: {str(e)}")
            raise
    
    def create_version(self, model: xgb.XGBClassifier, 
                      performance_metrics: Dict[str, float],
                      training_config: Dict[str, Any],
                      data_info: Dict[str, Any]) -> str:
        """Create a new model version"""
        try:
            # Generate version ID
            version_id = self._generate_version_id()
            timestamp = datetime.now().isoformat()
            
            # Create version directory
            version_dir = os.path.join(self.model_dir, version_id)
            os.makedirs(version_dir, exist_ok=True)
            
            # Save model
            model_path = os.path.join(version_dir, "model.json")
            model.save_model(model_path)
            
            # Save version metadata
            version_metadata = {
                'version_id': version_id,
                'created_at': timestamp,
                'model_path': model_path,
                'performance_metrics': performance_metrics,
                'training_config': training_config,
                'data_info': data_info,
                'feature_importance': self._extract_feature_importance(model),
                'model_size_mb': round(os.path.getsize(model_path) / (1024**2), 2)
            }
            
            metadata_path = os.path.join(version_dir, "metadata.json")
            with open(metadata_path, 'w') as f:
                json.dump(version_metadata, f, indent=2)
            
            # Update version history
            self.version_history['versions'].append(version_metadata)
            self.version_history['current_version'] = version_id
            self.save_version_history()
            
            logger.info(f"Created new model version: {version_id}")
            return version_id
            
        except Exception as e:
            logger.error(f"Failed to create model version: {str(e)}")
            raise
    
    def _generate_version_id(self) -> str:
        """Generate unique version ID"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"v{timestamp}"
    
    def _extract_feature_importance(self, model: xgb.XGBClassifier) -> Dict[str, float]:
        """Extract feature importance from model"""
        try:
            importance_scores = model.feature_importances_
            # Assuming feature names are available or using generic names
            feature_names = [f"feature_{i}" for i in range(len(importance_scores))]
            return dict(zip(feature_names, importance_scores.tolist()))
        except Exception as e:
            logger.warning(f"Failed to extract feature importance: {str(e)}")
            return {}
    
    def get_current_version(self) -> Optional[Dict[str, Any]]:
        """Get current model version"""
        current_id = self.version_history.get('current_version')
        if current_id:
            return self.get_version(current_id)
        return None
    
    def get_version(self, version_id: str) -> Optional[Dict[str, Any]]:
        """Get specific model version"""
        for version in self.version_history['versions']:
            if version['version_id'] == version_id:
                return version
        return None
    
    def list_versions(self) -> List[Dict[str, Any]]:
        """List all model versions"""
        return self.version_history['versions']
    
    def load_model_version(self, version_id: str) -> Optional[xgb.XGBClassifier]:
        """Load specific model version"""
        try:
            version = self.get_version(version_id)
            if not version:
                logger.error(f"Version {version_id} not found")
                return None
            
            model_path = version['model_path']
            if not os.path.exists(model_path):
                logger.error(f"Model file not found: {model_path}")
                return None
            
            model = xgb.XGBClassifier()
            model.load_model(model_path)
            logger.info(f"Loaded model version: {version_id}")
            return model
            
        except Exception as e:
            logger.error(f"Failed to load model version {version_id}: {str(e)}")
            return None
    
    def deploy_version(self, version_id: str) -> bool:
        """Deploy a specific version as current"""
        try:
            version = self.get_version(version_id)
            if not version:
                logger.error(f"Version {version_id} not found")
                return False
            
            # Update current version
            self.version_history['current_version'] = version_id
            self.save_version_history()
            
            # Create symlink or copy to current model location
            current_model_path = os.path.join(self.model_dir, "sales_funnel_model.json")
            if os.path.exists(current_model_path):
                os.remove(current_model_path)
            
            shutil.copy2(version['model_path'], current_model_path)
            
            logger.info(f"Deployed model version: {version_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to deploy version {version_id}: {str(e)}")
            return False
    
    def compare_versions(self, version1_id: str, version2_id: str) -> Dict[str, Any]:
        """Compare two model versions"""
        try:
            v1 = self.get_version(version1_id)
            v2 = self.get_version(version2_id)
            
            if not v1 or not v2:
                return {'error': 'One or both versions not found'}
            
            comparison = {
                'version1': v1['version_id'],
                'version2': v2['version_id'],
                'performance_comparison': {},
                'training_config_diff': {},
                'data_info_diff': {}
            }
            
            # Compare performance metrics
            metrics1 = v1['performance_metrics']
            metrics2 = v2['performance_metrics']
            
            for metric in set(metrics1.keys()) | set(metrics2.keys()):
                val1 = metrics1.get(metric, 0)
                val2 = metrics2.get(metric, 0)
                diff = val2 - val1
                comparison['performance_comparison'][metric] = {
                    'version1': val1,
                    'version2': val2,
                    'difference': diff,
                    'improvement': diff > 0
                }
            
            # Compare training configs
            config1 = v1['training_config']
            config2 = v2['training_config']
            
            for param in set(config1.keys()) | set(config2.keys()):
                val1 = config1.get(param)
                val2 = config2.get(param)
                if val1 != val2:
                    comparison['training_config_diff'][param] = {
                        'version1': val1,
                        'version2': val2
                    }
            
            return comparison
            
        except Exception as e:
            logger.error(f"Failed to compare versions: {str(e)}")
            return {'error': str(e)}
    
    def get_best_version(self, metric: str = 'roc_auc') -> Optional[Dict[str, Any]]:
        """Get the best performing version based on a metric"""
        try:
            if not self.version_history['versions']:
                return None
            
            best_version = max(
                self.version_history['versions'],
                key=lambda v: v['performance_metrics'].get(metric, 0)
            )
            
            return best_version
            
        except Exception as e:
            logger.error(f"Failed to get best version: {str(e)}")
            return None
    
    def cleanup_old_versions(self, keep_count: int = 5) -> List[str]:
        """Clean up old model versions, keeping only the most recent ones"""
        try:
            if len(self.version_history['versions']) <= keep_count:
                return []
            
            # Sort versions by creation date
            sorted_versions = sorted(
                self.version_history['versions'],
                key=lambda v: v['created_at'],
                reverse=True
            )
            
            # Keep the most recent versions
            versions_to_keep = sorted_versions[:keep_count]
            versions_to_delete = sorted_versions[keep_count:]
            
            deleted_versions = []
            
            for version in versions_to_delete:
                version_id = version['version_id']
                version_dir = os.path.join(self.model_dir, version_id)
                
                try:
                    if os.path.exists(version_dir):
                        shutil.rmtree(version_dir)
                    deleted_versions.append(version_id)
                except Exception as e:
                    logger.error(f"Failed to delete version {version_id}: {str(e)}")
            
            # Update version history
            self.version_history['versions'] = versions_to_keep
            self.save_version_history()
            
            logger.info(f"Cleaned up {len(deleted_versions)} old versions")
            return deleted_versions
            
        except Exception as e:
            logger.error(f"Failed to cleanup old versions: {str(e)}")
            return []
    
    def get_version_statistics(self) -> Dict[str, Any]:
        """Get statistics about model versions"""
        try:
            if not self.version_history['versions']:
                return {'error': 'No versions found'}
            
            versions = self.version_history['versions']
            
            # Calculate statistics
            stats = {
                'total_versions': len(versions),
                'current_version': self.version_history.get('current_version'),
                'oldest_version': min(versions, key=lambda v: v['created_at'])['version_id'],
                'newest_version': max(versions, key=lambda v: v['created_at'])['version_id'],
                'average_model_size_mb': sum(v['model_size_mb'] for v in versions) / len(versions),
                'performance_trends': {}
            }
            
            # Calculate performance trends
            metrics = ['roc_auc', 'pr_auc', 'f1_score']
            for metric in metrics:
                values = [v['performance_metrics'].get(metric, 0) for v in versions]
                if values:
                    stats['performance_trends'][metric] = {
                        'min': min(values),
                        'max': max(values),
                        'average': sum(values) / len(values),
                        'latest': values[-1] if values else 0
                    }
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get version statistics: {str(e)}")
            return {'error': str(e)}

def create_model_version(model: xgb.XGBClassifier,
                        performance_metrics: Dict[str, float],
                        training_config: Dict[str, Any],
                        data_info: Dict[str, Any]) -> str:
    """Convenience function to create a new model version"""
    manager = ModelVersionManager()
    return manager.create_version(model, performance_metrics, training_config, data_info)

def load_current_model() -> Optional[xgb.XGBClassifier]:
    """Convenience function to load the current model"""
    manager = ModelVersionManager()
    current_version = manager.get_current_version()
    if current_version:
        return manager.load_model_version(current_version['version_id'])
    return None

if __name__ == "__main__":
    # Setup logging
    LogUtils.setup_logging()
    
    # Example usage
    manager = ModelVersionManager()
    
    print("Model Version Manager")
    print("=" * 50)
    
    # List all versions
    versions = manager.list_versions()
    print(f"Total versions: {len(versions)}")
    
    # Get current version
    current = manager.get_current_version()
    if current:
        print(f"Current version: {current['version_id']}")
    
    # Get statistics
    stats = manager.get_version_statistics()
    print(f"Statistics: {json.dumps(stats, indent=2)}")
