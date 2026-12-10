import os
from typing import Any, Dict, List, Optional

import requests
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# -- Floo configuration from environment variables --
FLOO_KEY = os.getenv("FLOO_KEY")
if not FLOO_KEY:
    raise RuntimeError("FLOO_KEY environment variable must be set.")

# Base URL of the Floo HTTP API (https://api.getfloo.com/v1).
FLOO_API_BASE = os.getenv("FLOO_API_BASE", "https://api.getfloo.com").rstrip("/")
# Optional: pin calls to one org. Defaults to the org joined most recently.
FLOO_ORG_ID = os.getenv("FLOO_ORG_ID")


def floo_headers() -> Dict[str, str]:
    headers = {"Authorization": f"Bearer {FLOO_KEY}"}
    if FLOO_ORG_ID:
        headers["X-Floo-Org-Id"] = FLOO_ORG_ID
    return headers


def floo_request(method: str, path: str, **kwargs) -> Any:
    """Call the Floo API and return its JSON body, mirroring its status code."""
    try:
        response = requests.request(
            method,
            f"{FLOO_API_BASE}{path}",
            headers=floo_headers(),
            timeout=120,
            **kwargs,
        )
    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Error connecting to Floo API: {e}")
    if response.status_code >= 400:
        try:
            detail = response.json()
        except ValueError:
            detail = response.text
        raise HTTPException(status_code=response.status_code, detail=detail)
    if not response.content:
        return {}
    return response.json()


# -------------------------------
# Pydantic models
# -------------------------------
class CreateAppInput(BaseModel):
    name: str = Field(
        ...,
        description="App name: lowercase letters, digits and hyphens, e.g. 'my-app'.",
    )
    access_mode: Optional[str] = Field(
        None, description="'public' or 'accounts' (signed-in org members only)."
    )


class CreateDeployInput(BaseModel):
    commit_sha: Optional[str] = Field(None, description="Full commit SHA to deploy.")
    ref: Optional[str] = Field(None, description="Git ref to deploy.")
    branch: Optional[str] = Field(None, description="Branch to deploy.")
    env: Optional[str] = Field(None, description="Environment name, e.g. 'dev'.")
    rebuild: bool = Field(False, description="Rebuild instead of reusing a cached build.")


class RollbackInput(BaseModel):
    deploy_id: str = Field(..., description="ID of the previous deploy to roll back to.")


class CreateSandboxInput(BaseModel):
    app: str = Field(
        ...,
        description="Name of the app the sandbox belongs to. Created if the org has none by that name.",
    )
    size: str = Field("small", description="'small', 'medium' or 'large'.")
    timeout: int = Field(
        600, description="Seconds the sandbox lives before it ends (default 10 minutes)."
    )
    preset: Optional[str] = Field(
        None, description="Ready-made image preset: 'audio' or 'browser'."
    )


class ExecSandboxInput(BaseModel):
    command: List[str] = Field(
        ..., description="The program and its arguments, e.g. ['pytest', '-q']."
    )
    timeout: int = Field(300, description="Seconds the command may run (default 5 minutes).")


# -------------------------------
# API Setup
# -------------------------------
app = FastAPI(
    title="Floo API",
    version="1.0.0",
    description=(
        "Build and run production web apps on Floo from an OpenAPI client: "
        "hosting, Postgres, auth, scheduled jobs and storage, plus isolated "
        "code-execution sandboxes. Wraps the Floo HTTP API "
        "(https://api.getfloo.com/v1) with Bearer FLOO_KEY auth."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# -------------------------------
# Orgs & apps
# -------------------------------
@app.get("/orgs", summary="List the orgs the Floo key can act in")
def list_orgs():
    return floo_request("GET", "/v1/orgs")


@app.get("/apps", summary="List apps")
def list_apps():
    return floo_request("GET", "/v1/apps")


@app.post("/apps", summary="Create an app")
def create_app(data: CreateAppInput):
    return floo_request("POST", "/v1/apps", json=data.model_dump(exclude_none=True))


@app.get("/apps/{app_id}", summary="Get one app")
def get_app(app_id: str):
    return floo_request("GET", f"/v1/apps/{app_id}")


# -------------------------------
# Deploys & logs
# -------------------------------
@app.post("/apps/{app_id}/deploys", summary="Start a deploy for an app")
def create_deploy(app_id: str, data: CreateDeployInput):
    return floo_request(
        "POST", f"/v1/apps/{app_id}/deploys", json=data.model_dump(exclude_none=True)
    )


@app.get("/apps/{app_id}/deploys", summary="List an app's deploys")
def list_deploys(app_id: str):
    return floo_request("GET", f"/v1/apps/{app_id}/deploys")


@app.post("/apps/{app_id}/rollback", summary="Roll an app back to a previous deploy")
def rollback(app_id: str, data: RollbackInput):
    return floo_request(
        "POST", f"/v1/apps/{app_id}/rollback", json=data.model_dump()
    )


@app.get("/apps/{app_id}/logs", summary="Get an app's logs")
def get_logs(
    app_id: str,
    limit: int = Query(100, description="Maximum log lines to return (1-500)."),
    severity: Optional[str] = Query(
        None, description="Exact severity: DEFAULT, DEBUG, INFO, WARNING, ERROR or CRITICAL."
    ),
    search: Optional[str] = Query(
        None, description="Case-insensitive substring search on log messages."
    ),
):
    params = {"limit": limit}
    if severity:
        params["severity"] = severity
    if search:
        params["search"] = search
    return floo_request("GET", f"/v1/apps/{app_id}/logs", params=params)


# -------------------------------
# Sandboxes
# -------------------------------
@app.get("/sandboxes", summary="List the org's sandboxes")
def list_sandboxes():
    return floo_request("GET", "/v1/orgs/sandboxes")


@app.post("/sandboxes", summary="Create a sandbox")
def create_sandbox(data: CreateSandboxInput):
    return floo_request(
        "POST", "/v1/orgs/sandboxes", json=data.model_dump(exclude_none=True)
    )


@app.post("/sandboxes/{sandbox_id}/exec", summary="Run a command in a sandbox")
def exec_sandbox(sandbox_id: str, data: ExecSandboxInput):
    return floo_request(
        "POST", f"/v1/orgs/sandboxes/{sandbox_id}/exec", json=data.model_dump()
    )


@app.post("/sandboxes/{sandbox_id}/terminate", summary="Terminate a sandbox")
def terminate_sandbox(sandbox_id: str):
    return floo_request("POST", f"/v1/orgs/sandboxes/{sandbox_id}/terminate")
