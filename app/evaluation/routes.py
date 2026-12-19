
from fastapi import APIRouter, HTTPException

from app.evaluation.evaluator import run_evaluation

router = APIRouter(
    prefix="/evaluation",
    tags=["Evaluation"]
)


@router.get("/metrics")
def get_evaluation_metrics():
    """
    Run ESDF evaluation and return performance metrics.
    """

    try:
        results = run_evaluation()
        return {
            "status": "success",
            "message": "ESDF evaluation completed successfully",
            "evaluation": results
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Evaluation failed: {str(error)}"
        )
