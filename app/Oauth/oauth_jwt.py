from typing import Any, Dict, Optional
from uuid import UUID
from passlib.context import CryptContext
from config.config import setting
from sqlalchemy.orm import Session
from app.database.db import UserDetails, get_db
from fastapi import HTTPException, status, Depends, Header
from datetime import timedelta, datetime, timezone
from jose import jwt, JWTError, ExpiredSignatureError
from app.Oauth.models import Users
from config.logger import create_logger
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi import Depends, HTTPException, status


logger = create_logger(name="authentications")
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class Authentication:
    
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str):
        """Verify a plain password against its hash"""
        try:
            return pwd_context.verify(secret=plain_password, hash=hashed_password)
        except Exception as e:
            logger.error(f"Password verification error: {e}")
            return False

    @staticmethod
    def generate_hash_password(plain_password: str) -> str:
        """Hash a plain password"""
        try:
            return pwd_context.hash(plain_password)
        except Exception as e:
            logger.error(f"Password hashing error: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error processing password"
            )
    
    @staticmethod
    def get_user_by_username(username: str, db: Session= Depends(get_db)) -> Optional[UserDetails]:
        """Get user by username"""
        try:
            user = db.query(UserDetails).filter(
                UserDetails.username == username
            ).first()
            return user
        except Exception as e:
            logger.error(f"Database error when fetching user {username}: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="unauthorized user".title()
            )
    
    @staticmethod
    def get_user_by_id(id: str, db: Session= Depends(get_db)) -> Optional[UserDetails]:
        """Get user by id to be used in the authentication"""
        try:
            user = db.query(UserDetails).filter(
                UserDetails.id == id
            ).first()
            return user
        except Exception as e:
            logger.error(f"Database error when fetching user {id}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Database error"
            )
    
    def authenticate_user(self, username: str, password: str, db: Session = Depends(get_db)):
        user = self.get_user_by_username(username=username, db=db)
        if not self.verify_password(plain_password=password, hashed_password=user.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid password"
            )
        return user
    
    @staticmethod
    def create_access_token(payload: Dict[str, Any], expire_delta: Optional[timedelta]=None):
        """Create JWT access token"""
        to_encode = payload.copy()

        # ✅ Convert UUID objects to strings
        for key, value in to_encode.items():
            if isinstance(value, UUID):
                to_encode[key] = str(value)

        if expire_delta:
            expire = datetime.utcnow() + expire_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=setting.access_token_token_expire)
        
        to_encode.update({
            "exp": expire,
            "datetime": str(datetime.now()),
            "type": "access_token"
        })

        try:
            encoded_jwt = jwt.encode(to_encode, setting.secret_key, setting.algorithm)
            return encoded_jwt
        except (JWTError, Exception) as e:
            logger.error(f"Token creation error: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error creating access token for the user"
            )
        
    @staticmethod
    def create_refresh_token(payload: Dict[str, Any]):
        """Create JWT Refresh token"""
        to_encode = payload.copy()

        # ✅ Convert UUID objects to strings
        for key, value in to_encode.items():
            if isinstance(value, UUID):
                to_encode[key] = str(value)
        

        expire = datetime.utcnow()  + timedelta(days=setting.refresh_token_expire_in_days)

        to_encode.update({
            "exp": expire,
            "datetime": str(datetime.now()),
            "type": "refresh_token"
        })

        try:
            encoded_jwt = jwt.encode(to_encode, setting.secret_key, setting.algorithm)
            return encoded_jwt
        except (JWTError, Exception) as e:
            logger.error(f"Token refresh creation error: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error creating refresh token for the user"
            )

    
    def get_current_user(self, authorization: Optional[str] = Header(None), db: Session = Depends(get_db)):
        """Get current user from JWT token in Authorization header"""
        if not authorization:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="authorization header is missing"
            )
        
        auth_schema = "bearer"
        try:
            # see what is happening inside the authorization that being passed from fastapi header
            logger.info(f"authorization: {authorization}")
            scheme, token = authorization.split()

            if scheme.lower() != auth_schema:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid authentication scheme"
                )

        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authorization header format"
            )
        payload = self.verify_jwt_token(token=token)

        user_id = payload["id"]
        user_details = self.get_user_by_id(db=db, id=user_id)

        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload cannot extract user details"
            )
        
        return Users(user_details)
    
    def get_active_user(self, current_user: Users = Depends(lambda: Authentication.get_active_user)):
        """Get current active user"""
        if current_user.disabled:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is disabled"
            )
        return current_user
    


def verify_jwt_token(self, credentials: HTTPAuthorizationCredentials = Depends(HTTPBearer(bearerFormat="JWT"))):
    token_credientials = credentials.credentials
    logger.info(f"credientials: {credentials.model_dump()}")

    try:
        # decode the token credientials 
        payload = jwt.decode(token_credientials, key=setting.secret_key, algorithms=[setting.algorithm])
        
        if not payload.get("id"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload"
            )
        
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired"
        )
    except JWTError as e:
        logger.error(f"JWT verification error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or malformed token"
        )
    except Exception as e:
        logger.error(f"Token verification error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token verification failed"
        )