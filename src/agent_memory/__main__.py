import uvicorn


def main():
    uvicorn.run("agent_memory.memory_service:app", host="0.0.0.0", port=7777, reload=True)


if __name__ == "__main__":
    main()
