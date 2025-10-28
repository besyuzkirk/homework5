from __future__ import annotations

import os
from typing import Any

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableSerializable
from langchain.output_parsers import PydanticOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI

from .models import TicketExtraction


def build_extraction_chain(
    temperature: float = 0.1, timeout: int = 60
) -> RunnableSerializable:
    # --- Output parser for strict schema validation ---
    parser = PydanticOutputParser(pydantic_object=TicketExtraction)
    format_instructions = parser.get_format_instructions()

    # --- System prompt definition ---
    system = (
        "You are a strict information extraction engine. "
        "Extract only what is asked. "
        "If a value cannot be confidently extracted, use null. "
        "For top-level enums, choose the closest reasonable class. "
        "For channel unknowns, use 'unknown'. "
        "Allowed enums and schema are strictly enforced. "
        "Respond ONLY in valid JSON following the schema exactly."
    )

    # --- Schema specification (escaped curly braces) ---
    schema_spec = (
        "{{\n"
        '  "issue_type": "billing | technical | account | general",\n'
        '  "urgency": "low | medium | high",\n'
        '  "channel": "phone | email | chat | unknown",\n'
        '  "entities": {{\n'
        '    "amount": "number | null",\n'
        '    "invoice_period": "string | null",\n'
        '    "ticket_id": "string | null",\n'
        '    "device": "string | null",\n'
        '    "address_move": "boolean | null"\n'
        "  }},\n"
        '  "summary": "string",\n'
        '  "status_suggestion": "open | in_progress | resolved"\n'
        "}}"
    )

    # --- Prompt template (system + human messages) ---
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                system
                + "\n\nSchema:\n"
                + schema_spec
                + "\n\nFollow strictly these format instructions:\n{format_instructions}",
            ),
            (
                "human",
                "Given the support ticket text below, extract all fields based on the schema.\n\nText:\n{ticket_text}",
            ),
        ]
    ).partial(format_instructions=format_instructions)

    # --- Gemini model setup ---
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=temperature,
        timeout=timeout,
        google_api_key=os.getenv("GOOGLE_API_KEY"),
        response_mime_type="application/json",
    )

    # --- Combine all steps into a runnable chain ---
    chain = prompt | llm | parser

    def validate_fn(output: Any) -> TicketExtraction:
        return TicketExtraction.model_validate(output)

    return chain | validate_fn
