# Test\backend\schemas.py
from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional

class UserBase(BaseModel):
    username: str
    email: EmailStr

    @field_validator('email')
    @classmethod
    def validate_email_domain(cls, v: str):
        domain = v.split('@')[-1]
        if len(domain.split('.')[0]) < 3:
            raise ValueError('Email domain name is too short. Use a proper email like @gmail.com')
        return v

class UserCreate(UserBase):
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

class User(UserBase):
    id: int

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None
