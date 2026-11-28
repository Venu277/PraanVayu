"""Household profile API routes."""
from typing import Optional, List
from fastapi import APIRouter, HTTPException, Path
from backend.models.profile import Profile, ProfileCreate
from storage.profile_repo import ProfileRepository

router = APIRouter(prefix="/api/profile", tags=["Profile"])
profile_repo = ProfileRepository()

@router.post("", response_model=Profile)
async def create_or_update_profile(profile_data: ProfileCreate, profile_id: Optional[str] = None):
    """
    Create a new household profile, or update an existing one if profile_id is supplied.
    Coordinates are rounded to 2 decimal places to protect user privacy.
    """
    if profile_id:
        existing = profile_repo.get(profile_id)
        if existing:
            updated = profile_repo.update(profile_id, profile_data)
            if updated:
                return updated
    new_profile = profile_repo.create(profile_data)
    return new_profile

@router.get("/{profile_id}", response_model=Profile)
async def get_profile(profile_id: str = Path(..., description="Unique profile identifier")):
    """Retrieve an existing household profile by ID."""
    profile = profile_repo.get(profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile

@router.get("", response_model=List[Profile])
async def list_profiles():
    """List recent household profiles."""
    return profile_repo.list_all(limit=20)
