"""Dependency-free regression for provider media dispatch.

Same technique as test_wechat_dispatch.py: extract the actual methods from
the provider sources via AST and exercise them against stubs, so the
send_media dispatch contracts are covered without HA or live credentials.

Run from repository root:
python -m unittest discover -s tests -p "test_provider_media_dispatch.py"
"""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
WECHAT_SOURCE = ROOT / "custom_components/cn_im_hub/providers/wechat/client.py"
DINGTALK_SOURCE = ROOT / "custom_components/cn_im_hub/providers/dingtalk/client.py"


def _extract_code(path: Path, name: str) -> str:
    """Compile a function/method named `name` from the source, wherever it nests."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found = None

    def visit(node):
        nonlocal found
        for child in ast.iter_child_nodes(node):
            if found is not None:
                return
            if isinstance(child, (ast.AsyncFunctionDef, ast.FunctionDef)) and child.name == name:
                found = child
                return
            visit(child)

    visit(tree)
    if found is None:
        raise AssertionError(f"{name} not found in {path}")
    module = ast.fix_missing_locations(ast.Module(body=[found], type_ignores=[]))
    return compile(module, str(path), "exec")


class WeixinSendMediaTest(unittest.IsolatedAsyncioTestCase):
    """WeixinClient.send_media dispatch, guards included."""

    def _build(self, remaining_pause=0, context_token="ctx"):
        calls = []

        async def fake_image(hass, **kw):
            calls.append(("image", kw))
            return "mid"

        async def fake_video(hass, **kw):
            calls.append(("video", kw))
            return "mid"

        async def fake_file(hass, **kw):
            calls.append(("file", kw))
            return "mid"

        ns = {
            "async_send_weixin_image": fake_image,
            "async_send_weixin_video": fake_video,
            "async_send_weixin_file": fake_file,
            "RuntimeError": RuntimeError,
            "ValueError": ValueError,
        }
        exec(_extract_code(WECHAT_SOURCE, "send_media"), ns)
        send_media = ns["send_media"]

        self_like = SimpleNamespace(
            _hass=object(),
            _base_url="http://127.0.0.1:1",
            _token="token",
            _context_tokens={"user1": context_token},
            _remaining_pause_seconds=lambda: remaining_pause,
            _check_push_context=lambda target, token: None,
        )
        return send_media, self_like, calls

    async def test_image_dispatch(self):
        send_media, self_like, calls = self._build()
        await send_media(self_like, "user1", b"img", "image", "user")
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "image")
        self.assertEqual(calls[0][1]["to_user_id"], "user1")
        self.assertEqual(calls[0][1]["context_token"], "ctx")
        self.assertEqual(calls[0][1]["image_bytes"], b"img")

    async def test_video_dispatch(self):
        send_media, self_like, calls = self._build()
        await send_media(self_like, "user1", b"vid", "video", "user")
        self.assertEqual(calls[0][0], "video")
        self.assertEqual(calls[0][1]["video_bytes"], b"vid")

    async def test_file_dispatch_with_name(self):
        send_media, self_like, calls = self._build()
        await send_media(self_like, "user1", b"doc", "file", "user", "report.pdf")
        self.assertEqual(calls[0][0], "file")
        self.assertEqual(calls[0][1]["file_name"], "report.pdf")

    async def test_voice_routes_to_file(self):
        send_media, self_like, calls = self._build()
        await send_media(self_like, "user1", b"mp3", "voice", "user")
        self.assertEqual(calls[0][0], "file")
        self.assertEqual(calls[0][1]["file_name"], "file")

    async def test_unknown_kind_rejected(self):
        send_media, self_like, calls = self._build()
        with self.assertRaises(ValueError):
            await send_media(self_like, "user1", b"x", "gif", "user")
        self.assertEqual(calls, [])

    async def test_paused_session_rejected(self):
        send_media, self_like, calls = self._build(remaining_pause=30)
        with self.assertRaises(RuntimeError):
            await send_media(self_like, "user1", b"x", "image", "user")
        self.assertEqual(calls, [])

    async def test_blank_target_rejected(self):
        send_media, self_like, calls = self._build()
        with self.assertRaises(ValueError):
            await send_media(self_like, "  ", b"x", "image", "user")
        self.assertEqual(calls, [])


class DingTalkSendMediaTest(unittest.IsolatedAsyncioTestCase):
    """DingTalk module-level _send_media dispatch to the concrete senders."""

    def _build(self):
        calls = []

        class StubClient:
            async def send_video(self, target, video_bytes, filename, target_type):
                calls.append(("video", target, filename, target_type))

            async def send_voice(self, target, voice_bytes, filename, target_type):
                calls.append(("voice", target, filename, target_type))

            async def send_image(self, target, image_bytes, target_type):
                calls.append(("image", target, image_bytes, target_type))

            async def send_file(self, target, file_bytes, filename, target_type):
                calls.append(("file", target, filename, target_type))

        ns = {"client": StubClient()}
        exec(_extract_code(DINGTALK_SOURCE, "_send_media"), ns)
        return ns["_send_media"], calls

    async def test_video_dispatch_with_filename(self):
        send_media, calls = self._build()
        await send_media("grp", b"vid", "video", "group", "cam_d4_123.mp4")
        self.assertEqual(calls, [("video", "grp", "cam_d4_123.mp4", "group")])

    async def test_video_default_filename(self):
        send_media, calls = self._build()
        await send_media("grp", b"vid", "video", "group")
        self.assertEqual(calls[0][2], "video.mp4")

    async def test_voice_dispatch(self):
        send_media, calls = self._build()
        await send_media("grp", b"mp3", "voice", "group", "note.mp3")
        self.assertEqual(calls, [("voice", "grp", "note.mp3", "group")])

    async def test_image_dispatch(self):
        send_media, calls = self._build()
        await send_media("grp", b"png", "image", "group")
        self.assertEqual(calls[0][0], "image")

    async def test_file_dispatch_default_name(self):
        send_media, calls = self._build()
        await send_media("grp", b"bin", "file", "group")
        self.assertEqual(calls, [("file", "grp", "file", "group")])

    async def test_unknown_kind_falls_back_to_file(self):
        send_media, calls = self._build()
        await send_media("grp", b"x", "weird", "group")
        self.assertEqual(calls[0][0], "file")

    async def test_invalid_target_type_defaults_to_group(self):
        send_media, calls = self._build()
        await send_media("t", b"vid", "video", "channel")
        self.assertEqual(calls[0][3], "group")


if __name__ == "__main__":
    unittest.main()
