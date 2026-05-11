"""
database.py — MongoDB connection, seeding, and query helpers
"""

import os
import random
from datetime import datetime, timedelta

import pandas as pd
from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import ConnectionFailure

load_dotenv()

# ── Config ────────────────────────────────────────────────────────────────
MONGO_URI        = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME          = os.getenv("DB_NAME", "hr_analytics")
COLLECTION_NAME  = os.getenv("COLLECTION_NAME", "employees")


# ── Connection ─────────────────────────────────────────────────────────────
def get_client() -> MongoClient:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")          # raises ConnectionFailure if down
    return client


def get_collection():
    client = get_client()
    return client[DB_NAME][COLLECTION_NAME]


# ── Seed Data ──────────────────────────────────────────────────────────────
DEPARTMENTS  = ["Engineering", "Sales", "HR", "Finance", "Marketing", "Operations", "IT"]
POSITIONS    = ["Junior", "Mid", "Senior", "Manager", "Director"]
GENDERS      = ["Male", "Female"]
EDUCATIONS   = ["High School", "Bachelor", "Master", "PhD"]
STATUSES     = ["Active", "Resigned", "Terminated", "Retired"]
SATISFACTIONS = ["Low", "Medium", "High", "Very High"]

BASE_SALARIES = {
    "Junior": 40000, "Mid": 60000, "Senior": 85000,
    "Manager": 110000, "Director": 150000
}

DEPT_WEIGHTS    = [0.25, 0.20, 0.08, 0.12, 0.12, 0.13, 0.10]
POS_WEIGHTS     = [0.30, 0.30, 0.20, 0.15, 0.05]
STATUS_WEIGHTS  = [0.77, 0.15, 0.05, 0.03]
SAT_WEIGHTS     = [0.15, 0.30, 0.35, 0.20]
EDU_WEIGHTS     = [0.10, 0.45, 0.35, 0.10]


def _weighted_choice(options, weights):
    return random.choices(options, weights=weights, k=1)[0]


def generate_employee(idx: int) -> dict:
    random.seed(idx)
    dept      = _weighted_choice(DEPARTMENTS, DEPT_WEIGHTS)
    position  = _weighted_choice(POSITIONS, POS_WEIGHTS)
    gender    = random.choice(GENDERS)
    education = _weighted_choice(EDUCATIONS, EDU_WEIGHTS)
    age       = random.randint(22, 62)
    experience = max(0, min(age - 22 + random.randint(-3, 3), 40))
    salary    = max(30000, min(200000,
                    BASE_SALARIES[position] + random.randint(-8000, 8000)))
    status    = _weighted_choice(STATUSES, STATUS_WEIGHTS)
    tenure    = random.randint(1, 20)
    perf      = round(max(1.0, min(5.0, random.gauss(3.2, 0.7))), 1)
    absent    = random.randint(0, 30)
    training  = random.randint(0, 80)
    sat       = _weighted_choice(SATISFACTIONS, SAT_WEIGHTS)
    promoted  = random.choice(["Yes", "No"])
    overtime  = "Yes" if random.random() < 0.3 else "No"
    hire_year = random.randint(2005, 2023)
    hire_date = datetime(hire_year, random.randint(1, 12), random.randint(1, 28))

    return {
        "employee_id":      f"EMP{str(idx).zfill(4)}",
        "department":       dept,
        "position":         position,
        "gender":           gender,
        "education":        education,
        "age":              age,
        "experience_years": experience,
        "salary":           salary,
        "status":           status,
        "tenure_years":     tenure,
        "performance_score": perf,
        "absent_days":      absent,
        "training_hours":   training,
        "job_satisfaction": sat,
        "promoted":         promoted,
        "overtime":         overtime,
        "hire_year":        hire_year,
        "hire_date":        hire_date,
        "created_at":       datetime.utcnow(),
    }


def seed_database(n: int = 1000, force: bool = False) -> int:
    """Insert n synthetic employees. Returns count inserted."""
    col = get_collection()

    if not force and col.count_documents({}) >= n:
        return 0

    col.drop()
    docs = [generate_employee(i) for i in range(1, n + 1)]
    col.insert_many(docs)

    # Create useful indexes
    col.create_index([("department", ASCENDING)])
    col.create_index([("status", ASCENDING)])
    col.create_index([("position", ASCENDING)])
    col.create_index([("salary", DESCENDING)])
    col.create_index([("performance_score", DESCENDING)])

    return len(docs)


