from pydantic import BaseModel
from pydantic import Field

class Feature2Response(BaseModel):
    key_features: list[str] = Field(description="해당 앱의 주요 기능 최대 5가지")
    common_points: list[str] = Field(description="아이디어와 앱 설명의 공통점 최대 5가지")
    differences: list[str] = Field(description="아이디어와 앱 설명의 차이점 최대 5가지")
    reason: str = Field(description="")