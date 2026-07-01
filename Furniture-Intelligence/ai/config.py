"""
Application Configuration — Loaded from environment variables via Pydantic Settings.
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Service
    ENVIRONMENT:      str = "development"
    AI_SERVICE_PORT:  int = 8000
    BACKEND_URL:      str = "http://localhost:3001"

    # AI Models
    GEMINI_API_KEY:   str = ""
    OPENAI_API_KEY:   str = ""
    CLIP_MODEL_NAME:  str = "ViT-L/14"
    YOLO_MODEL_PATH:  str = "./models/yolov8_furniture.pt"
    DEPTH_MODEL_NAME: str = "depth-anything-v2-large"
    ENABLE_GPU:       bool = False

    # AWS S3
    AWS_REGION:             str = "eu-west-1"
    AWS_ACCESS_KEY_ID:      str = ""
    AWS_SECRET_ACCESS_KEY:  str = ""
    S3_RAW_BUCKET:          str = "furniture-intelligence-raw"
    S3_PROCESSED_BUCKET:    str = "furniture-intelligence-processed"

    # Kafka
    KAFKA_BROKERS:   str = "localhost:9092"
    KAFKA_GROUP_ID:  str = "ai-pipeline"

    # Vector DB
    PINECONE_API_KEY: str = ""
    PINECONE_ENV:     str = "us-east-1-aws"
    PINECONE_INDEX:   str = "furniture-embeddings"

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # Database
    DATABASE_URL: str = "postgresql://postgres:password@localhost:5432/furniture_intelligence"

    # Pipeline thresholds
    CONFIDENCE_REVIEW_THRESHOLD: float = 0.75
    CONFIDENCE_REJECT_THRESHOLD: float = 0.60

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
