from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from R0_bot_router.router import ConversationMemory, RouteDecision, route_message


class RouterTests(unittest.TestCase):
    def test_route_message_uses_structured_output_and_recent_history(self) -> None:
        decision = RouteDecision(
            intent="workout_text",
            reply="",
        )
        client = Mock()
        client.chat.completions.create.return_value = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content=decision.model_dump_json())
                )
            ]
        )

        result = route_message(
            "I did 3 sets of squats.",
            history=[
                {"role": "user", "content": "Can you log workouts?"},
                {"role": "assistant", "content": "Yes, send a workout log."},
            ],
            client=client,
        )

        self.assertEqual(result, decision)
        request = client.chat.completions.create.call_args.kwargs
        self.assertEqual(request["response_format"]["json_schema"]["name"], "RouteDecision")
        self.assertEqual(
            request["response_format"]["json_schema"]["schema"],
            RouteDecision.model_json_schema(),
        )
        self.assertEqual(
            [message["role"] for message in request["messages"]],
            ["system", "user", "assistant", "user"],
        )
        self.assertTrue(
            request["messages"][-1]["content"].endswith("I did 3 sets of squats.")
        )

    def test_voice_input_can_be_classified_as_workout_recording(self) -> None:
        decision = RouteDecision(intent="workout_recording", reply="")
        client = Mock()
        client.chat.completions.create.return_value = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content=decision.model_dump_json())
                )
            ]
        )

        result = route_message(
            "I did three sets of squats.",
            input_kind="voice_transcript",
            client=client,
        )

        self.assertEqual(result.intent, "workout_recording")
        user_content = client.chat.completions.create.call_args.kwargs[
            "messages"
        ][-1]["content"]
        self.assertIn("transcribed voice recording", user_content)

    def test_conversation_memory_is_bounded_per_chat(self) -> None:
        memory = ConversationMemory(max_messages=2)
        memory.remember(123, "first", "first reply")
        memory.remember(123, "second", "second reply")

        self.assertEqual(
            memory.get(123),
            [
                {"role": "user", "content": "second"},
                {"role": "assistant", "content": "second reply"},
            ],
        )
        self.assertEqual(memory.get(456), [])


if __name__ == "__main__":
    unittest.main()
