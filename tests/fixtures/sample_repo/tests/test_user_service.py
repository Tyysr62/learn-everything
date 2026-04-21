from app.services.user_service import list_users


def test_list_users_returns_seed_data() -> None:
    assert list_users() == [{"id": "1", "name": "Ada"}]
