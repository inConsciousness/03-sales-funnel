from pyspark.sql import SparkSession
from pyspark.sql.functions import *
from config import config
import logging

logging.basicConfig(level=getattr(logging, config.log_level))

def extract_data():
    """Extract data from various sources"""
    spark = SparkSession.builder.appName("SalesFunnelExtract").getOrCreate()
    
    # Extract from CRM database
    crm_data = spark.read \
        .format("jdbc") \
        .option("url", f"jdbc:postgresql://{config.db_host}:{config.db_port}/{config.db_name}") \
        .option("dbtable", "leads") \
        .option("user", config.db_user) \
        .option("password", config.db_password) \
        .load()
    
    # Extract from S3 raw data
    s3_data = spark.read.parquet(f"s3://{config.s3_bucket}/data/raw/")
    
    # Extract from web analytics
    web_data = spark.read.json(f"s3://{config.s3_bucket}/data/web_analytics/")
    
    # Combine all data sources
    combined_data = crm_data.join(s3_data, "lead_id", "left") \
                           .join(web_data, "lead_id", "left")
    
    # Write extracted data
    combined_data.write.mode("overwrite").parquet(f"s3://{config.s3_bucket}/data/extracted/")
    
    logging.info(f"Extracted {combined_data.count()} records")
    return combined_data

if __name__ == "__main__":
    extract_data()
