from functools import wraps
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi import HTTPException
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.staticfiles import StaticFiles

import os
from fastapi.openapi.utils import get_openapi
import yaml
from crud import main_get_insurance_data

from logger import Logger
from fastapi import Security
from fastapi.security.api_key import APIKeyHeader
from models import InsuranceResponse, ActiveInsuranceResponse


custom_logger = Logger().getLogger()

STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.openapi_schema = None
app.add_middleware(CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_KEY = os.environ.get("API_KEY","")

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

async def verify_api_key(api_key: str = Security(api_key_header)):
    if not api_key or api_key != API_KEY:
        raise HTTPException(
            status_code=403,
            detail="Invalid or missing API Key",
        )


@app.get("/docs", include_in_schema=False)
async def swagger_ui():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title="Custom OpenAPI - Swagger UI",
        swagger_js_url="/static/swagger-ui/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui/swagger-ui.css",
        swagger_favicon_url="/static/swagger-ui/favicon-32x32.png",
    )


@app.get(
    "/insurance/active/{national_id}/secret/{secret}",
    response_model=ActiveInsuranceResponse | dict,
    summary="Get active insurance data",
    tags=["Insurance"],
    responses={
        403: {
            "description": "Invalid or missing API Key",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Invalid or missing API Key"
                    }
                }
            },
        },
        404: {
            "description": "No document found",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "no document found"
                    }
                }
            },
        },
        500: {
            "description": "Internal server error",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Internal Error"
                    }
                }
            },
        },
    },
)
async def get_insurance_data(request:Request, national_id:str, secret:str, api_key: str = Security(verify_api_key) ):
    try:
        result = await main_get_insurance_data(national_id=national_id, secret=secret, is_retired=False)
        print(100*"result")
        print(result)
        return result
    
    except HTTPException as e:
        print(100*"*")
        print(e, e.status_code)
        raise HTTPException(status_code=e.status_code, detail=e.detail) 
    except Exception as e:
        custom_logger.exception(e)
        raise HTTPException(status_code=500, detail="Internal Error")
    
@app.get(
    "/insurance/retired/{national_id}/secret/{secret}",
    response_model=InsuranceResponse,
    summary="Get retired insurance data",
    tags=["Insurance"],
    responses={
        403: {
            "description": "Invalid or missing API Key",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Invalid or missing API Key"
                    }
                }
            },
        },
        404: {
            "description": "No document found",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "no document found"
                    }
                }
            },
        },
        500: {
            "description": "Internal server error",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Internal Error"
                    }
                }
            },
        },
    },
)
async def get_insurance_data(request:Request, national_id:str, secret:str, api_key: str = Security(verify_api_key) ):
    try:
        result = await main_get_insurance_data(national_id=national_id, secret=secret, is_retired=True)
        print(100*"result")
        print(result)
        return result
    
    except HTTPException as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail) 
    except Exception as e:
        custom_logger.exception(e)
        raise HTTPException(status_code=500, detail="Internal Error")

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title="Custom OpenAPI",
        version="1.0.0",
        routes=app.routes
    )

    with open('swagger.yaml', 'r') as file:
        swagger = yaml.safe_load(file)

    try:
        for path, info in swagger.items():
            openapi_schema["paths"][path] = info
    except Exception as error:
        pass

    if not "components" in openapi_schema:
        openapi_schema["components"] = {}
    openapi_schema["components"]["securitySchemes"] = {
        "apiKeyAuth": {
            "type": "apiKey",
            "in": "header",
            "name": "X-API-Key",
        }
    }
    openapi_schema["servers"] = [
        {"url": os.environ.get("URL", "http://192.168.13.232:8003")},
        {"url": os.environ.get("LOCAL_URL", "http://127.0.0.1:8003")}
    ]
    for path, path_info in openapi_schema["paths"].items():
        for _, method_info in path_info.items():
            method_info.setdefault("security", []).extend([
                {"bearerAuth": []},
                {"apiKeyAuth": []}
            ])

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi