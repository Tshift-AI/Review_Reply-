
from langgraph.graph import StateGraph, START, END
from langchain_groq import ChatGroq
from typing import TypedDict, Literal, NotRequired
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pathlib import Path
import os

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

# Initialize Groq LLM
model = ChatGroq(
    model="openai/gpt-oss-20b",
    api_key=os.getenv("GROQ_API_KEY")
)

# 1. Sentiment Schema
class SentimentSchema(BaseModel):
    sentiment: Literal["positive", "negative"] = Field(
        description="Sentiment of the review"
    )


# 2. Feedback Diagnosis Schema
class LabFeedbackSchema(BaseModel):

    issue_type: Literal[
        "Test Quality", "Report Delay", "Sample Collection",
        "Staff Behaviour", "Billing", "Appointment",
        "Home Collection", "Report Accuracy", "Infrastructure",
        "Customer Support", "Other"
    ] = Field(description="Category of the issue")

    tone: Literal[
        "angry", "frustrated", "disappointed",
        "satisfied", "happy", "calm"
    ] = Field(description="Emotional tone of the patient")

    urgency: Literal[
        "low", "medium", "high"
    ] = Field(description="Urgency of the issue")


# 3. Structured Output Models
# json_schema is required for openai/gpt-oss-20b. The default tool-calling
# mode asks the model to call a tool that was not declared.
structured_model = model.with_structured_output(
    SentimentSchema, method="json_schema", strict=True
)
structured_model2 = model.with_structured_output(
    LabFeedbackSchema, method="json_schema", strict=True
)


# 4. Define Graph State
class ReviewState(TypedDict):
    review: str
    sentiment: NotRequired[Literal["positive", "negative"]]
    diagnosis: NotRequired[dict]
    response: NotRequired[str]


# 5. Sentiment Analysis Node
def find_sentiment(state: ReviewState):

    prompt = f"""
    Analyze the sentiment of the following patient review.

    Review: {state['review']}
    """

    result = structured_model.invoke(prompt)

    return {"sentiment": result.sentiment}


# 6. Conditional Routing Function
def check_sentiment(state: ReviewState) -> Literal[
    "positive_response", "run_diagnosis"
]:

    if state["sentiment"] == "positive":
        return "positive_response"

    return "run_diagnosis"


# 7. Positive Response Node
def positive_response(state: ReviewState):

    prompt = f"""
    Write a warm thank-you message in response to this review:

    {state['review']}

    Also, kindly ask the patient to leave feedback on our website.
    """

    response = model.invoke(prompt).content

    return {"response": response}


# 8. Negative Review Diagnosis Node
def run_diagnosis(state: ReviewState):

    prompt = f"""
    Analyze this negative patient review.

    Review: {state['review']}

    Identify:
    1. Issue type
    2. Emotional tone
    3. Urgency level
    """

    result = structured_model2.invoke(prompt)

    return {"diagnosis": result.model_dump()}


# 9. Negative Response Node
def negative_response(state: ReviewState):

    diagnosis = state["diagnosis"]

    prompt = f"""
    You are a professional patient support assistant.

    Patient review:
    {state['review']}

    The patient reported a '{diagnosis['issue_type']}' issue.
    Their emotional tone is '{diagnosis['tone']}'.
    The urgency level is '{diagnosis['urgency']}'.

    Write an empathetic and helpful response.
    Acknowledge the specific problem in the review and suggest an appropriate next step.
    Do not invent phone numbers, email addresses, or appointment times.
    """

    response = model.invoke(prompt).content

    return {"response": response}


# 10. Build LangGraph Workflow
graph = StateGraph(ReviewState)

# Add Nodes
graph.add_node("find_sentiment", find_sentiment)
graph.add_node("positive_response", positive_response)
graph.add_node("run_diagnosis", run_diagnosis)
graph.add_node("negative_response", negative_response)

# Add Edges
graph.add_edge(START, "find_sentiment")

# Conditional Edge
graph.add_conditional_edges(
    "find_sentiment",
    check_sentiment
)

graph.add_edge("positive_response", END)

graph.add_edge("run_diagnosis", "negative_response")
graph.add_edge("negative_response", END)


# 11. Compile Workflow
workflow = graph.compile()


if __name__ == "__main__":
    initial_state = {
        "review": """
    I visited the diagnostic lab three days ago for a blood test, but the sample collection experience was very poor. The staff had difficulty collecting my blood and had to insert the needle twice, which caused unnecessary pain. On top of that, I was promised that my test report would be available within 24 hours, but it has already been three days and I still haven't received it. I tried contacting customer support several times, but nobody provided a proper update. This is extremely frustrating and unprofessional. I need my report urgently because my doctor is waiting for the results.
    """
    }

    result = workflow.invoke(initial_state)
    diagnosis = result.get("diagnosis")
    if diagnosis:
        print(diagnosis["issue_type"])
    else:
        print(result["sentiment"])
