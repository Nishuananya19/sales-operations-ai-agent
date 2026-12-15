
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.agent import answer_question
from backend.data_loader import (
    get_sales_summary,
    get_overdue_follow_ups,
    get_salesperson_performance,
    get_salesperson_performance_report,
    get_customer_recommendation,
)
from backend.date_manager import (
    propose_date_change,
    approve_date_change,
    reject_date_change,
)
from backend.llm_service import (
    DEMO_MODE,
    OPENAI_MODEL,
)


app = FastAPI(
    title="Sales Operations AI Agent",
    description="Evidence-based sales operations assistant",
    version="1.0.0",
)


# Allow React frontend on localhost and 127.0.0.1
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class QuestionRequest(BaseModel):
    question: str


class DateChangeRequest(BaseModel):
    record_id: str
    proposed_date: str



@app.get("/")
def home():
    return {
        "message": "Welcome to Sales Operations AI Agent"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "message": "Backend is running successfully",
    }



@app.get("/config")
def application_config():
    return {
        "demo_mode": DEMO_MODE,
        "mode": "demo" if DEMO_MODE else "openai",
        "model": None if DEMO_MODE else OPENAI_MODEL,
    }


# --------------------------------------------------
# SALES DATA ENDPOINTS
# --------------------------------------------------

@app.get("/sales/summary")
def sales_summary():
    return get_sales_summary()


@app.get("/sales/overdue")
def overdue_follow_ups():
    return get_overdue_follow_ups()


@app.get("/sales/performance")
def salesperson_performance():
    return get_salesperson_performance()


@app.get("/sales/performance/report")
def salesperson_performance_report():
    return get_salesperson_performance_report()


@app.get("/sales/recommendation/{customer_name}")
def customer_recommendation(customer_name: str):
    return get_customer_recommendation(customer_name)


# --------------------------------------------------
# SALES AI ASSISTANT
# --------------------------------------------------

@app.post("/ask")
def ask_agent(request: QuestionRequest):

    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty",
        )

    try:
        return answer_question(request.question)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Unable to process the question.",
        )



@app.post("/sales/date-change/propose")
def propose_date(request: DateChangeRequest):

    result = propose_date_change(
        request.record_id,
        request.proposed_date,
    )

    if "error" in result:
        raise HTTPException(
            status_code=400,
            detail=result["error"],
        )

    return result


@app.post("/sales/date-change/approve/{record_id}")
def approve_date(record_id: str):

    result = approve_date_change(record_id)

    if "error" in result:
        raise HTTPException(
            status_code=400,
            detail=result["error"],
        )

    return result


@app.post("/sales/date-change/reject/{record_id}")
def reject_date(record_id: str):

    result = reject_date_change(record_id)

    if "error" in result:
        raise HTTPException(
            status_code=400,
            detail=result["error"],
        )

    return result
