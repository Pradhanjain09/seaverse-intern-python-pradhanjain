from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app import models
from app.database import Base, engine
from app.routers.listings import router as listings_router


Base.metadata.create_all(bind=engine)

app = FastAPI(title="Zameen IQ Listings Service", version="1.0.0")
app.include_router(listings_router)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    del request
    return JSONResponse(
        status_code=422,
        content={
            "error": "validation_error",
            "details": jsonable_encoder(exc.errors()),
        },
    )


@app.get("/")
def home():
    return {
        "project": "Zameen IQ",
        "message": "Property Listings API is running",
        "status": "success",
        "documentation": "/docs"
    }
