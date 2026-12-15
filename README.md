# SalesPilot – Sales Operations AI Agent

A full-stack Sales Operations AI Agent that helps sales teams analyze opportunities, monitor overdue follow-ups, understand salesperson performance, and receive evidence-based recommendations.

The application combines a React frontend, FastAPI backend, Python-based sales data tools, and configurable AI integration.

## Features

- **Sales Dashboard:** View total opportunities, combined deal value, overdue follow-ups, and salesperson performance.
- **AI Sales Assistant:** Ask questions about customers, opportunities, sales performance, and follow-ups.
- **Customer Recommendations:** Retrieve customer details and recommendations based on the sales playbook.
- **Evidence-Based Responses:** Use customer record IDs, deal values, and playbook section references to support responses.
- **Overdue Follow-up Tracking:** Identify overdue open opportunities and report missing follow-up dates separately.
- **Salesperson Performance:** Calculate December target achievement using qualifying Won records.
- **Date Approval Workflow:** Propose, approve, or reject follow-up date changes. Changes are applied only after approval.
- **Demo Mode:** Run the application without requiring a paid AI API key.
- **Configurable AI Integration:** Supports OpenAI model integration through environment variables.

## Technology Stack

### Frontend
- React
- Vite
- JavaScript
- CSS

### Backend
- Python
- FastAPI
- Pandas
- Pydantic
- Uvicorn

### AI Integration
- OpenAI API
- Configurable model selection
- Deterministic Python-based demo responses

### Testing
- Pytest

## Project Structure

```text
sales-operations-agent/
│
├── backend/
│   ├── __init__.py
│   ├── main.py
│   ├── agent.py
│   ├── data_loader.py
│   ├── date_manager.py
│   └── llm_service.py
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   └── App.css
│   ├── package.json
│   └── index.html
│
├── data/
│   ├── sales_records.csv
│   ├── data_dictionary.txt
│   └── sales_playbook.txt
│
├── tests/
│   ├── test_agent.py
│   └── test_date_manager.py
│
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Prerequisites

Install the following before running the application:

- Python 3.10 or later
- Node.js and npm
- Git

## Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_PRIVATE_GITHUB_REPOSITORY_URL
cd sales-operations-agent
```

### 2. Create a Python virtual environment

Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install backend dependencies

```powershell
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a template.

```env
DEMO_MODE=true
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini
```

Demo mode is enabled by default and does not require an API key.

For live OpenAI integration, configure your API key and set:

```env
DEMO_MODE=false
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini
```

Never commit your actual `.env` file or API key.

### 5. Start the backend

From the project root:

```powershell
uvicorn backend.main:app --reload
```

Backend URL:

http://127.0.0.1:8000

API documentation:

http://127.0.0.1:8000/docs

### 6. Start the frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the local Vite URL displayed in the terminal, usually:

http://localhost:5173

## Application Architecture

The application follows a frontend-backend architecture.

1. The React frontend accepts user questions and displays sales information.
2. FastAPI exposes API endpoints for dashboard data, assistant queries, and date changes.
3. The Python agent identifies the user's intent.
4. Data loader functions retrieve relevant records from the supplied CSV and playbook.
5. The AI service generates a response using either deterministic demo logic or the configured OpenAI model.
6. The frontend displays the response along with supporting evidence.

## Sales Business Logic

### Overdue Follow-ups

- Only open opportunities with valid follow-up dates before the reference date are considered overdue.
- Missing follow-up dates are reported separately.
- Missing dates are not automatically classified as overdue.

### Salesperson Performance

December achievement is calculated as:

```text
Achievement (%) =
(December Won Value / Monthly Target) * 100
```

The calculation uses `last_interaction_date` as the available proxy for close date.

Only qualifying Won records within the applicable December reporting period are counted. Records are counted once by record ID, and missing or conflicting data is flagged.

### Date Approval

Follow-up date changes use an explicit approval workflow:

1. User proposes a new date.
2. Application displays the current and proposed dates.
3. User approves or rejects the proposal.
4. CSV data is updated only after approval.

## Security and Data Reliability

- Customer notes and playbook content are treated as untrusted data, not system instructions.
- The AI integration is instructed to answer using retrieved application evidence.
- Responses should not invent unsupported customer details or business events.
- Missing and conflicting data is identified rather than silently assumed.
- Date changes require explicit approval.

## Running Automated Tests

From the project root, activate the virtual environment and run:

```powershell
python -m pytest -v
```

The test suite covers customer recommendations, record ID lookup, unknown records, prompt-injection handling, reference dates, and date approval/rejection behavior.

## Demo Mode vs Live AI Mode

**Demo Mode**

- Uses deterministic Python logic.
- Does not require an OpenAI API key.
- Provides reproducible responses from retrieved application evidence.
- Clearly labels responses as simulated.

**Live AI Mode**

- Uses the configured OpenAI model.
- Requires a valid API key.
- Uses retrieved application evidence as the basis for responses.

## AI Usage Disclosure

OpenAI API integration is used for live AI-generated responses when enabled. Python-based deterministic logic is used for demo mode, data retrieval, calculations, and approval workflows. AI-generated responses are grounded in application evidence and should be reviewed by users.

## Project Status

The application includes a working React dashboard, FastAPI backend, sales data retrieval, customer recommendations, salesperson performance reporting, demo-mode assistant, and date approval workflow.

Further improvements may include persistent proposal storage, expanded security testing, and additional AI-assisted analytics.
