"""Repository for persisting and retrieving household profiles."""
import json
from datetime import datetime
from typing import List, Optional
from backend.models.profile import Profile, ProfileCreate, HouseholdMember
from storage.database import get_connection, init_db

class ProfileRepository:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path
        init_db(db_path)

    def _row_to_profile(self, row) -> Profile:
        members_data = json.loads(row["members"])
        members = [HouseholdMember(**m) for m in members_data]
        return Profile(
            id=row["id"],
            city=row["city"],
            lat=row["lat"],
            lon=row["lon"],
            members=members,
            home_type=row["home_type"],
            cooking_fuel=row["cooking_fuel"],
            commute_mode=row["commute_mode"],
            commute_km=row["commute_km"],
            work_from_home=bool(row["work_from_home"]),
            owns_purifier=bool(row["owns_purifier"]),
            owns_masks=bool(row["owns_masks"]),
            language=row["language"],
            created_at=row["created_at"],
            updated_at=row["updated_at"]
        )

    def create(self, profile_data: ProfileCreate) -> Profile:
        profile = Profile(**profile_data.model_dump())
        conn = get_connection(self.db_path)
        try:
            with conn:
                conn.execute("""
                    INSERT INTO profiles (
                        id, city, lat, lon, members, home_type, cooking_fuel,
                        commute_mode, commute_km, work_from_home, owns_purifier,
                        owns_masks, language, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    profile.id,
                    profile.city,
                    profile.lat,
                    profile.lon,
                    json.dumps([m.model_dump() for m in profile.members]),
                    profile.home_type,
                    profile.cooking_fuel,
                    profile.commute_mode,
                    profile.commute_km,
                    1 if profile.work_from_home else 0,
                    1 if profile.owns_purifier else 0,
                    1 if profile.owns_masks else 0,
                    profile.language,
                    profile.created_at,
                    profile.updated_at
                ))
            return profile
        finally:
            conn.close()

    def get(self, profile_id: str) -> Optional[Profile]:
        conn = get_connection(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM profiles WHERE id = ?", (profile_id,))
            row = cursor.fetchone()
            if not row:
                return None
            return self._row_to_profile(row)
        finally:
            conn.close()

    def update(self, profile_id: str, profile_data: ProfileCreate) -> Optional[Profile]:
        now = datetime.utcnow().isoformat()
        conn = get_connection(self.db_path)
        try:
            with conn:
                cursor = conn.execute("""
                    UPDATE profiles SET
                        city = ?,
                        lat = ?,
                        lon = ?,
                        members = ?,
                        home_type = ?,
                        cooking_fuel = ?,
                        commute_mode = ?,
                        commute_km = ?,
                        work_from_home = ?,
                        owns_purifier = ?,
                        owns_masks = ?,
                        language = ?,
                        updated_at = ?
                    WHERE id = ?
                """, (
                    profile_data.city,
                    profile_data.lat,
                    profile_data.lon,
                    json.dumps([m.model_dump() for m in profile_data.members]),
                    profile_data.home_type,
                    profile_data.cooking_fuel,
                    profile_data.commute_mode,
                    profile_data.commute_km,
                    1 if profile_data.work_from_home else 0,
                    1 if profile_data.owns_purifier else 0,
                    1 if profile_data.owns_masks else 0,
                    profile_data.language,
                    now,
                    profile_id
                ))
                if cursor.rowcount == 0:
                    return None
            return self.get(profile_id)
        finally:
            conn.close()

    def list_all(self, limit: int = 50) -> List[Profile]:
        conn = get_connection(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM profiles ORDER BY created_at DESC LIMIT ?", (limit,))
            rows = cursor.fetchall()
            return [self._row_to_profile(r) for r in rows]
        finally:
            conn.close()
