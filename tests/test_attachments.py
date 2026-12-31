"""Run from the checkout with server's Python: python -m unittest discover -s tests."""
import asyncio
import base64
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import httpx
from PIL import Image, PngImagePlugin

from google_ai_scraper import app as relay
from google_ai_scraper.attachments import MAX_BYTES, prepare_images
from google_ai_scraper.mcp_server import server as tools


class Images(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.file = Path(self.tmp.name) / "private.png"
        self.image = Image.new("RGB", (30, 24), "#ff4010")
        info = PngImagePlugin.PngInfo()
        info.add_text("name", "private")
        self.image.save(self.file, pnginfo=info)
        self.paths = [str(self.file)]
        relay.work_available = asyncio.Event()
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=relay.app), base_url="http://localhost")
        self.addAsyncCleanup(self.client.aclose)
        for name, value in (("_client", self.client), ("SERVER_URL", "http://127.0.0.1:15551"),
                            ("CLOSE_AFTER_SEARCH", True)):
            mock = patch.object(tools, name, value)
            mock.start()
            self.addCleanup(mock.stop)
        self.addCleanup(relay.active_threads.clear)
        self.addCleanup(relay.close_queue.clear)

    async def pending(self, capable=True):
        while True:
            payload = (await self.client.get("/pending", params={"wait": 1, "image_input": capable})).json()
            if payload.get("query_id") or not capable:
                return payload

    async def finish(self, task, count, thread=None):
        p = await asyncio.wait_for(self.pending(), 3)
        self.assertNotIn("private", json.dumps(p))
        self.assertEqual(p.get("image_count", 0), count)
        if thread:
            self.assertEqual(p["thread_id"], thread)
        for index in range(count):
            url = f"/attachment/{p['query_id']}/{index}"
            headers = {"X-Image-Ticket": p["image_ticket"]}
            self.assertEqual((await self.client.get(url)).status_code, 404)
            data = await self.client.get(url, headers=headers)
            self.assertEqual(data.headers["cache-control"], "no-store")
            self.assertNotIn(b"private", base64.b64decode(data.content))
            self.assertEqual((await self.client.get(url, headers=headers)).status_code, 404)
        await self.client.post("/result/" + p["query_id"], json={"markdown": "OK", "citations": ["https://example.org"]})
        r = json.loads(await task)
        self.assertEqual(r["citations"], ["https://example.org"])
        self.assertFalse(relay.pending_queries)
        return r["thread_id"]

    async def test_search_resume_text_and_new_upload(self):
        task = asyncio.create_task(tools.search("UI", images=self.paths * 10))
        thread = await self.finish(task, 10)
        await self.finish(asyncio.create_task(tools.follow_up("read", thread)), 0, thread)
        await self.finish(asyncio.create_task(tools.follow_up("new", thread, self.paths)), 1, thread)

    async def test_bad_type_size_and_paths(self):
        for name in ("a.jpeg", "b.webp"):
            path = self.file.with_name(name)
            self.image.save(path)
            clean, = await prepare_images([str(path)])
            self.assertEqual(Image.open(io.BytesIO(clean)).format, "PNG")
        for value in ("relative.png", "https://example.org/b.jpg", "//host/a.png", str(self.file) + ".exe"):
            with self.assertRaises(ValueError):
                await prepare_images([value])
        self.image.save(self.file, format="JPEG")
        with self.assertRaises(ValueError):
            await prepare_images(self.paths)
        with self.file.open("wb") as f:
            f.truncate(MAX_BYTES + 1)
        with self.assertRaises(ValueError):
            await prepare_images(self.paths)
        for kwargs in ({"LOCAL_IMAGES": False}, {"SERVER_URL": "http://example.org"}):
            with patch.multiple(tools, **kwargs):
                self.assertIn("stdio", await tools.search("x", images=self.paths))
        self.assertIn("invalid_images", await tools.search("x", images=self.paths * 11))

    async def test_batch_shared_and_private(self):
        batch = asyncio.create_task(tools.search_many(["first", "second"], images=self.paths,
                        images_by_query=[self.paths, []], authuser=3, hl="ru"))
        items = [await asyncio.wait_for(self.pending(), 3) for _ in range(2)]
        for p in reversed(items):
            self.assertEqual(p["image_count"], 2 if p["query"] == "first" else 1)
            self.assertEqual((p["authuser"], p["hl"]), (3, "ru"))
            await self.client.post("/result/" + p["query_id"], json={"markdown": p["query"]})
        self.assertEqual([r["markdown"] for r in json.loads(await batch)], ["first", "second"])
        self.assertIn("invalid_images", await tools.search_many(["a"], images_by_query=[]))
        self.assertIn("invalid_images", await tools.search_many(["a"], images=self.paths * 10, images_by_query=[self.paths]))

    async def test_old_extension_cannot_submit_text_only(self):
        task = asyncio.create_task(tools.search("UI", images=self.paths))
        self.assertFalse((await self.pending(False)).get("query_id"))
        self.assertIn("image_extension_outdated", await task)
        self.assertFalse(relay.pending_queries)

    async def test_cancel_releases_bytes_and_ticket(self):
        task = asyncio.create_task(tools.search("UI", images=self.paths))
        p = await asyncio.wait_for(self.pending(), 3)
        pq = relay.pending_queries[p["query_id"]]
        self.assertTrue(pq.images)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertFalse(pq.images)
        self.assertFalse(relay.pending_queries)
        self.assertNotIn(p["thread_id"], relay.active_threads)

    async def test_invalid_stream_and_origin(self):
        r = await self.client.get("/pending?image_input=true", headers={"Origin": "https://example.org"})
        self.assertEqual(r.status_code, 403)
        for size in ("0", "100000000", "abc", "4", "3"):
            r = await self.client.post("/ask?q=a", content=b"bad", headers={
                "Content-Type": "application/octet-stream", "X-Image-Sizes": size})
            self.assertIn(r.status_code, (400, 413, 415))
        self.assertFalse(relay.query_queue)
