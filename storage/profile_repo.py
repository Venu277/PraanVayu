"""Repository for persisting, retrieving, and migrating household profiles."""

import json
import logging
from datetime import datetime
from typing import Any

from backend.models.profile import HouseholdMember, Profile, ProfileCreate, get_member_rules
from storage.database import get_connection, init_db

logger = logging.getLogger("praanvayu.profile_repo")


def migrate_member_data(m: dict[str, Any]) -> dict[str, Any]:
    """
    Migrate legacy member data to canonical age bands and drop invalid conditions.
    Old format mappings:
      - 'under_5', 'infant', 'toddler' -> child + under_5=True
      - '5_to_17' -> teen
      - '18_to_64' -> adult
      - 'over_65', 'elderly' -> elder
    Any condition not allowed for the resolved band is silently dropped.
    """
    raw_band = str(m.get("age_band", "")).lower().strip()
    under_5 = bool(m.get("under_5", False))

    if raw_band in ["under_5", "infant", "toddler"]:
        new_band = "child"
        under_5 = True
    elif raw_band in ["child", "0_to_12"]:
        new_band = "child"
    elif raw_band in ["5_to_17", "teen", "13_to_18"]:
        new_band = "teen"
        under_5 = False
    elif raw_band in ["18_to_64", "adult", "19_to_64"]:
        new_band = "adult"
        under_5 = False
    elif raw_band in ["over_65", "elder", "elderly"]:
        new_band = "elder"
        under_5 = False
    else:
        new_band = "adult"
        under_5 = False

    rules = get_member_rules()
    band_rule = next((b for b in rules["age_bands"] if b["id"] == new_band), None)
    allowed = set(band_rule["allowed_conditions"]) if band_rule else set()

    # Drop any condition not permitted for this age band
    raw_conditions = m.get("conditions", [])
    valid_conditions = []
    for c in raw_conditions:
        c_str = str(c).lower().strip()
        if c_str in allowed:
            valid_conditions.append(c_str)

    label = m.get("label") or new_band.capitalize()
    nickname = m.get("nickname")

    return {
        "age_band": new_band,
        "conditions": valid_conditions,
        "under_5": under_5 if new_band == "child" else False,
        "nickname": nickname,
        "label": label,
    }


class ProfileRepository:
    def __init__(self, db_path: str | None = None):
        self.db_path = db_path
        init_db(db_path)
        self.migrate_legacy_profiles()

    def migrate_legacy_profiles(self) -> None:
        """Scan SQLite database and update legacy profile member formats."""
        conn = get_connection(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id, members FROM profiles")
            rows = cursor.fetchall()
            for r in rows:
                p_id = r["id"]
                try:
                    members_data = json.loads(r["members"])
                    migrated = [migrate_member_data(m) for m in members_data]
                    # Ensure at least 1 member
                    if not migrated:
                        migrated = [
                            {
                                "age_band": "adult",
                                "conditions": [],
                                "under_5": False,
                                "label": "Adult 1",
                            }
                        ]
                    migrated_json = json.dumps(migrated)
                    if migrated_json != r["members"]:
                        with conn:
                            conn.execute(
                                "UPDATE profiles SET members = ? WHERE id = ?",
                                (migrated_json, p_id),
                            )
                except Exception as e:
                    logger.warning("Error migrating profile %s: %s", p_id, e)
        finally:
            conn.close()

    def _row_to_profile(self, row) -> Profile:
        members_data = json.loads(row["members"])
        migrated = [migrate_member_data(m) for m in members_data]
        if not migrated:
            migrated = [
                {"age_band": "adult", "conditions": [], "under_5": False, "label": "Adult 1"}
            ]
        members = [HouseholdMember(**m) for m in migrated]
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
            updated_at=row["updated_at"],
        )

    def create(self, profile_data: ProfileCreate) -> Profile:
        profile = Profile(**profile_data.model_dump())
        conn = get_connection(self.db_path)
        try:
            with conn:
                conn.execute(
                    """
                    INSERT INTO profiles (
                        id, city, lat, lon, members, home_type, cooking_fuel,
                        commute_mode, commute_km, work_from_home, owns_purifier,
                        owns_masks, language, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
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
                        profile.updated_at,
                    ),
                )
            return profile
        finally:
            conn.close()

    def get(self, profile_id: str) -> Profile | None:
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

    def update(self, profile_id: str, profile_data: ProfileCreate) -> Profile | None:
        now = datetime.utcnow().isoformat()
        conn = get_connection(self.db_path)
        try:
            with conn:
                cursor = conn.execute(
                    """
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
                """,
                    (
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
                        profile_id,
                    ),
                )
                if cursor.rowcount == 0:
                    return None
            return self.get(profile_id)
        finally:
            conn.close()

    def list_all(self, limit: int = 50) -> list[Profile]:
        conn = get_connection(self.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM profiles ORDER BY created_at DESC LIMIT ?", (limit,))
            rows = cursor.fetchall()
            return [self._row_to_profile(r) for r in rows]
        finally:
            conn.close()
