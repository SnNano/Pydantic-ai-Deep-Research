import asyncio
from dotenv import load_dotenv
from pydantic_ai import Agent

load_dotenv('.env')

agent = Agent('openai:gpt-4o-mini')

async def main():
    try:
        res = await agent.run('say exactly "hi"')
        print("RESULT DIR:", dir(res))
        print("DATA:", getattr(res, 'data', 'MISSING_DATA'))
        print("OUTPUT:", getattr(res, 'output', 'MISSING_OUTPUT'))
    except Exception as e:
        print("EXCEPTION:", str(e))

asyncio.run(main())
