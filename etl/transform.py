from pyspark.sql import SparkSession
from config import config
import logging

logging.basicConfig(level=getattr(logging, config.log_level))

def transform_data():
    spark = SparkSession.builder.appName("SalesFunnelETL").getOrCreate()
    
    # Read raw data
    raw_data = spark.read.parquet(f"s3://{config.s3_bucket}/data/raw/")
    
    # Transform data
    processed_data = raw_data.filter("conversion_probability > 0.1")
    
    # Write processed data
    processed_data.write.mode("overwrite").parquet(f"s3://{config.s3_bucket}/data/processed/")
    
    logging.info("ETL job completed successfully")

if __name__ == "__main__":
    transform_data()
