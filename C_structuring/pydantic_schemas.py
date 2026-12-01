from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field

class SetEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rep_count: Optional[int] = Field(
        ..., ge=0, description="Number of completed reps. Null if time-based exercise."
    )
    duration_seconds: Optional[int] = Field(
        ..., ge=0, description="Duration in seconds. Null if rep-based exercise."
    )
    weight_kg: Optional[float] = Field(
        ..., ge=0, description="Weight used in kg. Null if unweighted bodyweight exercise."
    )

class ExerciseEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verbatim_raw_text: str = Field(
        ..., description="Exact quote from original text describing this exercise and its sets."
    )
    exercise_name: str = Field(
        ..., description="Raw exercise name as stated by user (e.g. 'bench press', 'pullups')."
    )
    sets: List[SetEntry] = Field(..., description="List of individual sets performed.")
    notes: Optional[str] = Field(
        ..., description="one string of Exercise-specific notes: Setup details, equipment height/angle (e.g. '50 cm height', 'incline bench 15 degrees 3'), isometric holds, cues, or exercise reflections."
    )

class WorkoutSession(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_date: Optional[str] = Field(
        ..., description="Workout date as YYYY-MM-DD. Resolve relative dates using the supplied reference date and time. Null when absent."
    )
    session_name: str = Field(
        ..., description="Fitting, descriptive workout title of 2-8 words (e.g., 'Upper Body Push', 'Leg Day')."
    )
    session_place: Optional[str] = Field(
        ..., description="Location if mentioned (e.g., 'gym', 'outdoors', 'home'). Null when absent."
    )
    session_template: Optional[str] = Field(
        ..., description="Template or routine name if referenced (e.g., 'Push A', '5/3/1'). Null when absent."
    )
    exercises: List[ExerciseEntry] = Field(..., description="Ordered list of exercises performed.")
    session_notes: Optional[str] = Field(
        ..., description="Global workout reflections, energy levels, nutrition notes, or duration comments as one string. Null when absent."
    )