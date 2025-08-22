from etl.extract import extract_data
from etl.transform import transform_data
from etl.load import load_data
import logging
from config import config

logging.basicConfig(level=getattr(logging, config.log_level))

def run_etl_pipeline():
    """Run the complete ETL pipeline"""
    try:
        logging.info("Starting ETL pipeline...")
        
        # Extract
        logging.info("Extracting data...")
        extract_data()
        
        # Transform
        logging.info("Transforming data...")
        transform_data()
        
        # Load
        logging.info("Loading data...")
        load_data()
        
        logging.info("ETL pipeline completed successfully!")
        
    except Exception as e:
        logging.error(f"ETL pipeline failed: {str(e)}")
        raise

if __name__ == "__main__":
    run_etl_pipeline()
