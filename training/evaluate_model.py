"""
Model evaluation script for the Sales Funnel Analysis Engine.
Evaluates model performance and generates comprehensive reports.
"""

import os
import json
import logging
import argparse
from datetime import datetime
from typing import Dict, Any, List, Tuple
import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.metrics import (
    roc_auc_score, precision_recall_curve, auc,
    classification_report, confusion_matrix, roc_curve
)
from sklearn.model_selection import cross_val_score
import matplotlib.pyplot as plt
import seaborn as sns
from config import config
from src.utils import MetricsCalculator, LogUtils

# Setup logging
LogUtils.setup_logging(config.log_level)
logger = logging.getLogger(__name__)

class ModelEvaluator:
    """Model evaluation and performance assessment"""
    
    def __init__(self, model_path: str = None):
        self.model_path = model_path or f"{config.model_path}/sales_funnel_model.json"
        self.model = None
        self.metrics_calculator = MetricsCalculator()
        
    def load_model(self) -> None:
        """Load the trained model"""
        try:
            if os.path.exists(self.model_path):
                self.model = xgb.XGBClassifier()
                self.model.load_model(self.model_path)
                logger.info(f"Model loaded from {self.model_path}")
            else:
                raise FileNotFoundError(f"Model file not found: {self.model_path}")
        except Exception as e:
            logger.error(f"Failed to load model: {str(e)}")
            raise
    
    def load_test_data(self, data_path: str) -> Tuple[pd.DataFrame, pd.Series]:
        """Load test data for evaluation"""
        try:
            data = pd.read_parquet(data_path)
            
            # Separate features and target
            if 'target' in data.columns:
                X = data.drop('target', axis=1)
                y = data['target']
            elif 'conversion' in data.columns:
                X = data.drop('conversion', axis=1)
                y = data['conversion']
            else:
                raise ValueError("No target column found in data")
            
            logger.info(f"Test data loaded: {X.shape[0]} samples, {X.shape[1]} features")
            return X, y
            
        except Exception as e:
            logger.error(f"Failed to load test data: {str(e)}")
            raise
    
    def calculate_basic_metrics(self, X: pd.DataFrame, y: pd.Series) -> Dict[str, float]:
        """Calculate basic performance metrics"""
        try:
            # Get predictions
            y_pred_proba = self.model.predict_proba(X)[:, 1]
            y_pred = self.model.predict(X)
            
            # Calculate metrics
            roc_auc = roc_auc_score(y, y_pred_proba)
            
            # Precision-Recall AUC
            precision, recall, _ = precision_recall_curve(y, y_pred_proba)
            pr_auc = auc(recall, precision)
            
            # Classification report
            report = classification_report(y, y_pred, output_dict=True)
            
            metrics = {
                'roc_auc': roc_auc,
                'pr_auc': pr_auc,
                'accuracy': report['accuracy'],
                'precision': report['weighted avg']['precision'],
                'recall': report['weighted avg']['recall'],
                'f1_score': report['weighted avg']['f1-score']
            }
            
            logger.info(f"Basic metrics calculated: ROC-AUC={roc_auc:.4f}, PR-AUC={pr_auc:.4f}")
            return metrics
            
        except Exception as e:
            logger.error(f"Failed to calculate basic metrics: {str(e)}")
            raise
    
    def calculate_threshold_metrics(self, X: pd.DataFrame, y: pd.Series, 
                                  thresholds: List[float] = None) -> Dict[str, Dict[str, float]]:
        """Calculate metrics at different probability thresholds"""
        if thresholds is None:
            thresholds = [0.3, 0.5, 0.7, 0.8, 0.9]
        
        try:
            y_pred_proba = self.model.predict_proba(X)[:, 1]
            threshold_metrics = {}
            
            for threshold in thresholds:
                y_pred = (y_pred_proba >= threshold).astype(int)
                
                # Calculate confusion matrix
                tn, fp, fn, tp = confusion_matrix(y, y_pred).ravel()
                
                # Calculate metrics
                precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
                recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
                f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
                accuracy = (tp + tn) / (tp + tn + fp + fn)
                
                threshold_metrics[f"threshold_{threshold}"] = {
                    'precision': precision,
                    'recall': recall,
                    'f1_score': f1,
                    'accuracy': accuracy,
                    'true_positives': int(tp),
                    'false_positives': int(fp),
                    'true_negatives': int(tn),
                    'false_negatives': int(fn)
                }
            
            logger.info(f"Threshold metrics calculated for {len(thresholds)} thresholds")
            return threshold_metrics
            
        except Exception as e:
            logger.error(f"Failed to calculate threshold metrics: {str(e)}")
            raise
    
    def perform_cross_validation(self, X: pd.DataFrame, y: pd.Series, 
                               cv_folds: int = 5) -> Dict[str, List[float]]:
        """Perform cross-validation"""
        try:
            cv_scores = {
                'roc_auc': cross_val_score(self.model, X, y, cv=cv_folds, scoring='roc_auc'),
                'accuracy': cross_val_score(self.model, X, y, cv=cv_folds, scoring='accuracy'),
                'precision': cross_val_score(self.model, X, y, cv=cv_folds, scoring='precision'),
                'recall': cross_val_score(self.model, X, y, cv=cv_folds, scoring='recall'),
                'f1': cross_val_score(self.model, X, y, cv=cv_folds, scoring='f1')
            }
            
            logger.info(f"Cross-validation completed with {cv_folds} folds")
            return cv_scores
            
        except Exception as e:
            logger.error(f"Failed to perform cross-validation: {str(e)}")
            raise
    
    def analyze_feature_importance(self, X: pd.DataFrame) -> Dict[str, float]:
        """Analyze feature importance"""
        try:
            importance_scores = self.model.feature_importances_
            feature_names = X.columns.tolist()
            
            feature_importance = dict(zip(feature_names, importance_scores))
            feature_importance = dict(sorted(feature_importance.items(), 
                                           key=lambda x: x[1], reverse=True))
            
            logger.info("Feature importance analysis completed")
            return feature_importance
            
        except Exception as e:
            logger.error(f"Failed to analyze feature importance: {str(e)}")
            raise
    
    def generate_plots(self, X: pd.DataFrame, y: pd.Series, output_dir: str = "reports") -> None:
        """Generate evaluation plots"""
        try:
            os.makedirs(output_dir, exist_ok=True)
            y_pred_proba = self.model.predict_proba(X)[:, 1]
            
            # ROC Curve
            plt.figure(figsize=(10, 8))
            fpr, tpr, _ = roc_curve(y, y_pred_proba)
            roc_auc = roc_auc_score(y, y_pred_proba)
            
            plt.plot(fpr, tpr, color='darkorange', lw=2, 
                    label=f'ROC curve (AUC = {roc_auc:.3f})')
            plt.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--')
            plt.xlim([0.0, 1.0])
            plt.ylim([0.0, 1.05])
            plt.xlabel('False Positive Rate')
            plt.ylabel('True Positive Rate')
            plt.title('Receiver Operating Characteristic (ROC) Curve')
            plt.legend(loc="lower right")
            plt.savefig(f"{output_dir}/roc_curve.png", dpi=300, bbox_inches='tight')
            plt.close()
            
            # Precision-Recall Curve
            plt.figure(figsize=(10, 8))
            precision, recall, _ = precision_recall_curve(y, y_pred_proba)
            pr_auc = auc(recall, precision)
            
            plt.plot(recall, precision, color='blue', lw=2, 
                    label=f'PR curve (AUC = {pr_auc:.3f})')
            plt.xlabel('Recall')
            plt.ylabel('Precision')
            plt.title('Precision-Recall Curve')
            plt.legend(loc="lower left")
            plt.savefig(f"{output_dir}/precision_recall_curve.png", dpi=300, bbox_inches='tight')
            plt.close()
            
            # Feature Importance
            feature_importance = self.analyze_feature_importance(X)
            top_features = dict(list(feature_importance.items())[:10])
            
            plt.figure(figsize=(12, 8))
            plt.barh(list(top_features.keys()), list(top_features.values()))
            plt.xlabel('Feature Importance')
            plt.title('Top 10 Feature Importance')
            plt.gca().invert_yaxis()
            plt.tight_layout()
            plt.savefig(f"{output_dir}/feature_importance.png", dpi=300, bbox_inches='tight')
            plt.close()
            
            # Prediction Distribution
            plt.figure(figsize=(10, 6))
            plt.hist(y_pred_proba[y == 0], bins=50, alpha=0.5, label='Non-converted', density=True)
            plt.hist(y_pred_proba[y == 1], bins=50, alpha=0.5, label='Converted', density=True)
            plt.xlabel('Predicted Probability')
            plt.ylabel('Density')
            plt.title('Prediction Distribution by Class')
            plt.legend()
            plt.savefig(f"{output_dir}/prediction_distribution.png", dpi=300, bbox_inches='tight')
            plt.close()
            
            logger.info(f"Evaluation plots saved to {output_dir}")
            
        except Exception as e:
            logger.error(f"Failed to generate plots: {str(e)}")
            raise
    
    def generate_report(self, X: pd.DataFrame, y: pd.Series, 
                       output_dir: str = "reports") -> Dict[str, Any]:
        """Generate comprehensive evaluation report"""
        try:
            os.makedirs(output_dir, exist_ok=True)
            
            # Calculate all metrics
            basic_metrics = self.calculate_basic_metrics(X, y)
            threshold_metrics = self.calculate_threshold_metrics(X, y)
            cv_scores = self.perform_cross_validation(X, y)
            feature_importance = self.analyze_feature_importance(X)
            
            # Generate plots
            self.generate_plots(X, y, output_dir)
            
            # Compile report
            report = {
                'evaluation_date': datetime.now().isoformat(),
                'model_path': self.model_path,
                'dataset_info': {
                    'samples': len(X),
                    'features': len(X.columns),
                    'positive_class_ratio': y.mean()
                },
                'basic_metrics': basic_metrics,
                'threshold_metrics': threshold_metrics,
                'cross_validation': {
                    metric: {
                        'mean': scores.mean(),
                        'std': scores.std(),
                        'scores': scores.tolist()
                    }
                    for metric, scores in cv_scores.items()
                },
                'feature_importance': feature_importance,
                'performance_targets': {
                    'roc_auc_target': 0.85,
                    'pr_auc_target': 0.80,
                    'f1_score_target': 0.75
                }
            }
            
            # Save report
            report_path = f"{output_dir}/evaluation_report.json"
            with open(report_path, 'w') as f:
                json.dump(report, f, indent=2)
            
            # Generate summary
            self._print_summary(report)
            
            logger.info(f"Evaluation report saved to {report_path}")
            return report
            
        except Exception as e:
            logger.error(f"Failed to generate report: {str(e)}")
            raise
    
    def _print_summary(self, report: Dict[str, Any]) -> None:
        """Print evaluation summary"""
        print("\n" + "="*60)
        print("MODEL EVALUATION SUMMARY")
        print("="*60)
        
        print(f"Evaluation Date: {report['evaluation_date']}")
        print(f"Dataset: {report['dataset_info']['samples']} samples, {report['dataset_info']['features']} features")
        print(f"Positive Class Ratio: {report['dataset_info']['positive_class_ratio']:.3f}")
        
        print("\nBASIC METRICS:")
        metrics = report['basic_metrics']
        print(f"  ROC-AUC: {metrics['roc_auc']:.4f}")
        print(f"  PR-AUC: {metrics['pr_auc']:.4f}")
        print(f"  Accuracy: {metrics['accuracy']:.4f}")
        print(f"  Precision: {metrics['precision']:.4f}")
        print(f"  Recall: {metrics['recall']:.4f}")
        print(f"  F1-Score: {metrics['f1_score']:.4f}")
        
        print("\nCROSS-VALIDATION RESULTS:")
        cv = report['cross_validation']
        for metric, scores in cv.items():
            print(f"  {metric.upper()}: {scores['mean']:.4f} ± {scores['std']:.4f}")
        
        print("\nTOP 5 FEATURES:")
        for i, (feature, importance) in enumerate(list(report['feature_importance'].items())[:5]):
            print(f"  {i+1}. {feature}: {importance:.4f}")
        
        print("="*60)

def main():
    """Main evaluation function"""
    parser = argparse.ArgumentParser(description="Evaluate sales funnel model")
    parser.add_argument('--data', required=True, help='Path to test data')
    parser.add_argument('--model', help='Path to model file')
    parser.add_argument('--output', default='reports', help='Output directory for reports')
    parser.add_argument('--cv-folds', type=int, default=5, help='Number of CV folds')
    
    args = parser.parse_args()
    
    try:
        # Initialize evaluator
        evaluator = ModelEvaluator(args.model)
        evaluator.load_model()
        
        # Load test data
        X, y = evaluator.load_test_data(args.data)
        
        # Generate comprehensive report
        report = evaluator.generate_report(X, y, args.output)
        
        logger.info("Model evaluation completed successfully")
        
    except Exception as e:
        logger.error(f"Evaluation failed: {str(e)}")
        raise

if __name__ == "__main__":
    main()
