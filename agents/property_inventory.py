"""Property inventory management for QuickKitAI real-estate agency."""

from __future__ import annotations

import csv
import json
import logging
import os
import sqlite3
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

logger = logging.getLogger("property_inventory")


@dataclass
class Property:
    property_id: str
    title: str
    project: str
    builder: str
    city: str
    locality: str
    property_type: str
    bhk: int
    area_sqft: int
    price_inr: float
    possession: str
    amenities: str
    source: str
    source_ref: str
    verified: int = 0
    available: int = 1
    notes: str = ""
    image_url: str = ""
    created_at: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class PropertyInventory:
    """SQLite-backed property inventory with verified-data boundaries."""

    SCHEMA = """
    CREATE TABLE IF NOT EXISTS properties (
        property_id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        project TEXT,
        builder TEXT,
        city TEXT NOT NULL,
        locality TEXT NOT NULL,
        property_type TEXT NOT NULL,
        bhk INTEGER NOT NULL,
        area_sqft INTEGER,
        price_inr REAL NOT NULL,
        possession TEXT,
        amenities TEXT,
        source TEXT NOT NULL,
        source_ref TEXT,
        verified INTEGER NOT NULL DEFAULT 0 CHECK (verified IN (0, 1)),
        available INTEGER NOT NULL DEFAULT 1 CHECK (available IN (0, 1)),
        notes TEXT,
        image_url TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_prop_city ON properties(city);
    CREATE INDEX IF NOT EXISTS idx_prop_locality ON properties(locality);
    CREATE INDEX IF NOT EXISTS idx_prop_bhk ON properties(bhk);
    CREATE INDEX IF NOT EXISTS idx_prop_price ON properties(price_inr);
    CREATE INDEX IF NOT EXISTS idx_prop_available ON properties(available, verified);
    """

    def __init__(self, db_path: Path | str = "data/property_inventory.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(self.SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def add(self, prop: Property) -> bool:
        if prop.verified and not prop.source_ref.strip():
            raise ValueError("Verified properties require source_ref")
        now = datetime.now(timezone.utc).isoformat()
        prop.created_at = prop.created_at or now
        prop.updated_at = now
        d = prop.to_dict()
        cols = ",".join(d.keys())
        placeholders = ",".join("?" * len(d))
        try:
            with self._connect() as conn:
                conn.execute(
                    f"INSERT OR REPLACE INTO properties ({cols}) VALUES ({placeholders})",
                    list(d.values()),
                )
            return True
        except sqlite3.Error as e:
            logger.error("Failed to add property %s: %s", prop.property_id, e)
            return False

    def get(self, property_id: str, *, verified_only: bool = True) -> Property | None:
        with self._connect() as conn:
            q = "SELECT * FROM properties WHERE property_id = ?"
            if verified_only:
                q += " AND verified = 1"
            row = conn.execute(q, (property_id,)).fetchone()
            return Property(**dict(row)) if row else None

    def list(
        self,
        *,
        verified_only: bool = True,
        available_only: bool = True,
        city: str | None = None,
        locality: str | None = None,
        bhk: int | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Property]:
        clauses: list[str] = []
        params: list[Any] = []
        if verified_only:
            clauses.append("verified = 1")
        if available_only:
            clauses.append("available = 1")
        if city:
            clauses.append("city = ?"); params.append(city)
        if locality:
            clauses.append("locality = ?"); params.append(locality)
        if bhk is not None:
            clauses.append("bhk = ?"); params.append(bhk)
        if min_price is not None:
            clauses.append("price_inr >= ?"); params.append(min_price)
        if max_price is not None:
            clauses.append("price_inr <= ?"); params.append(max_price)
        q = "SELECT * FROM properties"
        if clauses:
            q += " WHERE " + " AND ".join(clauses)
        q += " ORDER BY price_inr ASC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        with self._connect() as conn:
            rows = conn.execute(q, params).fetchall()
            return [Property(**dict(r)) for r in rows]

    def match(
        self,
        *,
        city: str | None = None,
        locality: str | None = None,
        bhk: int | None = None,
        min_budget: float | None = None,
        max_budget: float | None = None,
        property_type: str | None = None,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        """Return verified available properties matching explicit lead bounds with match reasons."""
        clauses = ["verified = 1", "available = 1"]
        params: list[Any] = []
        if city:
            clauses.append("city = ?"); params.append(city)
        if locality:
            clauses.append("locality = ?"); params.append(locality)
        if bhk is not None:
            clauses.append("bhk = ?"); params.append(bhk)
        if min_budget is not None:
            clauses.append("price_inr >= ?"); params.append(min_budget)
        if max_budget is not None:
            clauses.append("price_inr <= ?"); params.append(max_budget)
        if property_type:
            clauses.append("property_type = ?"); params.append(property_type)
        q = "SELECT * FROM properties WHERE " + " AND ".join(clauses)
        q += " ORDER BY price_inr ASC LIMIT ?"
        params.append(limit)
        results = []
        with self._connect() as conn:
            for row in conn.execute(q, params).fetchall():
                d = dict(row)
                reasons = []
                if city and d["city"].lower() == city.lower():
                    reasons.append("city_match")
                if locality and d["locality"].lower() == locality.lower():
                    reasons.append("locality_match")
                if bhk is not None and d["bhk"] == bhk:
                    reasons.append("bhk_match")
                if max_budget is not None and d["price_inr"] <= max_budget:
                    reasons.append("within_budget")
                d["match_reasons"] = reasons
                results.append(d)
        return results

    def set_availability(self, property_id: str, available: bool) -> bool:
        try:
            with self._connect() as conn:
                conn.execute(
                    "UPDATE properties SET available = ?, updated_at = ? WHERE property_id = ?",
                    (1 if available else 0, datetime.now(timezone.utc).isoformat(), property_id),
                )
            return True
        except sqlite3.Error:
            return False

    def set_verified(self, property_id: str, verified: bool, source_ref: str = "") -> bool:
        if verified and not source_ref:
            raise ValueError("Verified requires source_ref")
        try:
            with self._connect() as conn:
                conn.execute(
                    "UPDATE properties SET verified = ?, source_ref = ?, updated_at = ? WHERE property_id = ?",
                    (1 if verified else 0, source_ref, datetime.now(timezone.utc).isoformat(), property_id),
                )
            return True
        except sqlite3.Error:
            return False

    def stats(self) -> dict[str, Any]:
        with self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) FROM properties").fetchone()[0]
            verified = conn.execute("SELECT COUNT(*) FROM properties WHERE verified = 1").fetchone()[0]
            available = conn.execute("SELECT COUNT(*) FROM properties WHERE available = 1 AND verified = 1").fetchone()[0]
            avg_price = conn.execute("SELECT AVG(price_inr) FROM properties WHERE verified = 1").fetchone()[0]
            cities = [r[0] for r in conn.execute("SELECT DISTINCT city FROM properties ORDER BY city").fetchall()]
        return {
            "total": total,
            "verified": verified,
            "available": available,
            "avg_price_inr": round(avg_price or 0, 2),
            "cities": cities,
        }

    def import_csv(self, csv_path: Path | str, *, source: str = "import", verify: bool = False) -> dict[str, int]:
        """Import properties from a CSV file. Returns counts."""
        added = errors = 0
        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    prop = Property(
                        property_id=row.get("property_id", "").strip(),
                        title=row.get("title", "").strip(),
                        project=row.get("project", "").strip(),
                        builder=row.get("builder", "").strip(),
                        city=row.get("city", "").strip(),
                        locality=row.get("locality", "").strip(),
                        property_type=row.get("property_type", "residential").strip(),
                        bhk=int(row.get("bhk", 0)),
                        area_sqft=int(row.get("area_sqft", 0) or 0),
                        price_inr=float(row.get("price_inr", 0)),
                        possession=row.get("possession", "").strip(),
                        amenities=row.get("amenities", "").strip(),
                        source=source,
                        source_ref=row.get("source_ref", "").strip(),
                        verified=1 if verify else 0,
                        notes=row.get("notes", "").strip(),
                        image_url=row.get("image_url", "").strip(),
                    )
                    if self.add(prop):
                        added += 1
                    else:
                        errors += 1
                except (ValueError, KeyError) as e:
                    logger.warning("Skipping row: %s", e)
                    errors += 1
        return {"added": added, "errors": errors}

    def load_sample_data(self, *, overwrite: bool = False) -> int:
        """Load built-in sample inventory for demos and testing."""
        sample = [
            Property("P001", "3BHK Premium Apartment", "Skyline Towers", "Skyline Group", "Bhubaneswar", "Patrapada", "apartment", 3, 1800, 8500000, "2027-06", "gym, pool, parking", "sample", "sample_data", 1, 1, "Corner unit with garden view"),
            Property("P002", "2BHK Modern Flat", "Green Valley", "Valley Constructions", "Bhubaneswar", "Sahid Nagar", "apartment", 2, 1200, 5200000, "2026-12", "gym, security", "sample", "sample_data", 1, 1, "Ready to move"),
            Property("P003", "4BHK Villa", "Royal Gardens", "Royal Builders", "Bhubaneswar", "Patia", "villa", 4, 2800, 14500000, "2027-03", "garden, pool, modular kitchen", "sample", "sample_data", 1, 1, "Premium gated community"),
            Property("P004", "2BHK Compact", "City Heights", "City Developers", "Cuttack", "Bidanasi", "apartment", 2, 1050, 3800000, "2026-09", "parking, security", "sample", "sample_data", 1, 1, "Affordable option"),
            Property("P005", "3BHK Spacious", "Lakeview Residency", "Lakeview Corp", "Bhubaneswar", "Nayapalli", "apartment", 3, 1650, 7200000, "2027-01", "lake view, gym, parking", "sample", "sample_data", 1, 1, "Lake facing units"),
            Property("P006", "1BHK Studio", "Metro Homes", "Metro Group", "Bhubaneswar", "Unit-4", "studio", 1, 650, 2400000, "2026-08", "security, power backup", "sample", "sample_data", 1, 1, "Ideal for singles"),
            Property("P007", "3BHK Penthouse", "Imperial Square", "Imperial Builders", "Puri", "Swargadwar", "penthouse", 3, 2200, 11000000, "2027-09", "terrace, sea view, modular kitchen", "sample", "sample_data", 1, 1, "Sea facing penthouse"),
            Property("P008", "2BHK New Project", "Future Towers", "Future Constructions", "Bhubaneswar", "Chandrasekharpur", "apartment", 2, 1150, 4500000, "2028-03", "gym, parking, rooftop garden", "sample", "sample_data", 0, 1, "Under construction"),
        ]
        count = 0
        for prop in sample:
            if overwrite or not self.get(prop.property_id, verified_only=False):
                if self.add(prop):
                    count += 1
        return count

    def export_csv(self, csv_path: Path | str) -> int:
        props = self.list(verified_only=False, available_only=False, limit=10000)
        if not props:
            return 0
        fieldnames = list(props[0].to_dict().keys())
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for p in props:
                writer.writerow(p.to_dict())
        return len(props)
