# StyleForge 2D

Android-first PWA for 2D animation style research, editing and AI-assisted generation.

## Features
- Full-depth visual style analysis across 10 dimensions.
- Editable style profile, palette, presets and prompt builder.
- OpenAI-compatible vision and image generation endpoints.
- Local demo mode when no AI credentials are configured.
- Installable PWA with offline app shell.
- FastAPI backend served by one Render web service.

## Run locally
```bash
pip install -r requirements.txt
uvicorn backend.main:app --reload
```
Open http://127.0.0.1:8000.

## AI provider configuration
Set these as Render environment variables; never commit secrets:
- `AI_BASE_URL`
- `AI_API_KEY`
- `VISION_MODEL`
- `IMAGE_MODEL`
- `AI_PROVIDER_NAME` (optional)

Without credentials, analysis and prompt building run in demo mode. Image generation requires an OpenAI-compatible `/images/generations` endpoint.

## Deploy
The included `render.yaml` defines a Python web service. Add secrets in the Render Dashboard after deployment.