# ── Query Helpers ──────────────────────────────────────────────────────────

def fetch_all(filters: dict = None) -> pd.DataFrame:
    """Return all employees matching optional filters as a DataFrame."""
    col   = get_collection()
    query = _build_query(filters or {})
    docs  = list(col.find(query, {"_id": 0}))
    return pd.DataFrame(docs) if docs else pd.DataFrame()


def _build_query(filters: dict) -> dict:
    query = {}
    if filters.get("department") and filters["department"] != "All":
        query["department"] = filters["department"]
    if filters.get("status") and filters["status"] != "All":
        query["status"] = filters["status"]
    if filters.get("gender") and filters["gender"] != "All":
        query["gender"] = filters["gender"]
    if filters.get("position") and filters["position"] != "All":
        query["position"] = filters["position"]
    sal = filters.get("salary_range")
    if sal:
        query["salary"] = {"$gte": sal[0], "$lte": sal[1]}
    return query


def get_kpis(filters: dict = None) -> dict:
    col   = get_collection()
    query = _build_query(filters or {})

    pipeline = [
        {"$match": query},
        {"$group": {
            "_id": None,
            "total":       {"$sum": 1},
            "avg_salary":  {"$avg": "$salary"},
            "avg_perf":    {"$avg": "$performance_score"},
            "avg_tenure":  {"$avg": "$tenure_years"},
            "avg_absent":  {"$avg": "$absent_days"},
            "avg_training":{"$avg": "$training_hours"},
            "promoted":    {"$sum": {"$cond": [{"$eq": ["$promoted","Yes"]}, 1, 0]}},
            "attrition":   {"$sum": {"$cond": [{"$in": ["$status", ["Resigned","Terminated"]]}, 1, 0]}},
        }}
    ]
    result = list(col.aggregate(pipeline))
    if not result:
        return {}
    r = result[0]
    r["attrition_rate"] = round(r["attrition"] / r["total"] * 100, 1) if r["total"] else 0
    r["promotion_rate"] = round(r["promoted"]  / r["total"] * 100, 1) if r["total"] else 0
    return r


def get_dept_breakdown(filters: dict = None) -> pd.DataFrame:
    col   = get_collection()
    query = _build_query(filters or {})
    pipeline = [
        {"$match": query},
        {"$group": {
            "_id":        "$department",
            "count":      {"$sum": 1},
            "avg_salary": {"$avg": "$salary"},
            "avg_perf":   {"$avg": "$performance_score"},
            "attrition":  {"$sum": {"$cond": [{"$in": ["$status",["Resigned","Terminated"]]}, 1, 0]}},
        }},
        {"$sort": {"count": -1}}
    ]
    docs = list(col.aggregate(pipeline))
    df   = pd.DataFrame(docs).rename(columns={"_id": "department"})
    if not df.empty:
        df["attrition_rate"] = (df["attrition"] / df["count"] * 100).round(1)
        df["avg_salary"]     = df["avg_salary"].round(0).astype(int)
        df["avg_perf"]       = df["avg_perf"].round(2)
    return df


def get_position_breakdown(filters: dict = None) -> pd.DataFrame:
    col   = get_collection()
    query = _build_query(filters or {})
    pos_order = ["Junior", "Mid", "Senior", "Manager", "Director"]
    pipeline = [
        {"$match": query},
        {"$group": {
            "_id":        "$position",
            "count":      {"$sum": 1},
            "avg_salary": {"$avg": "$salary"},
            "avg_perf":   {"$avg": "$performance_score"},
        }}
    ]
    docs = list(col.aggregate(pipeline))
    df   = pd.DataFrame(docs).rename(columns={"_id": "position"})
    if not df.empty:
        df["position"] = pd.Categorical(df["position"], categories=pos_order, ordered=True)
        df = df.sort_values("position")
        df["avg_salary"] = df["avg_salary"].round(0).astype(int)
        df["avg_perf"]   = df["avg_perf"].round(2)
    return df


