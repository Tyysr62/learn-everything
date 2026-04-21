from app.services.user_service import list_users


def main() -> list[dict[str, str]]:
    return list_users()


if __name__ == "__main__":
    print(main())
