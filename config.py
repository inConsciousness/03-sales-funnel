import os
from typing import Optional

class Config:
    def __init__(self):
        self.db_host = os.getenv("DB_HOST<localhost>", "localhost")
        self.db_port = int(os.getenv("DB_PORT<5432>", "5432"))
        self.db_name = os.getenv("DB_NAME<project_db>", "project_db")
        self.db_user = os.getenv("DB_USER<username>", "username")
        self.db_password = os.getenv("DB_PASSWORD<password>", "password")
        
        self.openai_key = os.getenv("OPENAI_API_KEY<your_openai_key>")
        self.aws_access_key = os.getenv("AWS_ACCESS_KEY_ID<your_aws_key>")
        self.aws_secret_key = os.getenv("AWS_SECRET_ACCESS_KEY<your_aws_secret>")
        
        self.s3_bucket = os.getenv("S3_BUCKET<your_bucket_name>", "default-bucket")
        self.gcs_bucket = os.getenv("GCS_BUCKET<your_gcs_bucket>", "default-gcs-bucket")
        
        self.model_path = os.getenv("MODEL_PATH<models/>", "models/")
        self.log_level = os.getenv("LOG_LEVEL<INFO>", "INFO")

config = Config()