def get_status_distribution(filters: dict = None) -> pd.DataFrame:
    col   = get_collection()
    query = _build_query(filters or {})
    pipeline = [
        {"$match": query},
        {"$group": {"_id": "$status", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    docs = list(col.aggregate(pipeline))
    return pd.DataFrame(docs).rename(columns={"_id": "status"})


def get_gender_salary(filters: dict = None) -> pd.DataFrame:
    col   = get_collection()
    query = _build_query(filters or {})
    pos_order = ["Junior", "Mid", "Senior", "Manager", "Director"]
    pipeline = [
        {"$match": query},
        {"$group": {
            "_id": {"position": "$position", "gender": "$gender"},
            "avg_salary": {"$avg": "$salary"},
            "count":      {"$sum": 1},
        }}
    ]
    docs = list(col.aggregate(pipeline))
    rows = [{"position": d["_id"]["position"], "gender": d["_id"]["gender"],
             "avg_salary": round(d["avg_salary"]), "count": d["count"]} for d in docs]
    df = pd.DataFrame(rows)
    if not df.empty:
        df["position"] = pd.Categorical(df["position"], categories=pos_order, ordered=True)
        df = df.sort_values("position")
    return df


def get_hiring_trend(filters: dict = None) -> pd.DataFrame:
    col   = get_collection()
    query = _build_query(filters or {})
    pipeline = [
        {"$match": query},
        {"$group": {"_id": "$hire_year", "count": {"$sum": 1}}},
        {"$sort": {"_id": 1}}
    ]
    docs = list(col.aggregate(pipeline))
    return pd.DataFrame(docs).rename(columns={"_id": "year"})


def get_satisfaction_perf(filters: dict = None) -> pd.DataFrame:
    col   = get_collection()
    query = _build_query(filters or {})
    sat_order = ["Low", "Medium", "High", "Very High"]
    pipeline = [
        {"$match": query},
        {"$group": {
            "_id":      "$job_satisfaction",
            "avg_perf": {"$avg": "$performance_score"},
            "count":    {"$sum": 1},
            "attrition":{"$sum": {"$cond": [{"$in": ["$status",["Resigned","Terminated"]]}, 1, 0]}},
        }}
    ]
    docs = list(col.aggregate(pipeline))
    df   = pd.DataFrame(docs).rename(columns={"_id": "satisfaction"})
    if not df.empty:
        df["satisfaction"] = pd.Categorical(df["satisfaction"], categories=sat_order, ordered=True)
        df = df.sort_values("satisfaction")
        df["avg_perf"] = df["avg_perf"].round(2)
        df["attrition_rate"] = (df["attrition"] / df["count"] * 100).round(1)
    return df


def get_age_distribution(filters: dict = None) -> pd.DataFrame:
    col   = get_collection()
    query = _build_query(filters or {})
    pipeline = [
        {"$match": query},
        {"$bucket": {
            "groupBy": "$age",
            "boundaries": [20, 25, 30, 35, 40, 45, 50, 55, 60, 65],
            "default": "65+",
            "output": {"count": {"$sum": 1}}
        }}
    ]
    docs = list(col.aggregate(pipeline))
    rows = [{"age_group": f"{d['_id']}-{d['_id']+4}" if isinstance(d['_id'], int) else "65+",
             "count": d["count"]} for d in docs]
    return pd.DataFrame(rows)


def get_employees_table(filters: dict = None, limit: int = 100) -> pd.DataFrame:
    col   = get_collection()
    query = _build_query(filters or {})
    docs  = list(col.find(query, {
        "_id": 0, "employee_id": 1, "department": 1, "position": 1,
        "gender": 1, "age": 1, "salary": 1, "performance_score": 1,
        "status": 1, "tenure_years": 1, "job_satisfaction": 1,
        "education": 1, "hire_year": 1
    }).limit(limit))
    return pd.DataFrame(docs) if docs else pd.DataFrame()


def add_employee(doc: dict) -> str:
    col = get_collection()
    # Auto-generate ID
    last = col.find_one(sort=[("employee_id", DESCENDING)])
    next_id = int(last["employee_id"].replace("EMP","")) + 1 if last else 1
    doc["employee_id"] = f"EMP{str(next_id).zfill(4)}"
    doc["created_at"]  = datetime.utcnow()
    col.insert_one(doc)
    return doc["employee_id"]


def update_employee(employee_id: str, updates: dict) -> int:
    col = get_collection()
    result = col.update_one({"employee_id": employee_id}, {"$set": updates})
    return result.modified_count


def delete_employee(employee_id: str) -> int:
    col = get_collection()
    result = col.delete_one({"employee_id": employee_id})
    return result.deleted_count
