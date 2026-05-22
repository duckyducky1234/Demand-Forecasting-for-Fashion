# Frontend Run Guide

Backend first:

```bash
python -m uvicorn src.api.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Environment:

```bash
frontend/.env.local
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
```
