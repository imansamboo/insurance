from pydantic import BaseModel
from typing import Dict


class InsuranceDateData(BaseModel):
    years: int
    months: int
    days: int


class ActiveInsuranceData(BaseModel):
    salary: Dict[str, int]
    working_day: Dict[str, int]
    total_working_days: int
    last_salary: int
    last_salary_date: str

class RetiredInsuranceData(BaseModel):
    insurance_record: InsuranceDateData
    gross_amount: int


class ActiveInsuranceResponse(BaseModel):
    error_code: str
    error_message: str
    data: ActiveInsuranceData


class InsuranceResponse(BaseModel):
    error_code: str
    error_message: str
    data: RetiredInsuranceData