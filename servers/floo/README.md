# 🚀 Floo Tool Server

A FastAPI-based OpenAPI tool server that wraps the [Floo](https://getfloo.com) API, so OpenAPI clients and agents can build and run production web apps on Floo: hosting, managed Postgres, auth, scheduled jobs and storage, plus isolated code-execution sandboxes.

📦 Built with:
⚡️ FastAPI • 📜 OpenAPI • 🧰 Python

---

## 🚀 Quickstart

```bash
git clone https://github.com/open-webui/openapi-servers
cd openapi-servers/servers/floo

# Install dependencies
pip install -r requirements.txt

# Set your Floo API key (create one in your Floo account)
export FLOO_KEY="your-floo-api-key"
# Optional: pin calls to one org (defaults to the org joined most recently)
# export FLOO_ORG_ID="your-org-id"

# Run the server
uvicorn main:app --host 0.0.0.0 --reload
```

Floo offers a 7-day free trial. Floo API docs: https://getfloo.com/docs/guides/mcp

---

## 🔍 About

Every endpoint is a thin, typed wrapper over the Floo HTTP API at `https://api.getfloo.com/v1`, authenticated with `Authorization: Bearer $FLOO_KEY`:

- `GET /orgs` and `GET /apps` / `POST /apps` / `GET /apps/{app_id}`: list orgs and manage apps (projects).
- `POST /apps/{app_id}/deploys`, `GET /apps/{app_id}/deploys`, `POST /apps/{app_id}/rollback`: deploy an app, inspect deploy history, and roll back.
- `GET /apps/{app_id}/logs`: read an app's logs, with limit, severity and search filters.
- `GET /sandboxes`, `POST /sandboxes`, `POST /sandboxes/{sandbox_id}/exec`, `POST /sandboxes/{sandbox_id}/terminate`: create isolated sandboxes, run commands in them, and terminate them.

Upstream Floo errors are returned with their original status code and body.

---

## 🌐 API Documentation

Once running, explore auto-generated interactive docs:

🖥️ Swagger UI: http://localhost:8000/docs
📄 OpenAPI JSON: http://localhost:8000/openapi.json

---

Made with ❤️ by the Open WebUI community 🌍
Explore more tools ➡️ https://github.com/open-webui/openapi-servers
