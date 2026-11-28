# Predict Diagnostics Aid

Implement exactly the screenshot and nothing else

This project was built with [Lovable](https://lovable.dev).

**Live app**: https://predict-diagnostics-aid.lovable.app

## Build with Lovable

Continue developing this project in the [Lovable editor](https://lovable.dev/projects/f79b5755-65fa-459c-b5f8-9db3c2d4fb06).

- **Ship faster**: describe what you want to build and Lovable handles the code.
- **Stay in sync**: every change made in Lovable is committed straight to this repository.
- **Full ownership**: this code is yours. Push to `main` on GitHub and your changes sync back into Lovable, ready for your next prompt.

## Development

Prefer working locally? You need Node.js and npm — [install with nvm](https://github.com/nvm-sh/nvm#installing-and-updating).

```sh
git clone <this-repository-url>
cd <repository-name>
npm i
npm run dev
```

### Connect to the FastAPI backend

Start the backend from the repository root in a separate terminal:

```powershell
cd backend
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

In another terminal, start the frontend:

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

In development, the frontend sends API requests through Vite's same-origin
`/api` proxy to `http://127.0.0.1:8000`. This also works when the frontend is
opened through an HTTPS port-forwarding tunnel, without exposing the backend
port or requiring browser CORS access. Keep the backend running in its separate
terminal.

For a deployed frontend, set `VITE_API_BASE_URL` to the backend's HTTPS URL and
add the exact deployed frontend origin to the backend's `CORS_ORIGINS` setting.
