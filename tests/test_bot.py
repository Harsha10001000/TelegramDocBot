import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import bot

def test_chunk():
    assert bot.chunk_text("hello world " * 200)

def test_store_search(tmp_path, monkeypatch):
    monkeypatch.setattr(bot, "HOME", tmp_path)
    monkeypatch.setattr(bot, "DB", tmp_path / "t.db")
    bot.store(1, "a.txt", "The refund policy is 30 days for all products.")
    bot.store(2, "b.txt", "Secret other user document about refunds.")
    res = bot.search(1, "refund policy")
    assert res and res[0][1] == "a.txt"
    assert all(d != "b.txt" for _, d, _ in res)

def test_answer_not_found(tmp_path, monkeypatch):
    monkeypatch.setattr(bot, "HOME", tmp_path)
    monkeypatch.setattr(bot, "DB", tmp_path / "t.db")
    assert "Not found" in bot.answer(99, "anything")

def test_answer_fallback(tmp_path, monkeypatch):
    monkeypatch.setattr(bot, "HOME", tmp_path)
    monkeypatch.setattr(bot, "DB", tmp_path / "t.db")
    monkeypatch.setattr(bot, "GEMINI_KEY", "")
    bot.store(1, "a.txt", "Delivery time is 5 working days.")
    assert "Delivery" in bot.answer(1, "delivery time")
