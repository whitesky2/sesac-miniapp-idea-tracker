from pydantic import BaseModel
from pydantic import Field

class Feature1Response(BaseModel):
    is_app_idea: bool = Field(description="사용자의 요청이 앱 또는 서비스 아이디어에 대한 묘사였는지 여부")
    keywords: list[str] = Field(description="사용자의 요청에 묘사된 핵심 키워드 3개")