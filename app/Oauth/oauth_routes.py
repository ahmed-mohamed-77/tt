from typing import Dict
from fastapi import APIRouter, Depends, HTTPException, status, Body
from fastapi.responses import JSONResponse
from app.Oauth.models import TokenResponse , SignUp, Login, ChangePassword
from app.database.db import UserDetails, get_db
from sqlalchemy.orm import Session
from sqlalchemy import update
from datetime import timedelta
from config.config import setting
from app.Oauth.oauth_jwt import Authentication
from config.logger import create_logger
from uuid import uuid4, UUID
logger = create_logger("jwt_authentication")

authentication = Authentication()


route = APIRouter(
    prefix="/auth",
    tags=["Authenticate Users"]
)

@route.post(
        path="/sign_up", response_model=TokenResponse, status_code=status.HTTP_201_CREATED,
        summary="Register a new user",
        description="""
Register a new user and return JWT access and refresh tokens.

Request Body:
    - username (optional): User's username
    - email: Valid email address
    - password: Strong password (min 8 characters)
    - first_name: Unique first name (3-25 characters)
    - last_name: Unique last name (3-25 characters)
    - age (optional): User age
    - phone (optional): Phone number
    - nationality (optional): User nationality
    - state (optional): User state
"""
        )
async def sign_up(response: SignUp = Body(...), db: Session = Depends(get_db)):
    """
    Register a new user and return JWT tokens
    ----------------------------------------------------------
        - **username**: User's username (optional)
        - **email**: Valid email address
        - **password**: Strong password (min 8 characters)
        - **first_name**: Unique firstname (3-25 characters)
        - **last_name**: Unique lastname (3-25 characters)
    """
    try:
        # check if the user is an existing user
        existing_user = db.query(UserDetails).filter(UserDetails.email == response.email).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"user already exists"
            )

        add_user = UserDetails(
            id = uuid4(),
            first_name = response.first_name,
            last_name= response.last_name,
            username = response.username,
            email= response.email,
            password= authentication.generate_hash_password(response.password),
            disabled= False,
            age = response.age,  # Could also be Integer
            phone = response.phone,
            nationality = response.nationality,
            state = response.state,
        )

        logger.info(f"user details {repr(add_user)}")

        db.add(add_user)
        db.commit()
        db.refresh(add_user)

        token_data: Dict = {
            # user id uuid4
            "id": add_user.id,
            "username": add_user.username,
            "email" : add_user.email
        }
        logger.info(f"data will be passed to the jwt: {token_data}")
        
        # initialize tokens
        access_token = authentication.create_access_token(payload=token_data)
        logger.info(f"access_token: {access_token}")
        refresh_token = authentication.create_refresh_token(payload=token_data)
        logger.info(f"refresh_token: {refresh_token}")


        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=3600,
            message="User registered successfully"
        )
    except Exception as e:
        logger.error(f"Signup error: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal Server Error")

@route.post(
    "/login",
    response_model=TokenResponse,
    summary="User login",
    description="""
Authenticate a user using username/email and password. Returns JWT access and refresh tokens.

Request Body:
    - username: Username or email
    - password: User password
"""
)
async def login(response: Login, db: Session = Depends(get_db)):
    """
    Authenticate user and return JWT tokens
    
    - **username**: Your username or email
    - **password**: Your password
    """

    try:
        user =authentication.authenticate_user(response.username, password=response.password, db=db)
        
        if user.disabled:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is disabled"
                )
        
        logger.info(f"user authenticated successfully!".title())
        token_data = {
            "user_id": user.id,
            "username": user.username,
            "email": user.email
        }

        access_token = authentication.create_access_token(payload=token_data, expire_delta=timedelta(minutes=setting.access_token_token_expire))
        full_payload = authentication.verify_jwt_token(token=access_token)
        refresh_token = authentication.create_refresh_token(payload=token_data)

        logger.info("Token is generated successfully for the user!")

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=full_payload["exp"],
            message="user login successfully!"
        )
    except HTTPException:
        raise

@route.post(
    "/refresh_token",
    response_model=TokenResponse,
    summary="Refresh JWT tokens",
    description="""
Generate new JWT access and refresh tokens using a valid refresh token.

Request Body:
    - token: Valid refresh token
"""
)
async def Generate_token(token: str, db: Session = Depends(get_db)):
    try:
        payload = authentication.verify_jwt_token(token)
        user_id = payload["id"]
        
        if not user_id:
            raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid refresh token"
                )
        
        user_detail = authentication.get_user_by_id(id=user_id, db=db)

        if user_detail.disabled:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="user account have been deactivated!"
            )
        
        token_data = {
            "id": user_detail.id,
            "username": user_detail.username,
            "email": user_detail.email
        }

        access_token = authentication.create_access_token(payload=token_data, expire_delta=timedelta(minutes=setting.access_token_token_expire))
        full_payload = authentication.verify_jwt_token(token)
        refresh_token = authentication.create_refresh_token(payload=token_data)

        logger.info("Token have been re-generated successfully for the user!")

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=full_payload["exp"],
            message="user login successfully!"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token refresh error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error refreshing token"
        )


@route.put(
    path="/change_password",
    summary="Change user password",
    description="Allows a user to change their password by providing the old and new passwords."
)
async def change_user_password(user_response: ChangePassword, db: Session = Depends(get_db)):
    try:
        user = authentication.get_user_by_id(id=user_response.user_id, db=db)
        
        if not authentication.verify_password(
            plain_password=user_response.old_password, hashed_password=user.password
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="[CHECK] Wrong old password!"
                )
        
        new_password = authentication.generate_hash_password(user_response.new_password)

        change_password = db.execute(
            update(UserDetails)
            .where(UserDetails.id == user_response.user_id)
            .values(password=new_password)
        )

        if change_password.rowcount == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        db.commit()

        user_data = {
            "user" : user_response.user_id,
            "message": "Password updated successfully"
        }

        return JSONResponse(
            content=user_data,
            status_code=status.HTTP_200_OK
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"change password: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Failed to change password",
                "reason": "Unexpected server error while updating the password in the database",
                "hint": "Check database connection, user ID validity, and password hashing function"
            }
        )





