# Motor Health RAG Backend

## Setup

```powershell
cd backend
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Endpoints

- `GET /api/health`
- `POST /api/predict`
- `POST /api/rag/query`

Place maintenance manuals and PDFs in `data/docs/`.
