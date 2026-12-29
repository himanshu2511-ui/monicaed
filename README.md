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

Prediction estimates use the bundled historical cutoff dataset and are guidance only, not a guarantee of admission. College and course availability, eligibility, fees, and counselling rules should be confirmed with the institution and current counselling authority.