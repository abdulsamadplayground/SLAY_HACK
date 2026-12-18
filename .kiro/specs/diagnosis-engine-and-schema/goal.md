# Goal

Define the strict diagnosis JSON schema (ranked causes, confidence, cited evidence, verdict, "I can't tell" variant) and the engine that produces it: prompt construction from untrusted evidence with delimiters/sanitisation, LLM call via Ollama with hosted fallback, schema validation with safe degradation, and deterministic seeds/caching. Includes the plain-chatbot baseline used for comparison in evaluation.
