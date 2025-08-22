from pyspark.sql import SparkSession
from pyspark.sql.functions import *
from config import config
import logging

logging.basicConfig(level=getattr(logging, config.log_level))

def load_data():
    """Load processed data to various destinations"""
    spark = SparkSession.builder.appName("SalesFunnelLoad").getOrCreate()
    
    # Read processed data
    processed_data = spark.read.parquet(f"s3://{config.s3_bucket}/data/processed/")
    
    # Load to database for real-time access
    processed_data.write \
        .format("jdbc") \
        .option("url", f"jdbc:postgresql://{config.db_host}:{config.db_port}/{config.db_name}") \
        .option("dbtable", "processed_leads") \
        .option("user", config.db_user) \
        .option("password", config.db_password) \
        .mode("overwrite") \
        .save()
    
    # Load to S3 for model training
    processed_data.write.mode("overwrite").parquet(f"s3://{config.s3_bucket}/data/training/")
    
    # Load aggregated metrics to analytics database
    metrics = processed_data.groupBy("sales_stage", "industry") \
                           .agg(
                               count("*").alias("lead_count"),
                               avg("conversion_probability").alias("avg_conversion_prob"),
                               sum("deal_value").alias("total_deal_value")
                           )
    
    metrics.write \
        .format("jdbc") \
        .option("url", f"jdbc:postgresql://{config.db_host}:{config.db_port}/{config.db_name}") \
        .option("dbtable", "sales_metrics") \
        .option("user", config.db_user) \
        .option("password", config.db_password) \
        .mode("overwrite") \
        .save()
    
    logging.info("Data loaded successfully to all destinations")

if __name__ == "__main__":
    load_data()
