"""Generate an administrator password hash without changing any .env file."""
from getpass import getpass

from werkzeug.security import generate_password_hash


def main():
    password = getpass("New administrator password (12+ characters): ")
    repeated = getpass("Repeat password: ")
    if password != repeated or len(password) < 12:
        raise SystemExit("Passwords must match and contain at least 12 characters.")
    print(generate_password_hash(password))


if __name__ == "__main__":
    main()
