import uvicorn

if __name__ == "__main__":
    # Run the FastAPI server
    # host="0.0.0.0" makes it accessible from other machines/containers if needed
    # port=7777 matches your previous request
    uvicorn.run("agent_memory.memory_service:app", host="0.0.0.0", port=7777, reload=True)
