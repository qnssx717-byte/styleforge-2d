# StyleForge 2D — ChatGPT Collaboration Edition

Android-first PWA for 2D animation style research, editing, prompt building and local style-library management.

## New collaboration workflow
- ChatGPT performs visual reference analysis and image generation in the ChatGPT conversation.
- The PWA prepares structured analysis instructions and imports ChatGPT's JSON analysis.
- The editor retains ten editable style dimensions, palette and prompt construction.
- Copy the generated prompt to ChatGPT; ask ChatGPT to generate the image and attach the resulting image back into the PWA for preview.
- Style profiles are stored in the browser's localStorage and can be exported/imported as JSON backups.

## No third-party AI credentials
This version does not call SiliconFlow, Zhipu, or another external AI API. No VISION_API_KEY, IMAGE_API_KEY, VISION_BASE_URL or IMAGE_BASE_URL is required. Old environment variables may remain in Render but are no longer read by the application; you can remove them later.

Important: ChatGPT is not embedded as a callable API in the Render app. The user manually transfers prompts, images and JSON between the ChatGPT conversation and the PWA.

## Run locally
```bash
pip install -r requirements.txt
uvicorn backend.main:app --reload
```
Open http://127.0.0.1:8000.

## Deploy
The included render.yaml defines the existing Python web service. Pushes to main trigger Render auto-deploy.
