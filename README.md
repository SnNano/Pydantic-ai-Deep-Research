# Pydantic AI Deep Research Agent

An advanced Chatbot template using [Pydantic AI](https://ai.pydantic.dev/), [OpenAI](https://openai.com/), and DuckDuckGo to perform multi-stage web research and present a synthesized report.

## Prerequisites

- Python 3.10+
- An OpenAI API Key

## Setup Steps

1. **Install dependencies**:
   Open your terminal and ensure you are in the project folder, then run:
   ```bash
   pip install pydantic-ai pydantic-ai-slim[openai] duckduckgo-search httpx beautifulsoup4 gradio python-dotenv
   ```

2. **Configure your environment**:
   Open the `.env` file and replace `your_openai_api_key_here` with your actual OpenAI API key:
   ```env
   OPENAI_API_KEY=sk-...
   ```

3. **Run the Application**:
   Start the Gradio frontend by running the Python script:
   ```bash
   python app.py
   ```

4. **Interact with the Agent**:
   Once the server starts, open the URL provided in the terminal (typically `http://127.0.0.1:7860`) in your web browser. Type a stock ticker (e.g., "NVDA") or a general query, and watch the agent perform a multi-step deep dive research and synthesize a Markdown report!

## How It Works (What the Code Does)

This project uses **[Pydantic AI](https://ai.pydantic.dev/)** to coordinate a team of four AI "Agents", each with a specific job, working together in a pipeline:

1. 🕵️ **Intent Agent**: First, it reads your input (like "NVDA" or "quantum computing") and figures out exactly what you're asking about. If it's a ticker, it resolves it to the company name and industry context.
2. 🔍 **Discovery Agent**: It takes that topic and does a quick DuckDuckGo web search to come up with **3 to 4 unique angles** to research (like "financial performance", "SWOT analysis", or "market competition").
3. 🔬 **Deep Dive Agents (Parallel)**: The app simultaneously spins up multiple "Deep Dive" workers. Each worker gets assigned one of those angles. They browse the internet, scrape article text, and extract concrete facts, numbers, and URLs to prove their points.
4. 📊 **Synthesis Agent**: Finally, all the extracted facts and evidence from the deep dives are handed over to the master analyst. This agent reads everything and writes a single, clean, properly formatted Markdown report with citations, linking back to the original sources!
