from pydantic import BaseModel
from typing import Dict


class InsuranceRecord(BaseModel):
    years: int
    months: int
    days: int

class ActiveInsuranceResponse(BaseModel):
    salary: Dict[str, int]         # e.g., "1382-12": 2508642
    working_day: Dict[str, int]    # e.g., "1382-01": 19
    total_working_days: int
    last_salary: int
    last_salary_date: str

class InsuranceResponse(BaseModel):
    gross_amount: int
    insurance_record: InsuranceRecord