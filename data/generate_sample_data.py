"""
Sample data generation script for the Sales Funnel Analysis Engine.
Creates realistic sample data for testing and development.
"""

import os
import json
import logging
import argparse
from datetime import datetime, timedelta
from typing import Dict, Any, List
import pandas as pd
import numpy as np
from config import config
from src.utils import LogUtils

# Setup logging
LogUtils.setup_logging(config.log_level)
logger = logging.getLogger(__name__)

class SampleDataGenerator:
    """Generate realistic sample data for sales funnel analysis"""
    
    def __init__(self, seed: int = 42):
        self.seed = seed
        np.random.seed(seed)
        
        # Define realistic data distributions
        self.lead_sources = ['website', 'email', 'social', 'referral', 'cold_call']
        self.industries = ['technology', 'healthcare', 'finance', 'retail', 'manufacturing', 'education']
        self.regions = ['north', 'south', 'east', 'west', 'central']
        self.sales_stages = ['prospect', 'qualified', 'proposal', 'negotiation', 'closed']
        
        # Conversion probabilities by stage
        self.stage_conversion_probs = {
            'prospect': 0.05,
            'qualified': 0.15,
            'proposal': 0.35,
            'negotiation': 0.65,
            'closed': 1.0
        }
    
    def generate_company_data(self, num_companies: int = 1000) -> pd.DataFrame:
        """Generate company information"""
        companies = []
        
        for i in range(num_companies):
            company = {
                'company_id': f"COMP_{i:06d}",
                'company_name': f"Company {i}",
                'industry': np.random.choice(self.industries),
                'region': np.random.choice(self.regions),
                'company_size': np.random.choice([1, 10, 50, 200, 500, 1000, 5000], 
                                               p=[0.3, 0.25, 0.2, 0.15, 0.05, 0.03, 0.02]),
                'annual_revenue': np.random.lognormal(10, 1.5),
                'founded_year': np.random.randint(1980, 2023),
                'website_traffic': np.random.poisson(5000),
                'social_media_followers': np.random.poisson(10000)
            }
            companies.append(company)
        
        return pd.DataFrame(companies)
    
    def generate_lead_data(self, num_leads: int = 10000, 
                          companies_df: pd.DataFrame = None) -> pd.DataFrame:
        """Generate lead data with realistic patterns"""
        leads = []
        
        # Generate companies if not provided
        if companies_df is None:
            companies_df = self.generate_company_data(num_leads // 10)
        
        for i in range(num_leads):
            # Select random company
            company = companies_df.iloc[np.random.randint(0, len(companies_df))]
            
            # Generate lead characteristics
            lead_score = np.random.beta(2, 5) * 100  # Skewed towards lower scores
            deal_value = np.random.lognormal(8, 1.2)  # Log-normal distribution
            days_in_funnel = np.random.exponential(30)  # Exponential distribution
            
            # Interaction patterns
            interaction_count = np.random.poisson(days_in_funnel / 7)  # Interactions per week
            email_open_rate = np.random.beta(3, 7)  # Beta distribution for rates
            website_visits = np.random.poisson(5)
            
            # Lead source with realistic probabilities
            lead_source = np.random.choice(
                self.lead_sources, 
                p=[0.4, 0.25, 0.15, 0.15, 0.05]  # Website most common
            )
            
            # Sales stage progression
            sales_stage = np.random.choice(
                self.sales_stages,
                p=[0.4, 0.3, 0.15, 0.1, 0.05]  # More prospects, fewer closed
            )
            
            # Determine conversion based on stage and other factors
            base_conversion_prob = self.stage_conversion_probs[sales_stage]
            
            # Adjust based on lead score and engagement
            score_factor = lead_score / 100
            engagement_factor = (email_open_rate + min(website_visits / 10, 1.0)) / 2
            
            conversion_prob = base_conversion_prob * (0.5 + 0.5 * score_factor) * (0.7 + 0.3 * engagement_factor)
            conversion = np.random.random() < conversion_prob
            
            lead = {
                'lead_id': f"LEAD_{i:08d}",
                'company_id': company['company_id'],
                'lead_score': round(lead_score, 2),
                'deal_value': round(deal_value, 2),
                'days_in_funnel': int(days_in_funnel),
                'interaction_count': interaction_count,
                'email_open_rate': round(email_open_rate, 3),
                'website_visits': website_visits,
                'lead_source': lead_source,
                'industry': company['industry'],
                'region': company['region'],
                'sales_stage': sales_stage,
                'company_size': company['company_size'],
                'conversion': int(conversion),
                'created_date': datetime.now() - timedelta(days=np.random.randint(0, 365)),
                'last_activity': datetime.now() - timedelta(days=np.random.randint(0, 30))
            }
            leads.append(lead)
        
        return pd.DataFrame(leads)
    
    def generate_interaction_data(self, leads_df: pd.DataFrame, 
                                avg_interactions_per_lead: float = 5) -> pd.DataFrame:
        """Generate interaction history data"""
        interactions = []
        interaction_types = ['email', 'call', 'meeting', 'demo', 'proposal']
        
        for _, lead in leads_df.iterrows():
            num_interactions = np.random.poisson(avg_interactions_per_lead)
            
            for j in range(num_interactions):
                interaction_date = lead['created_date'] + timedelta(
                    days=np.random.randint(0, lead['days_in_funnel'])
                )
                
                interaction = {
                    'interaction_id': f"INT_{len(interactions):010d}",
                    'lead_id': lead['lead_id'],
                    'interaction_type': np.random.choice(interaction_types),
                    'interaction_date': interaction_date,
                    'duration_minutes': np.random.exponential(30),
                    'outcome': np.random.choice(['positive', 'neutral', 'negative'], 
                                              p=[0.6, 0.3, 0.1]),
                    'notes': f"Interaction {j+1} for lead {lead['lead_id']}"
                }
                interactions.append(interaction)
        
        return pd.DataFrame(interactions)
    
    def generate_activity_data(self, leads_df: pd.DataFrame) -> pd.DataFrame:
        """Generate activity tracking data"""
        activities = []
        activity_types = ['email_open', 'email_click', 'website_visit', 'download', 'form_submit']
        
        for _, lead in leads_df.iterrows():
            # Generate activities based on lead characteristics
            num_activities = np.random.poisson(lead['website_visits'] + lead['interaction_count'])
            
            for j in range(num_activities):
                activity_date = lead['created_date'] + timedelta(
                    days=np.random.randint(0, lead['days_in_funnel'])
                )
                
                activity = {
                    'activity_id': f"ACT_{len(activities):012d}",
                    'lead_id': lead['lead_id'],
                    'activity_type': np.random.choice(activity_types),
                    'activity_date': activity_date,
                    'page_url': f"/page/{np.random.randint(1, 20)}",
                    'session_duration': np.random.exponential(300),  # seconds
                    'bounce_rate': np.random.beta(2, 8)
                }
                activities.append(activity)
        
        return pd.DataFrame(activities)
    
    def create_feature_engineered_data(self, leads_df: pd.DataFrame) -> pd.DataFrame:
        """Create feature-engineered dataset for training"""
        df = leads_df.copy()
        
        # Create interaction features
        df['interaction_density'] = df['interaction_count'] / df['days_in_funnel'].clip(lower=1)
        df['engagement_score'] = (
            df['email_open_rate'] * 0.4 +
            (df['website_visits'] / 10).clip(upper=1.0) * 0.3 +
            (df['interaction_count'] / 20).clip(upper=1.0) * 0.3
        )
        df['deal_velocity'] = df['deal_value'] / df['days_in_funnel'].clip(lower=1)
        
        # Create categorical encodings
        for source in self.lead_sources:
            df[f'lead_source_{source}'] = (df['lead_source'] == source).astype(int)
        
        for industry in self.industries:
            df[f'industry_{industry}'] = (df['industry'] == industry).astype(int)
        
        for region in self.regions:
            df[f'region_{region}'] = (df['region'] == region).astype(int)
        
        for stage in self.sales_stages:
            df[f'sales_stage_{stage}'] = (df['sales_stage'] == stage).astype(int)
        
        # Create company size categories
        df['company_size_small'] = (df['company_size'] <= 50).astype(int)
        df['company_size_medium'] = ((df['company_size'] > 50) & (df['company_size'] <= 500)).astype(int)
        df['company_size_large'] = (df['company_size'] > 500).astype(int)
        
        # Create temporal features
        df['days_since_creation'] = (datetime.now() - df['created_date']).dt.days
        df['days_since_last_activity'] = (datetime.now() - df['last_activity']).dt.days
        
        return df
    
    def generate_complete_dataset(self, num_leads: int = 10000, 
                                output_dir: str = "data/processed") -> Dict[str, str]:
        """Generate complete dataset with all components"""
        try:
            os.makedirs(output_dir, exist_ok=True)
            
            logger.info(f"Generating {num_leads} leads...")
            
            # Generate base data
            companies_df = self.generate_company_data(num_leads // 10)
            leads_df = self.generate_lead_data(num_leads, companies_df)
            interactions_df = self.generate_interaction_data(leads_df)
            activities_df = self.generate_activity_data(leads_df)
            
            # Create feature-engineered training data
            training_df = self.create_feature_engineered_data(leads_df)
            
            # Save datasets
            file_paths = {}
            
            # Save raw data
            companies_df.to_parquet(f"{output_dir}/companies.parquet", index=False)
            leads_df.to_parquet(f"{output_dir}/leads.parquet", index=False)
            interactions_df.to_parquet(f"{output_dir}/interactions.parquet", index=False)
            activities_df.to_parquet(f"{output_dir}/activities.parquet", index=False)
            
            # Save training data
            training_df.to_parquet(f"{output_dir}/training_data.parquet", index=False)
            
            # Create train/test split
            train_size = int(0.8 * len(training_df))
            train_df = training_df.iloc[:train_size]
            test_df = training_df.iloc[train_size:]
            
            train_df.to_parquet(f"{output_dir}/train_data.parquet", index=False)
            test_df.to_parquet(f"{output_dir}/test_data.parquet", index=False)
            
            file_paths = {
                'companies': f"{output_dir}/companies.parquet",
                'leads': f"{output_dir}/leads.parquet",
                'interactions': f"{output_dir}/interactions.parquet",
                'activities': f"{output_dir}/activities.parquet",
                'training_data': f"{output_dir}/training_data.parquet",
                'train_data': f"{output_dir}/train_data.parquet",
                'test_data': f"{output_dir}/test_data.parquet"
            }
            
            # Generate dataset summary
            summary = {
                'generation_date': datetime.now().isoformat(),
                'num_companies': len(companies_df),
                'num_leads': len(leads_df),
                'num_interactions': len(interactions_df),
                'num_activities': len(activities_df),
                'conversion_rate': leads_df['conversion'].mean(),
                'file_paths': file_paths,
                'data_schema': {
                    'leads_columns': leads_df.columns.tolist(),
                    'training_columns': training_df.columns.tolist()
                }
            }
            
            with open(f"{output_dir}/dataset_summary.json", 'w') as f:
                json.dump(summary, f, indent=2)
            
            logger.info(f"Dataset generated successfully:")
            logger.info(f"  Companies: {len(companies_df)}")
            logger.info(f"  Leads: {len(leads_df)}")
            logger.info(f"  Interactions: {len(interactions_df)}")
            logger.info(f"  Activities: {len(activities_df)}")
            logger.info(f"  Conversion Rate: {leads_df['conversion'].mean():.3f}")
            logger.info(f"  Files saved to: {output_dir}")
            
            return file_paths
            
        except Exception as e:
            logger.error(f"Failed to generate dataset: {str(e)}")
            raise

def main():
    """Main data generation function"""
    parser = argparse.ArgumentParser(description="Generate sample data for sales funnel analysis")
    parser.add_argument('--num-leads', type=int, default=10000, help='Number of leads to generate')
    parser.add_argument('--output-dir', default='data/processed', help='Output directory')
    parser.add_argument('--seed', type=int, default=42, help='Random seed')
    
    args = parser.parse_args()
    
    try:
        # Initialize generator
        generator = SampleDataGenerator(seed=args.seed)
        
        # Generate complete dataset
        file_paths = generator.generate_complete_dataset(args.num_leads, args.output_dir)
        
        print(f"\nDataset generation completed successfully!")
        print(f"Files created in: {args.output_dir}")
        print(f"Total leads generated: {args.num_leads}")
        
    except Exception as e:
        logger.error(f"Data generation failed: {str(e)}")
        raise

if __name__ == "__main__":
    main()
