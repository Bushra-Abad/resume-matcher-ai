# resume-matcher-ai

Reproducible synthetic data for a resume matcher. Runs on a laptop CPU with no API keys.
Requires Python 3.12 or newer. Installing needs internet access; running does not.

## Setup

1. Create and activate a virtual environment
   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Windows PowerShell: .venv\Scripts\Activate.ps1
   ```
2. Install pinned dependencies and the package
   ```bash
   pip install -r requirements.txt
   ```
3. Generate the data and run the tests
   ```bash
   python -m matcher.data_gen && pytest -q
   ```
   In Windows PowerShell 5, run the two commands separately.

## Output (`data/synthetic/`, not committed)

| File | Rows | Fields |
|---|---|---|
| `candidates.jsonl` | 300 | `candidate_id`, `city`, `years_exp`, `raw_skills`, `resume_text` |
| `jobs.jsonl` | 60 | `job_id`, `title`, `required_skills`, `preferred_skills`, `created_at` |
| `applications.jsonl` | 1,200 | `candidate_id`, `job_id`, `applied_at`, `shortlisted` |

## Design notes

- The seed defaults to 42 (`--seed` changes it). Dates are fixed (January to June 2026).
- A golden-hash test catches any change in output across runs or machines.
- `shortlisted` is a noisy function of required skills, preferred skills and experience.
  City has no influence on it.
- Data includes casing, whitespace and alias variants, duplicate skills and sparse fresh grads.

## Limitations

The data is synthetic, so model scores on it say nothing about real hiring performance.
Settings in `.env.example` are placeholders; the Week 1 code does not read them.
