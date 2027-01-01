import unittest
from unittest.mock import AsyncMock
from scripts.idle_release import deadline, release


class IdleTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.done = {"id": {"status": {"completed": True, "status_str": "success"}}}
        self.empty = {"queue_running": [], "queue_pending": []}
        self.post = AsyncMock()

    def test_debounce(self):
        def status(count):
            return {"type": "status", "data": {"status": {"exec_info": {"queue_remaining": count}}}}
        self.assertEqual(deadline(status(0), None, 4, 5), 9)
        self.assertEqual(deadline({"type": "progress"}, 9, 5, 5), 9)
        self.assertIsNone(deadline(status(1), 9, 6, 5))
        self.assertEqual(deadline(status(0), 9, 7, 5), 12)

    async def test_only_once_after_success(self):
        get = AsyncMock(side_effect=[self.done, self.empty, self.done])
        last = await release(get, self.post, None)
        self.assertEqual(last, "id")
        await release(get, self.post, last)
        self.post.assert_awaited_once_with("free", {"unload_models": True, "free_memory": True})

    async def test_busy_or_unknown(self):
        for queue in [{}, dict(self.empty, queue_pending=[1]), dict(self.empty, queue_running=[1])]:
            await release(AsyncMock(side_effect=[self.done, queue]), self.post, None)
        for history in [{}, {"id": {}}, {"id": {"status": {"status_str": "success","completed": False}}}]:
            await release(AsyncMock(return_value=history), self.post, None)
        self.post.assert_not_called()

    async def test_failed_prompt_is_terminal(self):
        history = {"id": {"status": {"completed": False, "status_str": "error"}}}
        self.assertEqual(await release(AsyncMock(side_effect=[history, self.empty]), self.post, None), "id")

    async def test_failed_request_propagates_for_reconnect(self):
        self.post.side_effect = OSError
        with self.assertRaises(OSError):
            await release(AsyncMock(side_effect=[self.done, self.empty]), self.post, None)
