from pydantic import BaseModel, EmailStr, Field, ConfigDict

class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=72)

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class TradeIn(BaseModel):
    symbol: str = Field(min_length=2, max_length=40)
    side: str
    quantity: float = Field(gt=0, le=100000000)

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    subscription_status: str
