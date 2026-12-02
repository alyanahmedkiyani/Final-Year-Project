# Test/backend/main.py
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import timedelta
import uvicorn

import services
import db_models
import schemas
import auth_utils

app = FastAPI(title="Soil Organic Matter Estimation API")

# Initialize Database
db_models.init_db()

# CORS Settings
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Dependency to get DB session
def get_db():
    db = db_models.SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.post("/signup", response_model=schemas.User)
def signup(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = (
        db.query(db_models.User)
        .filter(db_models.User.username == user.username)
        .first()
    )

    if db_user:
        raise HTTPException(
            status_code=400,
            detail="Username already registered"
        )

    hashed_password = auth_utils.get_password_hash(user.password)

    new_user = db_models.User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password,
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


@app.post("/login", response_model=schemas.Token)
def login(user_data: schemas.UserLogin, db: Session = Depends(get_db)):
    user = (
        db.query(db_models.User)
        .filter(db_models.User.username == user_data.username)
        .first()
    )

    if not user or not auth_utils.verify_password(
        user_data.password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
        )

    access_token_expires = timedelta(
        minutes=auth_utils.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    access_token = auth_utils.create_access_token(
        data={"sub": user.username},
        expires_delta=access_token_expires,
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


@app.get("/")
async def root():
    return {
        "message": "Soil Organic Matter Estimation API is running"
    }


# Dependency to get current user
def get_current_user(
    token: str = Depends(auth_utils.oauth2_scheme),
    db: Session = Depends(get_db),
):
    try:
        payload = auth_utils.jwt.decode(
            token,
            auth_utils.SECRET_KEY,
            algorithms=[auth_utils.ALGORITHM],
        )

        username = payload.get("sub")

        if username is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid credentials",
            )

        token_data = schemas.TokenData(username=username)

    except auth_utils.JWTError:
        raise HTTPException(
            status_code=401,
            detail="Invalid token",
        )

    user = (
        db.query(db_models.User)
        .filter(db_models.User.username == token_data.username)
        .first()
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="User not found",
        )

    return user


@app.post("/estimate")
async def estimate(
    image: UploadFile = File(...),
    current_user: db_models.User = Depends(get_current_user),
):
    print("=" * 50)
    print("Filename:", image.filename)
    print("Content Type:", image.content_type)
    print("=" * 50)

    content_type = (image.content_type or "").lower()
    filename = (image.filename or "").lower()

    valid_extensions = (
        ".jpg",
        ".jpeg",
        ".png",
        ".bmp",
        ".webp",
        ".tiff",
    )

    is_image_mime = content_type.startswith("image/")
    is_image_ext = filename.endswith(valid_extensions)
    is_octet_stream = content_type in (
        "application/octet-stream",
        "",
        "binary/octet-stream",
    )

    # Reject only when MIME is clearly not an image
    # and filename is also not an image.
    if (
        not is_image_mime
        and not is_octet_stream
        and not is_image_ext
    ):
        raise HTTPException(
            status_code=400,
            detail="File provided is not an image.",
        )

    try:
        contents = await image.read()

        if not contents:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty.",
            )

        result = services.estimate_som(contents)
        return result

    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="File provided is not an image or is corrupted.",
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing image: {str(e)}",
        )


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )





