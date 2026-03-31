# temp_ai_test.py
import sys
import os
import asyncio

# Ensure current directory is in path to allow importing project modules
sys.path.insert(0, os.getcwd()) 

from ai.agent import Agent

# The Agent class might have async methods, so we need an async context.
async def run_test():
    print("Initializing AI Agent for testing...")
    # Instantiate the agent. This will in turn initialize the planner and Ollama client.
    try:
        agent = Agent(name="TestAgent")
    except Exception as e:
        print(f"Failed to initialize agent. Is the Ollama server running?\nError: {e}")
        return

    test_prompts = [
        "run the usb history tool",
        "get the hash for C:\\Windows\\System32\\drivers\\etc\\hosts",
        "run pslist on the memory dump /cases/memdump.raw",
        "hello there"
    ]

    for i, prompt in enumerate(test_prompts):
        print(f"\n--- TEST {i+1}: '{prompt}' ---")
        # The 'ask' method in the agent seems to be synchronous based on its usage in the UI
        # but the underlying Ollama client might have async aspects. Let's call it directly.
        # If it were async, we'd use 'await agent.ask(prompt)'
        try:
            # We are interested in the plan, which is what the agent's 'ask' method returns
            # if it decides to run a tool.
            result = agent.ask(prompt)
            print(f"Agent decision: {result}")
            # Clear memory for the next isolated test
            agent.memory.clear_runtime_memory() 
        except Exception as e:
            print(f"An error occurred during the test: {e}")

if __name__ == "__main__":
    # Use asyncio.run() to execute the async function
    # It seems there's no top-level await in the version of Python being used,
    # so we can't just 'await run_test()'.
    # A simple synchronous wrapper for this test script is fine.
    
    # The agent's ask method is synchronous, so we don't need asyncio for this test.
    
    print("Initializing AI Agent for testing...")
    try:
        # We need to clear any existing conversation history for a clean test
        if os.path.exists("conversations/TestAgent_session.json"):
            os.remove("conversations/TestAgent_session.json")
            
        agent = Agent(name="TestAgent")
        agent.memory.clear_runtime_memory()
    except Exception as e:
        print(f"Failed to initialize agent. Is the Ollama server running?\nError: {e}")
        sys.exit(1)

    test_prompts = [
        "run the usb history tool",
        "get the hash for C:\\Windows\\System32\\drivers\\etc\\hosts",
        "run pslist on the memory dump /cases/memdump.raw",
        "hello there"
    ]

    for i, prompt in enumerate(test_prompts):
        print(f"\n--- TEST {i+1}: '{prompt}' ---")
        try:
            result = agent.ask(prompt)
            print(f"Agent decision: {result}")
            agent.memory.clear_runtime_memory() 
        except Exception as e:
            print(f"An error occurred during the test: {e}")
