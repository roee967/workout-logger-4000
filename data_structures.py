from openai import OpenAI
from pydantic import BaseModel

client = OpenAI()


class Exercise(BaseModel):
    exercise_id: int
    ex
    pass


class workout_session(BaseModel):
    pass


class ExerciseFamily(BaseModel):
    pass



class workout_template(BaseModel):
    pass

class EexerciseAlias(BaseModel):
    pass

class Set(BaseModel):
    pass

class SuperSet(BaseModel):
    pass

    

response = client.responses.parse(
    model="gpt-5.6",
    input=[
        {"role": "system", "content": "Extract the event information."},
        {
            "role": "user",
            "content": "Alice and Bob are going to a science fair on Friday.",
        },
    ],
    text_format=CalendarEvent,
)

event = response.output_parsed