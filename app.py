import os
import asyncio
import httpx
from bs4 import BeautifulSoup
import gradio as gr
from dotenv import load_dotenv

from pydantic import BaseModel, Field
from pydantic_ai import Agent, RunContext
from pydantic_ai.common_tools.duckduckgo import duckduckgo_search_tool

# Load environment variables from .env
load_dotenv()

MODEL = 'openai:gpt-5-mini'

# --- Output Models ---
class IntentResult(BaseModel):
    is_ticker: bool = Field(description="True if the input is a stock ticker or company, False if it's a general query.")
    entity_name: str = Field(description="Resolved entity name or topic (e.g., 'Nvidia' for 'NVDA').")
    context: str = Field(description="Context or industry (e.g., 'Semiconductors, GPUs, AI').")

class DiscoveryResult(BaseModel):
    research_angles: list[str] = Field(description="3 to 4 non-overlapping research angles/keywords based on the entity and context.", max_length=4)

class Fact(BaseModel):
    claim: str = Field(description="A specific fact, number, or claim.")
    url: str = Field(description="The source URL.")
    source_title: str = Field(description="The title of the source or article.")

class DeepDiveResult(BaseModel):
    angle: str = Field(description="The research angle investigated.")
    facts: list[Fact] = Field(description="Key findings and facts with citations.")


# --- Agents Configuration ---
# 1. Intent Agent
intent_agent = Agent(
    MODEL,
    output_type=IntentResult,
    system_prompt="Analyze the user query. Determine if it's a stock ticker or a general research query. Provide the resolved entity name and a brief context."
)

# 2. Discovery Agent
discovery_agent = Agent(
    MODEL,
    tools=[duckduckgo_search_tool()],
    output_type=DiscoveryResult,
    system_prompt="""You are a research planner. Run one brief web search for the entity/context provided.
From the top results, generate 3-4 specific, non-overlapping research angles (keywords) to investigate further.
For companies, these might include 'SWOT analysis', 'recent financials', 'market competition', etc."""
)

# 3. Deep Dive Agent
deep_dive_agent = Agent(
    MODEL,
    tools=[duckduckgo_search_tool()],
    output_type=DeepDiveResult,
    system_prompt="""You are a deep-dive researcher exploring a specific angle.
Use the DuckDuckGo search tool to search for your assigned angle.
You must also use the `fetch_page` tool to read the contents of the most relevant URLs you find, especially for financial data.
Extract verified facts, numbers, and claims.
Track your sources carefully. Only use reputable outlets or primary sources.
"""
)

@deep_dive_agent.tool
async def fetch_page(ctx: RunContext, url: str) -> str:
    """Fetches the text content of a webpage to read its full text. Use this to dive deeper into search results."""
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            response = await client.get(url)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            for script in soup(["script", "style"]):
                script.decompose()
            text = soup.get_text(separator='\n')
            lines = (line.strip() for line in text.splitlines())
            text = '\n'.join(line for line in lines if line)[:15000]
            return text
    except Exception as e:
        return f"Failed to fetch {url}: {str(e)}"

# 4. Synthesis Agent
synthesis_agent = Agent(
    MODEL,
    system_prompt="""You are an expert analyst. You receive a list of deep dive reports with facts and citations.
You must synthesize this into a single, cohesive, and comprehensive Markdown report.
Structure your report exactly with these sections (using Markdown headers):
# Executive Summary
# Key Findings 
# Evidence & Citations (use bullet points with claims and links to URLs)
# Risks & Uncertainties (including conflicting info)
# What to Watch Next

Prioritize primary sources for financials and reputable outlets.
"""
)

# --- Main Pipeline ---
async def deep_research_pipeline(query: str, history: list):
    output = "🕵️ **Analyzing query intent...**\n"
    yield output
    
    try:
        # Step 1: Intent
        intent_run = await intent_agent.run(query)
        intent = intent_run.output
        output += f"✅ **Identified:** {intent.entity_name} ({intent.context})\n\n"
        
        # Step 2: Discovery
        output += "🔍 **Performing initial discovery search...**\n"
        yield output
        
        discovery_input = f"Entity: {intent.entity_name}\nContext: {intent.context}"
        discovery_run = await discovery_agent.run(discovery_input)
        angles = discovery_run.output.research_angles
        output += f"📝 **Selected research angles:**\n" + "\n".join([f"- {a}" for a in angles]) + "\n\n"
        
        # Step 3: Deep Dives (Sequential to prevent DuckDuckGo rate limits)
        output += "🔬 **Spawning deep dives (this may take a minute so we don't hit rate limits)...**\n"
        yield output
        
        valid_results = []
        for angle in angles:
            try:
                run_result = await deep_dive_agent.run(f"Search and extract facts for: {intent.entity_name} {angle}")
                valid_results.append(run_result.output)
            except Exception as e:
                import traceback
                error_msg = str(e) or str(type(e))
                output += f"⚠️ *Warning: Deep dive for '{angle}' failed.* ({error_msg})\n"
                
            # Sleep briefly to respect API rate limits
            await asyncio.sleep(2)
                
        output += f"\n📊 **Completed {len(valid_results)} deep dives. Synthesizing final report...**\n\n"
        output += "---\n\n"
        yield output
        
        if not valid_results:
            output += "❌ **Error: All deep dives failed. Unable to synthesize report.**"
            yield output
            return
            
        # Step 4: Synthesis
        synthesis_input = "Here are the deep dive results to synthesize:\n\n"
        for res in valid_results:
            synthesis_input += f"### Angle: {res.angle}\n"
            for fact in res.facts:
                synthesis_input += f"- {fact.claim} (Source: {fact.source_title} - {fact.url})\n"
            synthesis_input += "\n"

        synthesis_run = await synthesis_agent.run(synthesis_input)
        
        output += synthesis_run.output
        yield output
        
    except Exception as e:
        output += f"\n❌ **An error occurred during research:** {str(e)}"
        yield output


demo = gr.ChatInterface(
    fn=deep_research_pipeline,
    title="Deep Research Agent",
    description="An advanced multi-agent pipeline using Pydantic AI to deeply research topics and stocks. Type a ticker like 'NVDA' to begin.",
)

if __name__ == "__main__":
    demo.launch()
