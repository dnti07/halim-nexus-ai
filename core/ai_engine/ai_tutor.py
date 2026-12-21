"""Compatibility entry points for projects importing the original tutor."""

from tutor_service import ask


class AITutor:
    @staticmethod
    def _request(instruction, topic):
        if not isinstance(topic, str) or not 1 <= len(topic.strip()) <= 500:
            raise ValueError("Enter a topic of up to 500 characters.")
        reply = ask(instruction + topic.strip(), [])
        return reply.get("answer") or reply["error"]

    def generate_topic_explanation(self, topic):
        return self._request("Explain this topic to a beginner. ", topic)

    def generate_weakness_coaching(self, weak_topic):
        return self._request(
            "Give a three-day revision plan with a practice question for ", weak_topic
        )
