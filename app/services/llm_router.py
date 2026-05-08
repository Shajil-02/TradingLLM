from __future__ import annotations

import json
import os
import re
from typing import Type, TypeVar, Any

import requests
from groq import Groq
from pydantic import BaseModel, ValidationError

from app.core.config import settings

T = TypeVar("T", bound=BaseModel)


def normalize_signal(value: str) -> str:

    value = value.lower().strip()

    mapping = {
        "buy": "bullish",
        "bullish": "bullish",
        "positive": "bullish",

        "sell": "bearish",
        "bearish": "bearish",
        "negative": "bearish",

        "hold": "neutral",
        "neutral": "neutral",
        "cautious": "neutral",
    }

    return mapping.get(value, "neutral")


def _clean_json_text(text: str) -> str:

    text = text.strip()

    # Remove markdown fences
    text = text.replace("```json", "")
    text = text.replace("```", "")

    # Find first JSON object
    start = text.find("{")
    end = text.rfind("}")

    if start != -1 and end != -1:
        text = text[start:end + 1]

    return text.strip()

def _call_groq(messages: list[dict], temperature: float = 0.2) -> str:
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is missing")

    try:
        client = Groq(api_key=settings.groq_api_key)
        resp = client.chat.completions.create(
            model=settings.groq_model,
            messages=messages,
            temperature=temperature,
        )
        result = resp.choices[0].message.content or ""
        print(f"✅ GROQ SUCCESS (model={settings.groq_model})")
        return result
    except Exception as e:
        print(f"❌ GROQ ERROR: {type(e).__name__}: {str(e)}")
        raise


def _call_ollama(messages: list[dict], temperature: float = 0.2) -> str:
    try:
        resp = requests.post(
            f"{settings.ollama_base_url}/api/chat",
            json={
                "model": settings.ollama_model,
                "messages": messages,
                "stream": False,
                "options": {"temperature": temperature},
            },
            timeout=120,
        )
        resp.raise_for_status()
        data = resp.json()
        result = data["message"]["content"]
        print(f"✅ OLLAMA SUCCESS (model={settings.ollama_model})")
        return result
    except Exception as e:
        print(f"❌ OLLAMA ERROR: {type(e).__name__}: {str(e)}")
        raise


def chat_text(messages: list[dict], temperature: float = 0.2) -> str:
    prefer = settings.prefer_provider.lower().strip()

    if prefer == "groq":
        try:
            return _call_groq(messages, temperature=temperature)
        except Exception as e:
            print(f"\n⚠️  GROQ FAILED: {type(e).__name__}: {str(e)}")
            print(f"Falling back to Ollama...\n")
            try:
                return _call_ollama(messages, temperature=temperature)
            except Exception as e2:
                print(f"❌ OLLAMA ALSO FAILED: {type(e2).__name__}: {str(e2)}\n")
                raise

    try:
        return _call_ollama(messages, temperature=temperature)
    except Exception as e:
        print(f"\n⚠️  OLLAMA FAILED: {type(e).__name__}: {str(e)}")
        print(f"Falling back to Groq...\n")
        try:
            return _call_groq(messages, temperature=temperature)
        except Exception as e2:
            print(f"❌ GROQ ALSO FAILED: {type(e2).__name__}: {str(e2)}\n")
            raise


def chat_json(
    system_prompt: str,
    user_prompt: str,
    model_cls: Type[T],
    fallback: dict[str, Any],
    temperature: float = 0.2,
) -> T:
    raw = chat_text(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
    )
    cleaned = _clean_json_text(raw)

    def try_parse(text: str):
        # Attempt standard JSON
        try:
            return json.loads(text)
        except Exception:
            pass

        # Try to fix common issues: single quotes -> double quotes
        try:
            alt = text.replace("'", '"')
            return json.loads(alt)
        except Exception:
            pass

        # Try removing trailing commas before closing braces/brackets
        try:
            alt = re.sub(r",\s*(?=[}\]])", "", text)
            return json.loads(alt)
        except Exception:
            pass

        # Last resort: use ast.literal_eval for lightly malformed JSON-like dicts
        try:
            import ast

            return ast.literal_eval(text)
        except Exception:
            pass

        return None

    parsed = try_parse(cleaned)
    if parsed is None:
        print("\n================ LLM RAW OUTPUT ================\n")
        print(raw)
        print("\n================ PARSE ERROR ================\n")
        print("Failed to parse LLM response as JSON after multiple attempts.")
        print("\n===============================================\n")
        return model_cls.model_validate(fallback)

    if "signal" in parsed:
        parsed["signal"] = normalize_signal(parsed["signal"])

    # Normalize singular/plural reason(s) into list[str]
    if "reason" in parsed and isinstance(parsed["reason"], str):
        parsed["reason"] = [parsed["reason"]]

    if "reasons" in parsed:
        r = parsed["reasons"]
        if isinstance(r, str):
            parsed["reasons"] = [r]
        elif isinstance(r, list):
            norm = []
            for item in r:
                if isinstance(item, str):
                    norm.append(item)
                elif isinstance(item, dict):
                    # Prefer 'reason' key, fall back to 'summary'/'description' or stringify
                    if "reason" in item and isinstance(item["reason"], str):
                        text = item["reason"]
                        if "description" in item and isinstance(item["description"], str):
                            text = f"{text}: {item['description']}"
                        norm.append(text)
                    elif "summary" in item and isinstance(item["summary"], str):
                        norm.append(item["summary"])
                    elif "description" in item and isinstance(item["description"], str):
                        norm.append(item["description"])
                    else:
                        norm.append(str(item))
                else:
                    norm.append(str(item))
            parsed["reasons"] = norm

    try:
        return model_cls.model_validate(parsed)
    except Exception as e:
        print("\n================ LLM RAW OUTPUT ================\n")
        print(raw)
        print("\n================ VALIDATION ERROR ================\n")
        print(str(e))
        print("\n===============================================\n")
        return model_cls.model_validate(fallback)