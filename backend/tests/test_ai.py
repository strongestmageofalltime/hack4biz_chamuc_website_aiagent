"""Kiểm thử lớp bảo vệ của trợ lý AI bằng máy chủ giả. KHÔNG chứng minh chất lượng trả lời của mô hình thật."""
import json

import httpx
import pytest
from app.config import Settings
from app.domain.recommend import assess
from app.services import ai
from app.services.core import AppError

from conftest import assess as api_assess
from conftest import give_consent

CFG = Settings(_env_file=None, ai_api_key="khoa-gia-chi-de-kiem-thu", ai_base_url="https://ai.test/v1", ai_model="m")


def server(*replies, seen=None):
    queue = list(replies)

    def handle(request):
        if seen is not None:
            seen.append(json.loads(request.content))
        r = queue.pop(0)
        if isinstance(r, Exception):
            raise r
        return r if isinstance(r, httpx.Response) else httpx.Response(200, json={"choices": [{"message": r}]})
    return httpx.MockTransport(handle)


def say(text):
    return {"role": "assistant", "content": text}


def call(name, **args):
    return {"role": "assistant", "content": "", "tool_calls": [{"id": "1", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}


@pytest.fixture(scope="module")
def result(snapshots, products):
    return assess(snapshots["SME1091"], products)


def test_server_fills_numbers(result):
    key = result["position"]["evidence"]["deficit"]
    out = ai.ask(CFG, result, "Vì sao thiếu tiền?", [], server(call("inspect_case"), say(f"Khách hàng thiếu {{{{{key}}}}} do có tuần chi lớn.")))
    assert out["status"] == "ok" and "3.157.704.000 đồng" in "".join(s["text"] for s in out["segments"])
    assert out["tools"][0]["tool"] == "inspect_case"


@pytest.mark.parametrize("text", ["Thiếu 3 tỷ đồng.", "Thiếu {{E999}}.", "Thiếu khoảng ba tỷ đồng.", "", "Khoản vay đã được duyệt."])
def test_bad_answers_are_rejected_after_one_retry(result, text):
    out = ai.ask(CFG, result, "?", [], server(say(text), say(text)))
    assert out["status"] == "rejected" and out["segments"] == [] and out["problem"]


def test_retry_can_recover(result):
    assert ai.ask(CFG, result, "?", [], server(say("Thiếu 3 tỷ"), say("Cần hỏi thêm khách hàng.")))["status"] == "ok"


def test_delay_needs_confirmed_days(result):
    seen = []
    ai.ask(CFG, result, "?", [], server(call("simulate_delay", option_index=0, days=7), say("Cần xác nhận số ngày."), seen=seen))
    assert "chưa được người dùng xác nhận" in seen[1]["messages"][-1]["content"]
    seen.clear()
    ai.ask(CFG, result, "?", [7], server(call("simulate_delay", option_index=0, days=7), say("Số dư xuống {{S3}}."), seen=seen))
    assert json.loads(seen[1]["messages"][-1]["content"])["becomes_negative"] is True


def test_tool_limit_and_request_settings(result):
    seen = []
    out = ai.ask(CFG, result, "?", [], server(*[call("inspect_case")] * 4, say("Đã đủ dữ liệu."), seen=seen))
    assert out["status"] == "ok" and len(out["tools"]) == 4
    assert "tools" not in seen[-1] and seen[0]["temperature"] == 0 and seen[0]["max_tokens"] == 800
    assert {t["function"]["name"] for t in seen[0]["tools"]} == {"inspect_case", "compare_options", "simulate_delay", "lookup_evidence"}


def test_prompts_carry_no_identity(result, snapshots):
    seen = []
    ai.ask(CFG, result, "?", [], server(call("inspect_case"), call("compare_options"), say("Ổn."), seen=seen))
    p = snapshots["SME1091"]["profile"]
    sent = json.dumps(seen, ensure_ascii=False)
    assert p["ten_doanh_nghiep"] not in sent and p["ma_so_thue_gia_lap"] not in sent and "Khách hàng siêu thị" not in sent


def test_mask():
    out = ai.mask("Công ty An Phát, STK 880 109 101 22, mail a@b.vn, trễ 30 ngày", ["Công ty An Phát"])
    assert out == "[ĐÃ CHE], STK [SỐ ĐÃ CHE], mail [EMAIL], trễ 30 ngày"


@pytest.mark.parametrize("reply,code", [(httpx.Response(401, json={}), "AI_ERROR"), (httpx.ReadTimeout("x"), "AI_TIMEOUT"),
                                        (httpx.Response(200, text="khong phai json"), "AI_ERROR"), (httpx.ConnectError("x"), "AI_ERROR")])
def test_service_errors(result, reply, code):
    with pytest.raises(AppError) as e:
        ai.ask(CFG, result, "?", [], server(reply))
    assert e.value.code == code and "khoa-gia" not in e.value.message


def test_without_key_says_not_connected(world):
    rm = world("rm1")
    give_consent(rm, "SME1091")
    a = api_assess(rm, "SME1091")
    assert rm.get("/api/v1/ai/status").json() == {"connected": False, "model": None}
    r = rm.post(f"/api/v1/assessments/{a['id']}/ask", json={"question": "Vì sao thiếu tiền?"})
    assert r.status_code == 503 and r.json()["error"]["code"] == "AI_NOT_CONNECTED"


def test_prompt_document_matches_code():
    """Đề bài: tài liệu Prompt Engineering phải khớp với mã. Đổi lời nhắc, công cụ hay tham số mà quên tài liệu thì kiểm thử này hỏng."""
    import re
    from pathlib import Path
    doc = (Path(__file__).resolve().parents[2] / "docs/04-ai/PROMPT_ENGINEERING.md").read_text(encoding="utf-8")
    system = re.search(r"<!-- SYSTEM:BEGIN -->\n```text\n(.*?)\n```\n<!-- SYSTEM:END -->", doc, re.S).group(1)
    assert system == ai.SYSTEM
    for t in ai.TOOLS:
        f = t["function"]
        row = next(line for line in doc.splitlines() if line.startswith(f"| `{f['name']}` |"))
        assert f["description"] in row and all(f"`{p}`" in row for p in f["parameters"].get("properties", {}))
    tools_section = doc.split("## 4. Công cụ", 1)[1].split("\n## ", 1)[0]
    assert len(re.findall(r"^\| `[a-z_]+` \|", tools_section, re.M)) == len(ai.TOOLS)
    d = Settings(_env_file=None)
    assert f"`{d.ai_model}`" in doc and f"| `max_tokens` | {d.ai_max_tokens} |" in doc and "| `temperature` | 0 " in doc
    from app.services import support
    for tag, text in (("CLASSIFY", support.CLASSIFY_PROMPT), ("DRAFT", support.DRAFT_PROMPT)):
        assert re.search(rf"<!-- {tag}:BEGIN -->\n```text\n(.*?)\n```\n<!-- {tag}:END -->", doc, re.S).group(1) == text
    assert f"| Số lần gọi công cụ tối đa | {d.ai_max_tool_calls} " in doc and f"| Thời gian chờ tổng | {int(d.ai_timeout_seconds)} giây" in doc
