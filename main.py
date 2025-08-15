from fastapi import FastAPI, Depends, HTTPException, status

from app.Oauth.secure_apis import custom_openapi
from app.Oauth import oauth_routes
from config.config import setting
from config.logger import create_logger
from jose import jwt, JWTError

logger = create_logger("main_app")

app = FastAPI(
    title="RoyalVision",
    description="""
    **RoyalVision** is an AI-powered service designed to enhance real estate listings.
    It automatically:
    - Improves and sharpens property images.
    - Segments images to highlight key property features.
    - Generates optimized SEO prompts and keywords for property listings.
    Perfect for real estate platforms looking to boost listing quality and visibility.
    """,
    version="1.0.0"
)
app.include_router(router=oauth_routes.route, prefix="/v1")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app=app, host=setting.api_host, port=setting.api_port
        )