from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class UserSessionData(BaseModel):
    id: int
    name: str
    email: str
    roles: list[str]

    @property
    def is_admin(self) -> bool:
        return "ADMIN" in self.roles

    @property
    def is_coordenador(self) -> bool:
        return "COORDENADOR" in self.roles or self.is_admin

    @property
    def is_calculista(self) -> bool:
        return "CALCULISTA" in self.roles

    @property
    def is_revisor(self) -> bool:
        return "REVISOR" in self.roles
