from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class ExerciseFamily(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID = Field(default_factory=uuid4)
    name: str = Field(..., max_length=150)
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Exercise(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID = Field(default_factory=uuid4)
    family_id: Optional[UUID] = None
    canonical_name: str = Field(..., max_length=255)
    body_region: Optional[str] = Field(default=None, max_length=50)
    primary_muscle_group: str = Field(..., max_length=100)
    equipment: Optional[str] = Field(default=None, max_length=100)
    laterality: Optional[str] = Field(default=None, max_length=50)
    force_type: Optional[str] = Field(default=None, max_length=50)
    difficulty_level: Optional[str] = Field(default=None, max_length=50)
    prime_mover_muscle: Optional[str] = Field(default=None, max_length=100)
    secondary_muscles: List[str] = Field(default_factory=list)
    biomechanics_profile: Dict[str, Any] = Field(default_factory=dict)
    demo_video_url: Optional[str] = Field(default=None, max_length=500)
    explanation_video_url: Optional[str] = Field(default=None, max_length=500)
    is_custom: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class WorkoutSession(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID = Field(default_factory=uuid4)
    session_name: Optional[str] = Field(default=None, max_length=150)
    date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    weekday: str = Field(..., max_length=20)
    raw_input_text: Optional[str] = None
    raw_audio_uri: Optional[str] = Field(default=None, max_length=500)
    notes: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class LoggedSet(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID = Field(default_factory=uuid4)
    session_id: UUID
    exercise_id: UUID
    order_in_session: int = Field(..., ge=1)
    superset_group_id: Optional[UUID] = None
    reps: Optional[int] = Field(default=None, ge=0)
    weight_kg: Optional[float] = Field(default=None, ge=0)
    duration_seconds: Optional[int] = Field(default=None, ge=0)
    rest_after_seconds: Optional[int] = Field(default=None, ge=0)
    execution_metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class WorkoutTemplate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID = Field(default_factory=uuid4)
    name: str = Field(..., max_length=150)
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TemplateItem(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID = Field(default_factory=uuid4)
    template_id: UUID
    exercise_id: UUID
    target_order: int = Field(..., ge=1)
    target_sets: Optional[int] = Field(default=None, ge=1)
    target_reps_range: Optional[str] = Field(default=None, max_length=50)
    target_rest_seconds: Optional[int] = Field(default=None, ge=0)


__all__ = [
    "ExerciseFamily",
    "Exercise",
    "WorkoutSession",
    "LoggedSet",
    "WorkoutTemplate",
    "TemplateItem",
]