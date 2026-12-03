import asyncio
import selectors
import uvicorn


def selector_loop_factory():
    return asyncio.SelectorEventLoop(
        selectors.SelectSelector()
    )


async def main():
    config = uvicorn.Config(
        "backend.main:app",
        host="127.0.0.1",
        port=8000,
        loop="asyncio",
        log_level="info",
    )

    server = uvicorn.Server(config)
    await server.serve()


if __name__ == "__main__":
    asyncio.run(
        main(),
        loop_factory=selector_loop_factory,
    )
