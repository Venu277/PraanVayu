"""Member rules API routes."""
from typing import Dict, Any
from fastapi import APIRouter
from backend.models.profile import get_member_rules

router = APIRouter(prefix="/api/member-rules", tags=["Member Rules"])

@router.get("", response_model=Dict[str, Any])
async def get_member_rules_endpoint():
    """
    Retrieve canonical age bands and allowed conditions matrix.
    Single source of truth loaded from /data/member_rules.json.
    """
    return get_member_rules()
