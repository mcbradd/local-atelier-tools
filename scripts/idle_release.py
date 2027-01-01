"""Release cached models after an Atelier queue drains. Never interrupt a prompt."""
import argparse
import asyncio
import json
import logging
import time


async def release(get, post, previous):
    history = await get("history?max_items=1")
    if len(history) != 1:
        return previous
    job, item = next(iter(history.items()))
    status = item.get("status") or {}
    if job == previous or status.get("status_str") not in ("success", "error"):
        return previous
    if status["status_str"] == "success" and status.get("completed") is not True:
        return previous
    queue = await get("queue")
    if queue.get("queue_running") != [] or queue.get("queue_pending") != []:
        return previous
    # The server processes these flags only after all active workflows drain.
    await post("free", {"unload_models": True, "free_memory": True})
    logging.info("Idle after %s (%s), unload requested", job, status["status_str"])
    return job


def deadline(event, current, now, grace):
    if event.get("type") != "status":
        return current
    remaining = event["data"]["status"]["exec_info"]["queue_remaining"]
    return now + grace if remaining == 0 else None


async def monitor(port, pid, grace=5):
    import aiohttp
    import psutil
    owner = psutil.Process(pid)
    url = f"http://127.0.0.1:{port}"
    previous = None
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as client:
        async def get(path):
            async with client.get(url + "/api/" + path, raise_for_status=True) as response:
                return await response.json()

        async def post(path, data):
            async with client.post(url + "/api/" + path, json=data, raise_for_status=True):
                pass

        while owner.is_running():
            try:
                async with client.ws_connect(url + "/ws", heartbeat=30) as ws:
                    logging.info("Watching server %s on port %s", pid, port)
                    due = None
                    while owner.is_running():
                        now = time.monotonic()
                        if due is not None and now >= due:
                            previous = await release(get, post, previous)
                            due = None
                            continue
                        try:
                            msg = await ws.receive(timeout=None if due is None else due-now)
                        except asyncio.TimeoutError:
                            continue
                        if msg.type == aiohttp.WSMsgType.TEXT:
                            due = deadline(json.loads(msg.data), due, time.monotonic(), grace)
                        elif msg.type != aiohttp.WSMsgType.BINARY:
                            break
            except (aiohttp.ClientError, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
                logging.warning("Retrying after %s", type(exc).__name__)
            await asyncio.sleep(3)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--pid", type=int, required=True)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    asyncio.run(monitor(args.port, args.pid))
