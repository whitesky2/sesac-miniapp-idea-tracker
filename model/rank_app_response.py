from pydantic import BaseModel, ConfigDict, Field


class AppSimilarityScore(BaseModel):
    model_config = ConfigDict(extra="forbid")

    track_id: str = Field(description="앱스토어 앱 ID")
    similarity: int = Field(ge=0, le=100, description="아이디어와 앱의 유사도 점수")


class RankAppResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    results: list[AppSimilarityScore] = Field(description="앱별 유사도 점수 목록")
