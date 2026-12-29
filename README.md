# Monica Education

Responsive admissions and education consultancy website for Monica Education, with the CollegeCompass college predictor integrated into the main experience.

The predictor has Undergraduate and Postgraduate sections. Undergraduate offers Engineering, Medical, Commerce, and Arts; postgraduate offers Management (CAT, MAT, XAT, CMAT, NMAT), Engineering (GATE, CEETA-PG), Medical (NEET-PG, INI-CET), and Arts (CUET-PG, CPGET). Each area lists its related exams and predicts matching colleges from exam scores or ranks.

## Run locally

Requirements: Node.js 20+, Python 3.11+, and PostgreSQL.

1. Create a PostgreSQL database named `collegecompass`. Set `DATABASE_URL` if your local connection differs from `postgresql+psycopg2://a1989@localhost:5432/collegecompass`.
2. From the project root, install the API dependencies and start the backend:

   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   cd backend
   uvicorn app.main:app --reload --port 8001
   ```

   The API creates its tables and idempotently seeds undergraduate and postgraduate CollegeCompass exam, college, course, and cutoff data on startup.
3. In a second terminal, from the project root, install frontend dependencies and start Vite:

   ```sh
   npm install
   npm run dev
   ```

   Open `http://localhost:5174`. Its `/api` requests are proxied to the backend on port 8001.

For a production build, run `npm run build`; the FastAPI app serves the generated `dist` directory when available.

## Deploy with Supabase, Render, and Vercel

The frontend is a Vite app for Vercel, the API is a FastAPI web service for Render, and Supabase provides PostgreSQL. The backend creates its tables and seeds the CollegeCompass dataset at startup.

1. Create a Supabase project. In **Connect**, copy the PostgreSQL connection URI for the **Session pooler** and make sure it includes `sslmode=require`. Keep the URI private; it contains the database password.
2. Import this GitHub repository into Vercel with the repository root as the project root. `vercel.json` configures the Vite build. Note the deployed Vercel origin (for example, `https://monicaed.vercel.app`).
3. In Render, choose **New → Blueprint** and select this repository. `render.yaml` defines the FastAPI service. Set `DATABASE_URL` to the Supabase session-pooler URI and `FRONTEND_ORIGINS` to the exact Vercel origin, without a trailing slash. The API health check is available at `/api/health`.
4. After the Render service is live, copy its HTTPS URL (for example, `https://monicaed-api.onrender.com`) into the Vercel project's `VITE_API_BASE_URL` environment variable for Production and Preview. Redeploy Vercel after setting it.

`VITE_API_BASE_URL` may be left blank for local development; Vite then proxies `/api` requests to `http://localhost:8001`. The sample `.env.example` contains no credentials.

Prediction estimates use the bundled historical cutoff dataset and are guidance only, not a guarantee of admission. College and course availability, eligibility, fees, and counselling rules should be confirmed with the institution and current counselling authority.