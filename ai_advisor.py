import os
from typing import TypedDict

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, START, END
from pydantic import BaseModel, Field

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

class TripState(TypedDict):
    city: str
    days: int
    temperature: float
    windspeed: float
    weather_condition: str
    packing_list: list[str]
    advisory_message: str

class AIAdviceOutput(BaseModel):
    packing_list: list[str] = Field(description="4-5 essential items to pack based on weather and trip days")
    advisory_message: str = Field(description="Short, friendly 2-3 sentence travel & safety advisory")

def analyze_weather(state: TripState) -> dict:
    temp = state["temperature"]
    wind = state["windspeed"]

    if temp < 10:
        condition = "Freezing Cold"
    elif temp < 20:
        condition = "Cool & Pleasant"
    elif temp < 32:
        condition = "Warm & Comfortable"
    else:
        condition = "Hot"

    if wind > 25:
        condition += " & Windy"

    return {"weather_condition": condition}


# 4. Node 2: Gemini LLM se non-blocking async travel advice banwata hai
async def generate_advisory(state: TripState) -> dict:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    llm = ChatGoogleGenerativeAI(model="gemini-3.1-flash-lite", api_key=api_key, temperature=0.4)
    structured_llm = llm.with_structured_output(AIAdviceOutput)

    prompt = (
        f"You are a helpful Indian travel assistant. A traveler is visiting {state['city']} "
        f"for {state['days']} days.\n"
        f"Live Weather: {state['temperature']}°C, Windspeed: {state['windspeed']} km/h "
        f"({state['weather_condition']}).\n"
        f"Provide a practical packing list and concise travel safety advice."
    )

    result: AIAdviceOutput = await structured_llm.ainvoke(prompt)
    return {
        "packing_list": result.packing_list,
        "advisory_message": result.advisory_message,
    }

def build_advisor_graph():
    builder = StateGraph(TripState)
    builder.add_node("analyze_weather", analyze_weather)
    builder.add_node("generate_advisory", generate_advisory)

    builder.add_edge(START, "analyze_weather")
    builder.add_edge("analyze_weather", "generate_advisory")
    builder.add_edge("generate_advisory", END)

    return builder.compile()


advisor_graph = build_advisor_graph()
