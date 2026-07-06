from pydantic import BaseModel, EmailStr


class AdminChangeEmailSerializer(BaseModel):
    new_email: EmailStr


class AddChallengeToCourseSerializer(BaseModel):
    challenge_id: str
