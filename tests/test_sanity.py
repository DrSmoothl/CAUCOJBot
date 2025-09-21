from rankbot.bot import RankBot
from rankbot.clients.mock_client import MockClient
from rankbot.clients.base import Message


def test_mock_roundtrip():
    client = MockClient()
    bot = RankBot(client=client, poll_interval=0.0)
    client.seed(Message(sender="U", text="/ping", chat_name="Room"))

    # run a single iteration manually
    msgs = list(client.get_new_messages())
    assert len(msgs) == 1
    reply = bot.handle_message(msgs[0])
    assert reply == "pong"
